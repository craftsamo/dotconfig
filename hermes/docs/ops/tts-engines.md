# Local TTS engines

The two loopback TTS engines (Irodori and Qwen3-TTS): how the fallback chain
routes by language, where voice data lives, and how each engine's provider and
launcher work. Read it before changing a TTS plugin, a launcher or a voice
registration.

Part of the Hermes mechanics docs — entry: [`README.md`](../../README.md).

## Local TTS engines

Two loopback-only engines run as LaunchAgents and take no API key:
`irodori-tts` on `127.0.0.1:10103` and `qwen3-tts` on `127.0.0.1:10102`. Each
holds its model only while it is used: the process starts without it, the first
speech request loads it and waits for the load (a few seconds on Qwen3, about
half a minute on Irodori), and ten minutes without a request release it. The
processes and their ports stay up throughout. A cold load spends part of the
request's own `synthesis_timeout`.

**Language routing is the chain order, not a router.** `tts.fallback.chain`
orders `irodori-tts → qwen3-tts → edge`. Irodori is Japanese-only — it mangles
English — so it _declines_ English-dominant text
(`tts.irodori_tts.min_japanese_ratio`) by raising, and the chain advances to
Qwen3. No routing layer exists and none should be added. The hand-off is per
utterance on purpose: the same reference voice sounds audibly different on the
two engines, so splicing them inside one sentence is audible. A server that
cannot be reached or answers with an error advances to the next tier and finally
to Edge TTS; the call errors only if every tier fails. A cold server is not such
a failure: its first request waits for the model. Normal speech omits a voice
ID and uses each engine's default. A pinned, named voice (no routing, no
substitution, never reads `tts.fallback.chain`) is a different contract:
[Character voices](#character-voices).

Auto-speech (`voice.auto_tts: true`) is voice-in → voice-out in the gateway and
TTS-on-by-default inside CLI voice mode; it never auto-speaks plain text turns.
After changing a live config, restart the relevant Hermes process (e.g. the
gateway).

**Voice data never enters this repo.** The launchers copy reference audio into the
machine-local `~/.hermes/local/<engine>/`; the Irodori lexicon
(`~/.hermes/local/irodori-tts/lexicon.json`) is a file there, or a symlink to one
kept elsewhere. Do not add a local-engine voice (`voice:`) key
under `tts.*` and do not name a lexicon or manifest path in `config.yaml` — both
are tracked. Private voice and lexicon paths go through the launchers'
`register*` commands only.

**Irodori** runs fp32 on MPS (bf16 is CUDA/XPU-only upstream) from a git
checkout pinned in `engines/irodori-tts/pinned.conf`. The checkpoint renders
slower than real time, so a long reply can spend the whole
`tts.irodori_tts.synthesis_timeout` before the chain falls through to Qwen3. The
provider repairs its own WAV (gates pause rustle, trims dead air and trailing
hallucinated fragments, fades the onset click, normalises level) with numpy and
the stdlib only, because Hermes' dependency generation carries no soundfile or
scipy.

**Irodori's model is released by this repository, not by the server.** The
pinned server never unloads its model (about 15 GB on MPS, and more while it
synthesises), so the LaunchAgent runs `engines/irodori-tts/idle_server.py`, which
serves the server unchanged and releases its runtime after
`IRODORI_TTS_IDLE_UNLOAD_SECONDS` (600; `0` keeps it) without a speech request.
That leaves the process at about 200 MB before its first load and at up to
about 3 GB of ordinary memory after several. `/health` reports `runtime.loaded`;
the provider counts any healthy server as available, because a pinned voice is
refused before its request is sent when the engine is not available, and that
request is what loads the model. The entry point never calls the server's own
unload, which deletes the model from under whoever still holds the runtime: a
request cancelled during a synthesis leaves a worker using it. It detaches the
runtime from the server's manager and lets it go only when nothing else
references it; otherwise it puts the runtime back and tries again later, so a
second model is never built beside a held one. The engine log says
`model released` when a release is done. It reaches two private members of the
server's manager to do so (named in the file); after a re-pin that no longer
fits, the model stays loaded.

**Irodori readings are fixed in the provider, not left to the model.** The
checkpoint has no reading frontend (the server applies NFKC and deletes some
symbols, including every hyphen, so `-5` arrives as `5`), and the shared Hermes
cleaner, written for English voices, has already turned `25°C` into
`25 degrees Celsius`. The plugin's `reading.py` therefore applies the private
lexicon to the text as written, maps that English back to Japanese, spells out
symbols, and rewrites only the number forms the model misreads. It is not kana
throughout: a long kana run loses its word boundaries and the model phrases it
wrongly. `reading_frontend: false` switches the rewriting off and keeps the
lexicon. The shared cleaner itself stays untouched (see
[`AGENTS.md`](../../AGENTS.md)); a line the cleaner closes with an extra `.`
after `？`/`！`/`。` loses that stop here, since the model reads it as a second,
falling sentence end.

**Irodori pacing is set in the provider too.** The duration predictor is
speaker-conditioned: with some references it allots seconds to a short line and
the model fills the slack with speech nobody wrote, loud enough to survive the
WAV repair. `pacing.py` therefore splits the text at sentence ends itself, sends
each chunk with server chunking off and a `max_seconds` cap estimated from the
text, and joins the renders with a short pause. The cap is a ceiling, lifted by
a `caption` (direction may slow the take on purpose). `pacing: false` restores
the single request with the server's own chunking.

The lexicon is `{"terms": {surface: reading}}`. A Latin key is matched only where
no ASCII letter or digit touches it: it fires in `GitHubに` but not inside
`GitHubActions`.

To measure readings, run `scripts/irodori_tts_reading_check.py` against the live
server (it shares the server with Hermes, so schedule it). It scores kana
character error rate through the real cleaner and `reading.py`. The score sees
readings, not phrasing: confirm findings by ear before adding a lexicon entry. A
corpus of private names never enters the tracked one.

### Qwen3-TTS voice catalog

The `tts/qwen3-tts` plugin sends JSON speech requests to its loopback server;
the plugin applies `tts.speed` and output encoding with `ffmpeg`.

The server shares one catalog-selected Base model on Apple MPS with BF16 across
all registered voices. FP16 is intentionally not used: the Base ICL path can
overflow in its code predictor on MPS. Every registered manifest must pin the
same model and exact Hugging Face commit; the server loads that local snapshot
so processor/tokenizer lookups cannot drift to `main`.

The model is in memory only while it is used. The server starts without it
(about 20 MB), the first speech request loads it and waits for the load (a few
seconds), and ten minutes without a request release it again: about 8 GB while
loaded, under 1 GB afterwards. `QWEN3_TTS_IDLE_UNLOAD_SECONDS` sets that time
(`0` keeps the model once loaded); without it a later `install`, `register` or
`unregister` keeps the installed plist's value. The process and its port stay
up throughout, so `/health` (its `loaded` field says whether the model is in
memory) and the voice list answer from a cold server and never load it. A
request that arrives while the model is being released waits for that. One that
arrives during a load or another synthesis gets 503, which the chain reads as a
failed tier.

Voice-specific settings never enter this repo. A voice's reference files and
manifest lie in a content-addressed bundle under
`~/.hermes/local/qwen3-tts/manifests/` and are registered with `register`. A
manifest pins the voice id, language, model revision, generation seed and both reference SHA-256 digests;
a manifest location is supplied only during machine-local registration. The
reference transcript and audio drive in-context cloning, which carries the
reference's prosody into synthesis — an expressive, natural reference is the
primary lever for intonation.

An optional `pronunciation.lexicon` (`path` + `sha256`) maps surface forms to
readings, applied longest surface first before synthesis; use it for words the
model misreads, not to rewrite sentences into kana. Long input is split into
sentence-aligned chunks, each generated with the manifest seed re-applied and
joined with a short gap, which stabilizes intonation and avoids Japanese
end-of-text truncation. `hermes/scripts/qwen3_tts_reading_check.py` finds
misreadings; confirm by ear before adding a lexicon entry and re-running
`install`.

Additional characters register by manifest without adding ports, providers or
LaunchAgents: `hermes/launchd/qwen3-tts-launchctl.sh` takes `install` /
`register --voice-manifest <abs path> [--default]` / `unregister --voice <id>` /
`voices` / `status` / `uninstall`. Validate a new manifest first with
`python3 hermes/scripts/qwen3_tts_server.py check-manifest <path>`.

`install` creates an isolated venv under the machine-local `~/.hermes/local/qwen3-tts/`,
stores absolute private manifest locations only in the machine-local `catalog.json`,
synchronizes the hash-locked `engines/qwen3-tts/requirements.lock`, validates
every manifest, loads the model once (`check-model`, which binds no port),
renders the LaunchAgent and atomically activates the catalog. The model check is
there because a service that loads on its first request starts healthy even when
the model cannot load; it runs before anything is swapped, and
`QWEN3_TTS_MODEL_CHECK=0` skips it. A failed registration, model check, service
load or identity-bound health check leaves or restores the previous catalog and
service. The tracked plist template contains only placeholders for the catalog
and cache paths, the device, the dtype and the idle time. `uninstall` keeps the
catalog, venv and model cache. Dependencies stay hash-locked: `requirements.in`
is the top level and `tested-constraints.txt` the verified environment; review
before recompiling.

### Irodori voice registration

Irodori takes a reference WAV rather than a manifest, and its catalog is a
directory the server reads at startup — so `register` and `unregister` restart
the agent for you (`--no-restart` defers it to one `restart`). Voices are
registered with these commands.
`unregister` refuses the default voice. Reference audio and the lexicon are
private data: both are copied into the ignored runtime directory, and neither
source path may reach tracked config.

A voice may take several clips of the same speaker, used as one longer reference
(the checkpoint was trained on concatenated short clips, so it clones more
steadily than from one). Repeat `--voice` in reading order; clips are copied to
`voices/<id>/01.wav`, `02.wav`, … and grouped in `voices/voices.json`, which the
launcher regenerates on every `register` and `unregister`, so a hand-written
alias there is overwritten. A group costs synthesis time (every clip is
re-encoded per request).

`hermes/launchd/irodori-tts-launchctl.sh` takes `install --voice <wav> --id <id>`
/ `register --voice <wav>… --id <id> [--default]` / `unregister --id <id>` /
`register-lexicon --file <json>` / `restart` / `voices` / `status` /
`uninstall` (stop) / `purge` (also deletes the runtime dir).

`install` builds a git checkout of the upstream server plus a uv venv under the
machine-local `~/.hermes/local/irodori-tts/`; the launcher's explicit uv `--python` is
mandatory, since uv otherwise picks 3.12 and the pinned `sentencepiece` has no
wheel for it. The pin is 3.11 rather than upstream's 3.10, because the lock's
3.10 scipy does not load on macOS 27 (reason in `pinned.conf`). The pins file is named `.conf` because `**/*.env` is ignored and
the pins must be tracked. `register-lexicon` validates the JSON and refuses to
write through a symlink, so a file kept elsewhere stays its owner's. The
plugin caches the lexicon per process, so a live gateway needs a restart.

`install`, and every restart of an installed agent, render the plist again and
load the model once in a separate process (`idle_server.py check-model`) before
the agent comes back,
because a service that loads on demand starts healthy even when the model
cannot load. A failure is a warning, and `IRODORI_TTS_MODEL_CHECK=0` skips the
check. On a first install that check is also what downloads the checkpoint. The
checkpoint file it loaded is written to `.env` (`IRODORI_CHECKPOINT`), so the
service loads that file until the next restart: the server would otherwise
resolve the model repository again on every load, and a reload between two
requests could fetch another revision. Without a passing check nothing is
pinned. The idle time survives a restart: an explicit
`IRODORI_TTS_IDLE_UNLOAD_SECONDS` wins, and otherwise the installed plist's
value is kept. A restart that finds the server checkout, its venv, the entry
point or the plist template missing stops before it changes anything and says
to run `install`.

### Character voices

`plugins/tts/character-voice` gives Creator the tools `character_voices` and
`character_text_to_speech`, which call an engine's provider directly, outside
the chain.

- A voice is named as `<engine>:<voice id>`, and nothing else speaks in its
  place: a bare id is refused, an engine that is not ready or declines the text
  is an error, and `tts.fallback.chain` is never read. The same reference voice
  sounds different on each engine.
- An entry without a reference recording is left out of the list: its voice is
  arbitrary from take to take.
- What an engine does not offer (`style`, a seed of the caller's) is refused by
  name, never dropped. Irodori performs emoji and takes `style` and a seed.
  Qwen3 takes neither, and emoji are stripped from its text.
- The same text and seed give the same take while the checkpoint stays. Compare
  decoded samples, not Ogg bytes: the container carries a random serial.

The plugin's docstring has the rest.
