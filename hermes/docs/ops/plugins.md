# Plugins

How plugins under `hermes/plugins/` are enabled and grouped, the config
convention for the media backends, and the mechanics of the plugins that have
no design doc of their own. Read it before enabling, moving or configuring a
plugin.

Part of the Hermes mechanics docs — entry: [`README.md`](../../README.md).

## Plugins

`~/.hermes/plugins` is a real directory of links into `hermes/plugins/` (a
flat plugin linked whole, a group as a directory of one link per plugin), and
each profile's `plugins` links to it ([README "Symlinks"](../../README.md#symlinks)).
So a new plugin, like any new file, needs `../install.sh` to link it, and then
`plugins.enabled` (and any toolset) in the relevant `config.yaml`; until the
installer runs, Hermes does not see it. Editing an existing plugin needs no
installer run: its link already points into the repo. After a new plugin, an
enablement change or a change to plugin code the gateway runs, the multiplex
gateway needs one normal drained restart (`/restart` or
`gateway-launchctl.sh restart`); never launch a second gateway.

Each plugin's `plugin.yaml` `description:` says what it is; its design is in the
matching `docs/*.md` (index: [`../../PROFILES.md`](../../PROFILES.md)). Plugin
code layout and the maintainer rules for moving plugins and `_shared/`
directories are in [`../../AGENTS.md`](../../AGENTS.md) "Skills".

- **Groups.** Plugins sit either at the top level or one directory down in a
  group (`<group>/<name>/plugin.yaml`; Hermes reads one level and keys the plugin
  `group/name`). `plugins.enabled` accepts the bare name, but `plugins.entries`
  (e.g. `allow_tool_override`) needs the full `group/name` key: a bare key is
  ignored and the plugin fails to load. Current groups:
  `messaging/` (chat accounts), `social/` (public platforms: note, youtube),
  `web3/` (chain reads, Hyperliquid reads and the wallet), `orchestration/` (specialist
  and session-history transports), `workspace/` (the public drafts, repos and
  registry engines; a local overlay may add more), `guards/` (topology and Worker guards),
  `inspection/` (vision window, video analysis, media inspection,
  listening to an app's audio),
  the media families `image_gen/`, `video_gen/`, `audio_gen/`, `tts/`,
  and `transcription/`. `hermes-achievements` (upstream writes
  its data to a fixed path; per-machine, ignored) stays at the top level. A
  directory with no `plugin.yaml` (`_shared/`) is code, not a plugin.
- **Third-party plugins.** A plugin maintained elsewhere is not linked: the
  runtime installs it at a pinned commit as a real directory beside the links
  (`~/.hermes/plugins/<name>`, keyed by its bare name in `plugins.enabled` and
  `plugins.entries`). `scripts/external-plugins.json` holds each pin and
  `scripts/external-plugins.py` installs (`install`, live checkout only) and
  compares (`status`) it; `install.sh` leaves the directory alone. Never
  `hermes plugins install` one by hand at another commit. A plugin that lives
  in a subdirectory of its repository adds `subdir` (a relative path, no `..`),
  and the installer is given `<repo>#<subdir>`; the directory and the metadata
  key stay the entry's name. A private plugin is pinned the same way in
  `<HERMES_HOME>/plugin-data/external-plugins/local.json` (same schema, linked
  from the private overlay, optional): the script merges it with the tracked
  manifest, and a name in both is refused. Current:
  `git-tools` ([git-tools.md](../git-tools.md)),
  `github-tools` ([github-tools.md](../github-tools.md)),
  `signal-tools` ([signal-tools.md](../signal-tools.md)),
  `telegram-tools` ([telegram-tools.md](../telegram-tools.md)),
  `discord-tools` ([discord-tools.md](../discord-tools.md)),
  `whatsapp-tools` ([whatsapp-tools.md](../whatsapp-tools.md)),
  `cloudflare-tools` ([cloudflare-tools.md](../cloudflare-tools.md)),
  `x-tools` ([x-tools.md](../x-tools.md)),
  `google-tools` ([google-tools.md](../google-tools.md)),
  `substack-tools` ([substack-tools.md](../substack-tools.md)),
  `writing-tools` ([writing-tools.md](../writing-tools.md)) and
  `opencode-tools` ([opencode-tools.md](../opencode-tools.md)).
- **No unattended plugin updates.** Every home sets `plugins.auto_apply:
false`. The runtime's update check runs per served profile and applies what
  it finds unless that key says no, and all homes share one plugins tree, so
  one home left on the default moves a plugin under every other home. Updates
  happen by hand (`hermes plugins update <name>`) or, for a pinned plugin,
  through its pin above.
- **Progress lines.** For a tool with no preview of its own, Hermes shows the
  first argument named `query`, `text`, `command`, `path`, `name`, `prompt`,
  `code` or `goal` in the chat's progress line (a message body or a local path
  as written), or just `<tool>...`. So each plugin tool installs its own
  preview through `_shared/tool_preview.py` at registration: `enums` shows the
  call's `action` (and `kind` where the schema has one), `fixed` a constant
  label for a tool whose arguments are all content, `install` a builder of the
  plugin's own (`specialist_call`'s `work → <target>` with the target checked
  against the roster). Only values
  the schema declares as choices pass, so free text never reaches the line.
  Hermes has no hook for this: the builders go into `agent.display`'s private
  table, one for every profile in the gateway. If an update renames it, the
  plugin logs `tool preview … not installed` and the lines fall back to
  Hermes' own, while the tools keep working. A change applies at the next
  gateway restart. `display.tool_progress: verbose` still prints every
  argument. The line's leading emoji is the `emoji=` each plugin passes to
  `register_tool`; without one Hermes shows ⚙️ in a chat and ⚡
  in the CLI, and `test_plugin_tool_emojis.py` refuses that.

