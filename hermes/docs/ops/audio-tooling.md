# Audio tooling

The speech-to-text fallback chain and the maintainer commands for the local
Stable Audio 3 Medium runtime. Read it when changing STT providers or the sound
engine.

Part of the Hermes mechanics docs — entry: [`README.md`](../../README.md).

## Speech-to-text — fallback chain

STT of every home, the root's and each agent's, runs through the
`transcription/stt-fallback` plugin (`stt.provider: stt-fallback`). It tries the
tiers in `stt.fallback.chain` (in `config.yaml`; that key is the only copy of the
order) and returns the first successful, non-empty transcript — outage fallback,
not quality fallback.

- Tiers whose credentials are missing are skipped at runtime, so reorder, add
  or remove tiers by editing `stt.fallback.chain`; credentials come from the
  Keychain (see [`models-auth.md`](../models-auth.md)). `xai` can also fall
  back to the xAI subscription login (`hermes auth add xai-oauth`), but STT is
  API-billed, so `XAI_API_KEY` is preferred there.
- `local` (faster-whisper; `stt.local.*`) needs no key and is the offline floor;
  an empty `stt.local.language` auto-detects.
- `mistral` is excluded by default: its SDK was quarantined on PyPI.

STT serves the gateway (voice input) and CLI voice mode. An agent that works on
sound has `transcribe` in its shell instead, which never leaves the machine
([`plugins.md`](./plugins.md) "Shell and files of an agent that makes files").

## Local Stable Audio 3 Medium runtime

The engine behind the tool `sound_generate` (`plugins/audio_gen/sound-gen`),
which makes music and sound effects. `scripts/stable_audio3.py` runs it; pins
live in `engines/stable-audio-3/` and the install under the machine-local
`~/.hermes/local/stable-audio-3/`:

```sh
python3 hermes/scripts/stable_audio3.py install --accept-terms   # maintainer-only, once
python3 hermes/scripts/stable_audio3.py check [--full]           # readiness / drift
python3 hermes/scripts/stable_audio3.py refresh \
  --previous-adapter /absolute/path/to/previous-stable_audio3.py
```

`--accept-terms` accepts for personal evaluation alone. The upstream code is MIT,
and the weights carry Stability AI's Community License with the Gemma terms:
commercial use takes a registration with Stability AI, which nothing here makes.

Jobs never install or download anything. After a maintainer-only adapter
change, `refresh` verifies the old adapter fingerprint and the complete existing
installation offline before refreshing its marker. It never downloads models,
reinstalls packages, accepts new terms, or rewrites old job receipts.

**Drift.** `check` reports the runtime as not ready, with a `drift:` reason,
when the install no longer matches what `install` recorded and the repository
pins: the adapter source, the pins or the lock changed, or the checkout, a
weight or a locked dependency did. The fast check compares file stats of the
weights and the dependency metadata; `--full` hashes the weights again and reads
the installed versions. It is a version-pin check, not a defence against a
tampered venv.

**Headroom.** The model can decode past full scale, which the upstream writer
would hard-clip. So the adapter applies one constant gain before the samples are
quantized: a take that peaks above -1 dBFS comes down to it, and a quieter one
is untouched. The engine records the gain as `headroom` in the take's
`take.json`. It is no loudness normalization and no limiter. `sound_generate`
publishes the WAV, not that receipt.