### Owner of a single-writer plugin

A plugin that gives its write actions, owner-only skills or whole tool to one
profile reads that profile from `plugins.entries."<group>/<name>".settings.owner`
(a bare name for a top-level plugin such as `stripe-access`), through
`_shared/owner.py`. Absent, the owner is `assistant`, so a setup that names none
behaves as before. A value that is a profile id (lowercase letters, digits, `_`
and `-`, up to 64, the runtime's own rule) names that profile, which then has
exactly what the Assistant has there: its row, write actions, owner-only skills
and hooks, replacing a reader row it had. Any other value (empty, not a string,
not an id) leaves the plugin with no owner at all and logs a warning once: nobody
gets the owner's tools. The Assistant, when it is not the owner, keeps only a
separate reader row where the plugin has one (the web3 plugins, `youtube-access`).
The setting is per profile like every plugin setting, so every profile that
enables the plugin names the same owner. Read by `web3/evm-access`,
`web3/solana-access`, `web3/hyperliquid-access`, `social/note-access`,
`social/youtube-access`, `stripe-access`, `workspace/workspace-repos`,
`workspace/workspace-drafts`, `workspace/workspace-registry`,
`orchestration/session-history` and `inspection/screen-listen`. A change applies
at the next gateway restart.

### Media stack

Backends are chosen via `*_gen.provider` / `tts.provider` / `stt.provider` plus
`*.fallback.chain`. These custom keys (and top-level ones such as
`video_analyze:`) survive Hermes' config rewrites because `_deep_merge` keeps
user keys.

- **image_gen/image-fallback** (`backend`): `img-codex-xai`,
  `img-xai-codex-fal`, `img-codex-xai-fal` — names spell the order.
  Capabilities: [`../hands/image.md`](../hands/image.md) "Image generation
  capabilities".
- **video_gen/video-fallback** (`backend`): `vid-xai-fal` (Grok Imagine → FAL),
  `vid-fal-xai`.
- **inspection/video-analyze-mimo** (`standalone`): overrides `video_analyze`
  with config-driven backends, so `auxiliary.vision` can stay `auto` and images
  route natively to the main model. **Pinning `auxiliary.vision` to a
  video-capable model disables the main model's native image vision.** The
  whole video goes to `video_analyze.backends` (a list of `{provider, model}`,
  tried in order; the single `{provider, model}` form and the OpenRouter MiMo
  default still read), through `plugins/_shared/media_backends.py`: an error,
  or a reply with no text after one retry, moves to the next backend, and the
  result names the backend that answered and the ones that failed. Each
  backend is called directly, not through `async_call_llm`, whose capacity
  fallback would send the video to a provider the list does not name. A reply
  that is only reasoning counts as no answer, since a model that never saw the
  video describes one anyway; when every backend fails, the tool says so
  rather than returning a guess. An answer cut off at the output limit is a
  failure too: a thinking model spends the cap on hidden thoughts first, so a
  small cap returns the opening of an answer as a success. The cap (16,384
  tokens; a section's own `max_tokens` overrides it) leaves room for those
  thoughts, the prompt asks the question before the description, and a partial
  answer comes back, marked `truncated`, only when no backend answered in full.
  A higher cap does not buy a longer answer once the 180 s request timeout is
  the limit.
- **inspection/audio-analyze** (`standalone`): the `audio_analyze` tool for the
  Assistant, researcher and audio-creator. One recording (a local file or an
  http(s) URL; wav, mp3, m4a, aac, ogg, opus, flac or aiff, up to 14 MiB)
  goes whole, as `input_audio`, to `audio_analyze.backends` through the same
  `media_backends` rules as `video_analyze` (default: OpenRouter's
  `google/gemini-4-hydrogen`), which answers about speech, speakers, tone,
  music and other sounds with no local transcription first. The recording
  leaves the machine: the tool is for a request that asked for it, and
  audio-creator's speech and music analysis stays local unless the
  commission's note asks for a remote listen.
- **inspection/media-inspect** (`standalone`): the `media_inspect` tool for
  Creator and the Assistant (`probe`, `frames`, `sheet`; each profile is offered
  its own action list). It never writes next to the input: output goes to a
  fresh run directory under the OS temporary directory, and runs older than
  seven days are removed when the plugin registers.
- **inspection/screen-listen** (`standalone`): the `screen_listen` tool for the
  Assistant: record what one allowed app (Discord by default) is playing on this
  Mac through a Core Audio process tap — a few minutes transcribed locally, or
  a session of hours kept as an m4a under `screen_listen.record_dir`, with
  the app's window on video (ScreenCaptureKit) when asked. The helper app is
  built by `scripts/screen-listen.sh install` and holds the System Audio
  Recording consent (and Screen Recording for video). Contract:
  [`../screen-listen.md`](../screen-listen.md).
- **tts/tts-fallback**, **tts/irodori-tts**, **tts/qwen3-tts**: see
  [`tts-engines.md`](./tts-engines.md). **transcription/stt-fallback**: see
  [`audio-tooling.md`](./audio-tooling.md) "Speech-to-text — fallback chain".
- **tts/characters** is a private-overlay plugin, not in this repo (its path is
  ignored): the character library — `characters` (toolset `characters`) for
  Writer, Assistant and Creator, and the code behind `bin/characters`, whose
  `sync` registers character voices in the local TTS engines. Writer and
  Creator enable it by name; without the overlay the toolset is simply absent.
  Contract: [`../hands/audio.md`](../hands/audio.md) "Character voices and
  performance direction".

### Transports

- **orchestration/specialist-call** gives the `specialist` toolset to assistant,
  creator and marketer. Enable `specialist-call` in `plugins.enabled`,
  `specialist` in the relevant `platform_toolsets` lists, and configure the
  explicit `specialist_call.resident_targets` allowlist. A profile kept in
  the private overlay is added to the plugin's roster by the overlay's
  `local_targets.json`, linked into `~/.hermes/plugin-data/specialist-call/`.
  It ships the skill `specialist-call:manage-conversations` to the same
  callers. Behavior:
  [`../profiles/specialist-calls.md`](../profiles/specialist-calls.md).
- **orchestration/session-history** gives the assistant `hermes_history` (toolset
  `session_history`) and the `/activity` command, and is the code behind
  `bin/ai-history`: [`../session-history.md`](../session-history.md).

### Guards

- **guards/git-tools-guard** holds the third-party git package's human gate,
  A2A and bypass refusals and terminal git policy:
  [`../git-tools.md`](../git-tools.md).
- **guards/opencode-tools-guard** holds the third-party OpenCode package's
  refusals where no person can answer or started the turn, and its progress
  lines:
  [`../opencode-tools.md`](../opencode-tools.md).
- **guards/keystow-interactive** keeps the terminal tool from opening
  [keystow's writable interface](../access-common.md#bypass-guard-ways-around-the-tool)
  in every profile.
- **guards/skill-topology** blocks runtime writes into maintainer skill trees
  (any `skills/` path outside `learned/`, here and in the private overlay)
  through file tools and literal terminal writes, and refuses every
  `skill_manage` edit whose skill, resolved by name with the tool's own
  lookup, is not under the profile's `skills.create_dir` — a lookup that
  cannot run fails closed. A Hermes home's own `skills/`, `learned/` included,
  is closed to the file tools and to literal terminal writes as well, since
  only `skill_manage` asks the person's approval. A V4A patch whose header is
  not whole on its own line is refused wherever it writes, since the runtime
  still carries out a move split over two lines. It does not intercept the
  dashboard editor, the `/skills approve` replay or arbitrary program writes —
  one into a maintainer tree shows in `git status` after the fact
  ([`skills.md`](./skills.md) "Skills").
- **guards/clarify-context** refuses a `clarify` whose subject the user has not
  seen: nothing visible since their last message and no question `context`, or
  `MEDIA:` tags in a reply of the current turn that the question's `context`
  does not carry (reply attachments arrive after the turn, so after the card;
  `context` attachments arrive before it). Gateway
  notifications do not count as the user speaking. It needs the hermes-agent `feat/clarify-context` patch
  (the `context` field, delivered and verified before the card) and stands down
  with a warning on a runtime without it. Enabled where `clarify` is allowed:
  the Assistant and Marketer.
- **guards/media-spend** refuses what costs money or sends the person's file
  out (`image_generate`, `video_generate`, a fal `sfx_generate` or
  `music_generate` job, `audio_analyze`, `video_analyze`) in a turn a group
  chat, a Kanban run, cron, a webhook or inbound A2A started, or where no person
  is present (`human_gate.no_human`). A turn another agent's `message_agent`
  started goes through (`allow={BOT_AUTHOR}`): its request carries the cap the
  person approved in the asker's chat, which the agent's prompt keeps and the
  guard cannot read. A job's `next` follows the engine frozen in its
  `state.json` (an unreadable one counts as a spend); free local generation
  and `resume` go on. Enabled in the team's media agents' configs
  (`agents/`) only, never in `profiles/`.
- **guards/file-scope** keeps the runtime's file tools inside the workspace. It
  refuses a `write_file` or `patch` outside a job folder
  (`<root>/.agent/<job>/`, or `<root>/<area>/<Group>/.agent/<job>/` in an area
  that is not sensitive) and a `read_file` or `search_files` outside
  `<root>/.agent`, those areas and the profile's own Hermes home. A write is
  judged where a link leads, and a link itself is neither deleted nor moved; a
  file reached in a container or on a remote host is outside. A read runs only
  on one path that exists, which the guard hands the
  runtime as resolved, since a missing one is read otherwise (split into several
  paths, or opened under another spelling). The local images a `delegate_task`
  hands its children follow the rule of a read. No tool's `path`, `file_path` or
  `workdir` names a place in a sensitive area, and a refused call loses all
  three: the runtime adds the `AGENTS.md` found beside such a place to the
  call's result, a refused one's too. A call that names a file or a place and
  cannot be checked is refused (fails closed). It takes no setting and asks nobody.
  What another tool reaches otherwise is not judged, so it is for an agent
  without a terminal. A file attached in the desktop app from inside the
  workspace is read where it lies, so one outside these places is refused; from
  anywhere else it is copied into the home first. Enabled by Searcher alone.
- **guards/cron-manifests** replaces the built-in `cronjob_manage` (same name
  and schema; `plugins.entries."guards/cron-manifests".allow_tool_override:
true` is required, or Hermes keeps its own tool) so a job the agent creates
  is a `cron.d/<name>/` directory of its profile that cron-sync turns into the
  job, an update rewrites that directory, a removal deletes it with the job,
  and a job tracked in a repository is refused. `list` and `run` are the
  runtime's. With `settings.person_only: true` it makes and changes a job only
  in a turn the person typed or spoke: not in one another party started
  (`human_gate.automatic_turn`), nor in one Hermes started by itself in the
  agent's own chat, such as another job's report (`wakes.py` of the
  `opencode-tools-guard`). A request a program sends through the CLI passes as
  typed: what can run a command could make the job itself. Enabled where the
  `cronjob` toolset is. Contract:
  [`cron.md`](./cron.md).
