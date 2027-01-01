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
  group (`<group>/<name>/plugin.yaml`; Hermes reads one level and keys the
  plugin `group/name`). `plugins.enabled` accepts the bare name, but
  `plugins.entries` (e.g. `allow_tool_override`) needs the full `group/name`
  key: a bare key is ignored and the plugin fails to load. Current groups:
  `social/` (public platforms: note, youtube), `web3/` (chain reads, Hyperliquid
  reads and the wallet), `orchestration/` (past sessions, and when an agent asks
  another), `workspace/` (the view of the repositories), `guards/` (what a tool
  may not do), `inspection/` (vision window, video analysis, listening to an
  app's audio), the media families `image_gen/`, `video_gen/`, `audio_gen/`,
  `tts/`, and `transcription/`, `terminal/` (the sandboxed shells), `web/`
  (search, reading and fetching) and `context/` (what a prompt is given);
  `stripe-access` stands at the top level. A directory with no `plugin.yaml`
  (`_shared/`) is code, not a plugin.
- **Third-party plugins.** A plugin maintained elsewhere is not linked: the
  runtime installs it at a pinned commit as a real directory beside the links
  (`~/.hermes/plugins/<name>`, keyed by its bare name in `plugins.enabled` and
  `plugins.entries`). `scripts/external-plugins.json` holds each pin and
  `scripts/external-plugins.py` installs (`install`, live checkout only) and
  compares (`status`) it; `install.sh` leaves the directory alone. Never `hermes
  plugins install` one by hand at another commit. When a pin moves, check that
  each tool in `card_saves.PACKAGE_TOOLS` (`plugins/_shared/`) still does only
  what [its row](../access-common.md#approval-gate) says and that its approval
  key still names the target: a card calls it with nobody there. A plugin that
  lives in a subdirectory of its repository adds `subdir` (a relative path, no
  `..`), and the installer is given `<repo>#<subdir>`; the directory and the
  metadata key stay the entry's name. A private plugin is pinned the same way in
  `<HERMES_HOME>/plugin-data/external-plugins/local.json` (same schema,
  optional, a link into an overlay where there is one): the script merges it
  with the tracked manifest, and a name in both is refused. Current:
  `github-tools` ([github-tools.md](../github-tools.md)), `signal-tools`
  ([signal-tools.md](../signal-tools.md)), `telegram-tools`
  ([telegram-tools.md](../telegram-tools.md)), `discord-tools`
  ([discord-tools.md](../discord-tools.md)), `whatsapp-tools`
  ([whatsapp-tools.md](../whatsapp-tools.md)), `cloudflare-tools`
  ([cloudflare-tools.md](../cloudflare-tools.md)), `x-tools`
  ([x-tools.md](../x-tools.md)), `google-tools`
  ([google-tools.md](../google-tools.md)), `substack-tools`
  ([substack-tools.md](../substack-tools.md)), `writing-tools`
  ([writing-tools.md](../writing-tools.md)), `desk-tools`
  ([desk-tools.md](../desk-tools.md)), `opencode-tools`
  ([opencode-tools.md](../opencode-tools.md)) and `advanced-delegation`, Hermes'
  own plugin with named routes for `delegate_task` children: each route has its
  model, its standing instructions and the toolsets it leaves of the agent's own
  (`delegation.backend: model_map`). Its second mode, which runs a child as
  another agent, stays unused: the child would get that agent's logins without
  its contract or its memory. The Assistant, Researcher, Searcher and Writer
  enable it, each with one route (`reading`) that is the default of its helpers,
  and Engineer with one route (`review`) and no default, so a child that names
  no route runs on Engineer's own model and chain. All five disable its
  `model-routing` skill, whose helper script starts programs. `/delegation` and
  `hermes delegation config` write the configuration, which is a link into the
  private overlay, so a route is changed through both repositories and never
  through them. No agent enables `opencode-tools`, which is kept for later use.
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
  plugin's own. Only values the schema declares as choices pass, so free text
  never reaches the line.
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
`_shared/owner.py`. A value that is a profile id (lowercase letters, digits, `_`
and `-`, up to 64, the runtime's own rule) names that profile, which has the
owner's row, write actions, owner-only skills and hooks, replacing a reader row
it had. Absent or unusable (empty, not a string, not an id, unreadable), the
plugin has no owner and logs a warning once: nobody gets the owner's tools. A
profile that is not the owner keeps the reader's row the plugin has for it. The
setting is per profile like every plugin setting, so every profile that enables
the plugin names the same owner. Read by `web3/evm-access`,
`web3/solana-access`, `web3/hyperliquid-access`, `social/note-access`,
`social/youtube-access`, `stripe-access`, `workspace/workspace-repos`,
`orchestration/session-history` and `inspection/screen-listen`. A change applies
at the next gateway restart.

### Media stack

Backends are chosen via `*_gen.provider` / `tts.provider` / `stt.provider` plus
`*.fallback.chain`. These custom keys (and top-level ones such as
`video_analyze:`) survive Hermes' config rewrites because `_deep_merge` keeps
user keys.

- **image_gen/image-fallback** (`backend`): `img-codex-xai`, `img-xai-codex`,
  `img-xai-codex-fal`, `img-codex-xai-fal` — names spell the order. The first
  two hold the two subscriptions alone, so a spent allowance never becomes a paid
  generation, and they pass over xAI while its subscription has no login, since an
  API key bills the picture. The shape asked for is said at the end of the prompt
  as well: the ChatGPT backend draws in a size and a quality of its own whatever a
  request carries, and xAI takes no shape beside reference pictures. The log says
  why a member gave no picture. The model is offered what the chain's first member
  with a login can do (`capabilities()`): only so do `image_url` and
  `reference_image_urls` appear in the tool at all. So after a re-pin, look at the
  schema of `image_generate` as Creator gets it; the plugin's tests call the chain and
  do not see it. A call that carries pictures passes over a member that takes none.
- **video_gen/video-fallback** (`backend`): `vid-xai-fal` (Grok Imagine → FAL),
  `vid-fal-xai`, and `vid-xai`, the subscription alone: a spent allowance never
  becomes a paid generation, and the chain passes over xAI while its subscription
  has no login, since an API key bills the clip. xAI answers with an address that
  goes out of use, so `vid-xai` saves the clip into the agent's home, where the
  commands of `terminal/job-shell`, which reach no network, can read it. It waits
  and asks again where xAI refuses a clip because it still counts the one before.
  A clip of xAI's has no sound of its own. It is 15 seconds at most, and 10 where it
  follows reference pictures: a longer wish is cut to that and not refused. Creator
  keeps nothing in xAI's storage (`video_gen.xai.storage.enabled: false`).
- **inspection/video-analyze-mimo** (`standalone`): overrides `video_analyze`
  with config-driven backends, so `auxiliary.vision` can stay `auto` and images
  route natively to the main model. **Pinning `auxiliary.vision` to a
  video-capable model disables the main model's native image vision.** The
  whole video goes to `video_analyze.backends` (a list of `{provider, model}`,
  tried in order; the single `{provider, model}` form still reads, and with none
  it is Gemini 3.8 Flash on OpenRouter), through
  `plugins/_shared/media_backends.py`. List two: OpenRouter stops serving a model
  from one day to the next, and then nothing is watched. An error,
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
  the limit. A local video is opened as the runtime opens a picture, so an agent
  whose shell is `terminal/job-shell` sends only what its commands may read.
- **inspection/vision-window** (`standalone`): says which pictures of a step the model
  did not get. Hermes shows a model the newest three pictures of a request
  (`vision_analyze`), and the results of the others read as if they had loaded. Of
  several asked for at once, the first three to arrive are shown, so what has to be
  seen together goes on a contact sheet (`bin/film-sheet`) or into steps of three. The
  same bytes are shown three times a turn at most. A film given whole to
  `video_analyze` is no matter of this. Enabled by Creator.
- **inspection/audio-analyze** (`standalone`): the `audio_analyze` tool for the
  Assistant and Creator. One recording (a local file or an
  http(s) URL; wav, mp3, m4a, aac, ogg, opus or flac, up to 14 MiB)
  goes whole, as `input_audio`, to `audio_analyze.backends` through the same
  `media_backends` rules as `video_analyze` (default: OpenRouter's
  `google/gemini-4-hydrogen`), which answers about speech, speakers, tone,
  music and other sounds with no local transcription first. The recording
  leaves the machine: one that the person gave goes only where the request asks
  for it to be heard. A local file is opened as the runtime opens a picture, so an
  agent whose shell is `terminal/job-shell` sends only what its commands may read.
- **inspection/screen-listen** (`standalone`): the `screen_listen` tool for the
  Assistant: record what one allowed app (Discord by default) is playing on this
  Mac through a Core Audio process tap — a few minutes transcribed locally, or
  a session of hours kept as an m4a under `screen_listen.record_dir`, with
  the app's window on video (ScreenCaptureKit) when asked. The helper app is
  built by `scripts/screen-listen.sh install` and holds the System Audio
  Recording consent (and Screen Recording for video). Contract:
  [`../screen-listen.md`](../screen-listen.md).
- **audio_gen/sound-gen** (`standalone`): the `sound_generate` tool makes music or
  a sound effect from words with the local Stable Audio 3 model, 0.5 to 380
  seconds long and up to six takes a call, and saves them as new WAV files in a
  job folder. `without` keeps events out of an ambience, such as thunder out of
  rain. A take costs nothing and comes within seconds, so there is no plan to
  approve and no count of attempts. The model runs alone on the Mac: a call
  waits up to ten minutes for another one to end. No paid engine stands behind
  it. Enabled by Creator.
- **tts/character-voice** (`standalone`): `character_voices` lists the registered
  voices and `character_text_to_speech` speaks a text in exactly the one that is
  named, as a new file in a job folder. Contract:
  [`tts-engines.md`](./tts-engines.md) "Character voices". Enabled by Creator.
- **tts/tts-fallback**, **tts/irodori-tts**, **tts/qwen3-tts**: see
  [`tts-engines.md`](./tts-engines.md). **transcription/stt-fallback**: see
  [`audio-tooling.md`](./audio-tooling.md) "Speech-to-text — fallback chain".

### Shell and files of an agent that makes files

- **terminal/job-shell** (`terminal.backend: job_shell`) runs an agent's shell in
  macOS's own sandbox, the same on every way in, so no command waits for an
  approval ([decision](../decisions/sandboxed-shell.md)). A command reads the
  system's programs and fonts, the areas of the workspace that are not sensitive,
  the drafts at its root, the caches of the agent's own home (a chat's
  attachments, a generated picture), the recognition models and
  `settings.read_roots`, with a `.env`, a key file and a `.git` closed there too.
  It writes in job folders (`<root>/.agent/<job>/`,
  `<root>/<area>/<Group>/.agent/<job>/`) and in the home's scratch folder, which
  the runtime names to the model and clears, and reaches no network, keychain,
  clipboard, screen, Apple event or launchd. The graphics processor is open to it,
  with a system cache of its own (`ai.hermes.job-shell`), so that a film does not
  wait for the same shaders again. It starts with an environment of its
  own, none of the gateway's: a `python3` with Pillow and numpy (those of Hermes'
  own environment), a default font for ImageMagick, and a ripgrep that passes over
  what is closed. The runtime sends its file tools, and the local pictures that
  `vision_analyze` and `image_generate` open, through the same shell, so an agent
  with it needs no `guards/file-scope`. `read_file` takes a file that is closed to
  the shell for an empty one, so the plugin says that it is closed.
  `bin/render-page` draws an HTML or SVG file as a PNG with Playwright's headless
  shell (`npx playwright install --only-shell chromium`): a full Chrome does not
  start in the sandbox. `bin/render-film` draws a page that moves as an `.mp4`: the
  page runs on the film's own clock, so a frame takes as long as it needs and a
  video in the page shows the frame of its moment, and GSAP and Three.js, named by
  their usual address, come from a copy on this machine
  ([libraries](./install.md#capabilities--dependencies)). It speaks with the browser
  over a pipe, since the sandbox closes this machine's own network too; HyperFrames,
  which serves its page there, does not run in it. `bin/film-sheet` lays the frames
  of a film side by side with their seconds and names its cuts, rests, black and
  silence. `bin/transcribe` writes down what a recording says, and saves it as
  subtitles with the time of each word; `--kana` writes how a Japanese voice
  sounds, which shows a word read wrongly where ordinary recognition writes the
  word that was meant. Both run on this machine
  ([models](./install.md#capabilities--dependencies)). Where the sandbox cannot
  run there is no terminal. The runtime keeps the shell a chat was made with and
  takes up `terminal.backend` again only when a client opens the chat; another
  agent's message opens none. So in a chat that still has another shell the plugin
  refuses every tool until the chat is opened once. After a change of an agent's
  backend, open its Bot Chat in the app. A command in the background is followed to
  its end by the mark every process of a shell carries
  (`terminal/_shared/own_processes.py`), since no command may signal what another one
  started. So one that begins with `kill` is carried out from outside, and one with a
  `kill` further in is told to begin with it. What is left running ends with the chat.
  Enabled by Creator.
- **web/image-fetch** (`standalone`): the `image_fetch` tool saves a picture or a
  font from a public address into a job folder, for an agent whose shell has no
  network. It keeps a file only where its first bytes are those of a picture or a
  font, and overwrites nothing. `film_fetch`, a toolset of its own, does the same
  with a film: an mp4, mov or webm at its own address, or the film of a public post
  on X, which FxTwitter finds without a login. A YouTube video comes through
  `social/youtube-access`, whose download folder `terminal/job-shell` opens.
  Enabled by Creator.

### Shell of the agent that changes code

- **terminal/repo-shell** (`terminal.backend: repo_shell`, toolset `repo_shell`) is
  the workplace of an agent that develops in repositories
  ([decision](../decisions/engineer-works-itself.md)): a shell in macOS's sandbox,
  with the rules it shares with `terminal/job-shell` in `terminal/_shared`, and a tool
  for each way in and out. Enabled by Engineer.
  - **What a command reaches.** It reads the person's checkouts
    (`settings.source_roots`, by default `~/ghq` and `~/Worktrees`), the areas of the
    workspace that are not sensitive, what a chat was given, the machine's own tools
    (mise's and Homebrew's, Xcode's) and `settings.tool_roots`; a `.env`, a key file
    and a login stay closed, and the certificates a tool brings are open. For Apple's
    programs in `/usr/bin` it also reads whether Xcode's licence was accepted and where
    `xcrun` found each of them before. It writes in its copies, in job folders, and in a
    home and a scratch folder of its own, where a package manager keeps its cache. It gets
    none of the person's settings, logins or variables but their name and address for a
    commit. It opens ports of this machine for its own servers, and reaches no other
    program's.
  - **`online`.** A command line that begins with this word, or with `cd <folder> &&`
    before it, reaches the hosts packages come from (`proxy.py`, and `settings.hosts`
    for more) through a proxy on a port from 47630 to 47645, and to its end it sees no
    folder but the copy or job folder it works in: an install step runs what it
    fetched. Every other command finds the package managers told to work offline, so
    that a missing package is an error at once.
  - **`repository_open`** brings a copy to
    `<settings.copies>/<owner>/<name>/<branch>` (by default `~/Worktrees/<agent>`)
    through a bare repository in the agent's home, which no command can write. Git
    works in a copy inside the sandbox only, so a hook or a setting left there never
    runs with the person's rights. A copy nobody touched for 30 days goes at the next
    call; one that holds work GitHub never had stays, without its dependencies and
    builds. A copy is made anew when it is opened again after a command removed all its
    content, or while its settings are not noted as closed and it holds no work.
  - **What a program outside goes by in a copy.** Another program on this Mac may open a
    copy with the person's rights, so no command changes what it goes by: `.git` itself
    and its `config`, `config.lock`, `commondir`, `opencode`, `info` and
    `info/sparse-checkout`; a `HEAD` at the copy's top, with which git would take the
    folder for a repository of its own; OpenCode's `opencode.json`, `opencode.jsonc` and
    `.opencode/` there, but for its skills, agents and commands, and in each folder above
    up to `<settings.copies>`, whole; and those folders themselves, down to the copy's.
    `.opencode/agents/`, which installs write, and `.opencode/commands/` take plain files
    alone, no folder or link, and stay where they are, since OpenCode sends what a link there
    leads to as a prompt. Nor does a command make a link named `AGENTS.md` or `CLAUDE.md` at
    the top, which such a program reads by itself. The limit of both is a swap of two
    entries, which the kernel does not ask about. A checkout leaves OpenCode's settings, such
    a `HEAD` and such a link out, also a `CLAUDE.md` that is a link to `AGENTS.md`, and a
    folder of agents or commands whole where the commit has a link in it. A repository with
    such settings or `HEAD` under a spelling git does not leave out is not opened. A change
    to any of this is the person's to make.
  - **Git in a copy.** The copy's own settings say what holds outside the sandbox: `origin`
    on GitHub and no hook. What holds inside alone they include from below
    `~/.repo-shell/` in the shell's home, which git outside does not find: there
    `git fetch origin` brings what the bare repository has, hooks run, a submodule is
    fetched, and a `git config` that cannot write the copy's file writes one the copy
    names there (`bin/git`).
  - **A repository inside a copy** keeps settings that commands write, since the rules
    see a folder that is moved in and not what it holds, and git starts the program they
    name as it compares the copy's files. So the person's own git settings (`git/config`
    of this repository, installed as `~/.config/git`) let git compare none below
    `~/Worktrees/engineer`: `git status` stops there and says why, `git log` works, and
    `git -c index.threads=1 status` goes ahead. Another folder in `settings.copies` needs
    a line of its own there. The stop holds where git starts in the copy itself. In a
    folder that is a repository of its own, which a command may have left there, that
    one's settings win, `index.threads` included, and `git log` there can start a program
    too. So a person runs no git in such a folder, and a program that opens a copy opens it
    at its top. Nor does the stop reach a git started without those settings, or one that
    compares a copy's files for a repository elsewhere, as OpenCode's snapshots do.
  - **The launcher.** A program beside Hermes that runs commands in a copy, such as OpenCode's
    service, starts `plugin-data/repo-shell/bash` in the agent's home in the place of bash: a
    link to `launch.py`, which a chat's shell and the tools leave there with what it needs. A
    command gets there what one of the chat's shell gets, `online` too, and none of the
    caller's variables; whatever is in the way ends it with status 126. It needs no gateway.
    It runs in a copy noted as closed and nowhere else, never outside the sandbox, and it
    opens and delivers nothing and shows no card. What an `online` command left running
    keeps the rule for its port, so it reaches the package hosts again while another
    `online` command has that port. No chat ends what a command left behind: a later
    command's `kill` in the same copy does.
  - **`repository_deliver`** takes the branch into that repository, reads its commits
    there and sends it with its pull request. For the owners in `settings.owners` it
    needs no card, `settings.deliveries_per_day` times a day, whether the person, a
    teammate, a group chat, a schedule, a webhook, a Kanban run or a card's report
    asked; for any other owner it shows one. An empty repository gets its first
    branch, which can have no pull request; from then on it refuses the default
    branch. It also refuses a secret
    in a commit or in the words, an update by which somebody else's commits would go,
    and a repository that has another name or owner by now. In a turn the person neither
    typed nor spoke (`human_gate.no_human`, and `wakes.py` of the `opencode-tools-guard`
    for one Hermes starts by itself in the agent's own chat, such as a `/goal`
    continuation) it also refuses, where they answered no card for it, a change to a
    workflow, a branch that was on GitHub before and has no open pull request, since
    something may be served from it, and a title or a body that mentions somebody, by the
    rule for [a Kanban card's issue](../github-tools.md#what-a-card-may-file). Every call
    says what the change touches. Where that is access, money, stored data or concurrency
    it also says what the review found, or nothing is sent. `settings.checks`
    names a program of the person's for a repository, which gets the commits and the
    words first and can turn them down. It takes the words as a commit message, so a
    line of theirs that begins with `#`, a heading, reaches it one space in.
    `settings.owners` and `settings.checks` also bound
    [what a Kanban card files](../github-tools.md#what-a-card-may-file) on GitHub.
  - **`run_outside`** runs one command with the person's rights, on a card that shows
    the whole of it, in the person's turns alone.
  - **This repository's tests and validator** run in the shell through
    `hermes-python --test` ([README "Commands"](../../README.md#commands)). Without that
    word `hermes-python` prepares the install first, which the shell only reads, and
    stops. A test that needs what no command in a sandbox has, such as a sandbox of its
    own or the list of processes, carries the marker `outside_a_sandbox`
    (`conftest.py`): it is left out there and says why.

### Context

- **context/tracked-memory** shows an agent the memory kept in Git beside what it
  learned by itself: [`memory.md`](memory.md). It registers no tool and takes no
  setting. Enabled in every agent.

### Orchestration

- **orchestration/session-history** gives the assistant `hermes_history` (toolset
  `session_history`) and the `/activity` command, and is the code behind
  `bin/ai-history`: [`../session-history.md`](../session-history.md).
- **orchestration/teamwork** puts a short section in the system prompt on when
  to ask a teammate and when to finish alone, and refuses two kinds of
  `message_agent` calls, saying what to do instead: in a turn a teammate's
  message started, or one that cannot be read, every call but the one that takes
  back an own request; in every turn, one that names the root agent. The section
  also says that a change of code is asked of no teammate and goes on a card. In a
  group chat another section stands in its place: how to lead a request, and how to
  answer when asked for a part of one. It takes no setting and registers no tool.
  Enabled in every agent, and not in the root home, whose agent owns no work
  ([decision](../decisions/working-together.md)).

### Guards

- **guards/opencode-tools-guard** decides which turns drive a run of the
  third-party OpenCode package (the person's, a run's own notice, a scheduled
  job and a card's run, the last two on a kept answer and a number a day), that
  a new run starts in a copy of a repository, and what its progress lines show:
  [`../opencode-tools.md`](../opencode-tools.md). No agent enables it; its
  `wakes.py` serves the guards below and `terminal/repo-shell`.
- **guards/keystow-interactive** keeps the terminal tool from opening
  [keystow's writable interface](../access-common.md#bypass-guard-ways-around-the-tool)
  in every profile, and reads no command of a sandbox, which reaches no keychain.
- **guards/skill-topology** blocks runtime writes into maintainer skill trees
  (any `skills/` path outside `learned/`, here and in the private overlay)
  through file tools and literal terminal writes, and refuses every
  `skill_manage` edit whose skill, resolved by name with the tool's own
  lookup, is not under the profile's `skills.create_dir` — a lookup that
  cannot run fails closed. A Hermes home's own `skills/`, `learned/` included,
  is closed to the file tools and to literal terminal writes as well, since
  only `skill_manage` asks the person's approval. A V4A patch whose header is
  not whole on its own line is refused wherever it writes, since the runtime
  still carries out a move split over two lines. It reads no command of a sandbox
  (`terminal/job-shell`, `terminal/repo-shell`), which reaches no skill. It does not
  intercept the dashboard editor, the `/skills approve` replay or arbitrary
  program writes — one into a maintainer tree shows in `git status` after the
  fact ([`skills.md`](./skills.md) "Skills").
- **guards/clarify-context** refuses a `clarify` that does not stand alone: its
  first question opens with what it is about, on a line of its own, since the
  person sees the card and not what the model thought or wrote beside the call
  ([decision](../decisions/questions-stand-alone.md)). It looks for the line and
  judges no wording. Enabled in every agent.
- **guards/media-spend** refuses what costs money or sends the person's file
  out (`image_generate`, `video_generate`, `audio_analyze`, `video_analyze`) in a
  turn a group chat, a Kanban run, a card's report, cron, a webhook or inbound
  A2A started, or where no person is present (`human_gate.no_human`). A turn
  another agent's `message_agent` started goes through (`allow={BOT_AUTHOR}`):
  its request carries the cap the person approved in the asker's chat, which the
  agent's prompt keeps and the guard cannot read. Free local generation goes on.
  With `settings.pictures_per_day` an `image_generate` is held by that number a
  day instead, since a picture out of a subscription costs
  nothing by itself: a turn the person, a teammate, a group chat, a Kanban run, a
  card's report or a scheduled job started may ask for one until the local day's
  calls reach it
  (counted in `plugin-data/media-spend/` of the agent's home).
  `settings.clips_per_day` holds `video_generate` in the same way, and
  `settings.listens_per_day` and `settings.watches_per_day` hold `audio_analyze`
  and `video_analyze`, a call of which costs about a cent.
  Enabled by Creator, which sets all four. Its number of clips stays small, since
  `x_search` draws on the same allowance.
- **guards/person-turns** keeps what acts on the machine to the turns the person
  started: the terminal, code execution, the browser, computer use,
  `screen_listen` and the writes of the file tools. It refuses them in a turn
  another agent's `message_agent`, a command of another turn, a group chat, a
  Kanban run, a card's report, cron, a webhook or inbound A2A started
  (`human_gate.automatic_turn`; a turn that cannot be read is refused too), so
  there the agent reads and answers. The guard of an account's tools refuses
  their writes in such a turn, but for
  [the few saves](../access-common.md#approval-gate) of a Kanban run; a shell, a
  signed-in browser or a file that runs later would be a way around it. The tool
  lists do not close that way: another agent's message runs in the agent's own
  chat, on that chat's list, and a scheduled job may name toolsets of its own
  (`enabled_toolsets`). The turns
  Hermes starts by itself in the person's chat keep the tools, save the one a
  card's report starts, whose text another agent wrote. In a Kanban run
  that no other door started, `write_file` and `patch` also act below a job
  folder, where a card leaves its result: every place the call names lies below
  one (the folders `guards/file-scope` takes), a link itself is neither deleted
  nor moved, and a call that cannot be checked is refused. The guard takes no
  setting and asks nobody. Enabled by the Assistant, whose browser is signed in
  as the person, and by the root home, whose agent has a terminal and a browser.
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
  hands its children follow the rule of a read, and so does the local file a
  `vision_analyze` opens, which is named absolutely (the runtime opens a
  relative name in the process's directory) and handed over as resolved. No
  tool's `path`, `file_path` or `workdir` names a place in a sensitive area, and
  a refused call loses all three: the runtime adds the `AGENTS.md` found beside
  such a place to the call's result, a refused one's too. A call that names a
  file or a place and cannot be checked is refused (fails closed). It asks
  nobody. `settings.home_dirs`, a list of folder names (none by default), opens
  `<HERMES_HOME>/<name>/` of the running profile to `write_file` and `patch` in a
  turn the person started, and in no child: not in one another party started
  (`human_gate.automatic_turn`), nor in one Hermes started by itself in the
  agent's own chat (`wakes.py` of the `opencode-tools-guard`), nor in a
  `delegate_task` child (`human_gate.child_refusal`). The folder itself is
  neither deleted nor moved. A name Hermes uses itself, or any other value that
  cannot be used, opens no folder.
  `settings.children_only: true` keeps the guard to the `write_file` and `patch`
  of a `delegate_task` child (`human_gate.child_refusal`, so a call that cannot
  be told apart counts as a child's): the agent's own calls and a child's reads
  go on unjudged. A value that is no boolean leaves the guard in full.
  What another tool reaches otherwise is not judged, so in full it is for an
  agent without a terminal. A file attached in the desktop app from inside the
  workspace is read where it lies, so one outside these places is refused; from
  anywhere else it is copied into the home first. Enabled by Searcher,
  Researcher, Writer and Marketer, and by the Assistant for its helpers
  (`children_only`).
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
- **guards/kanban-cards** holds the cards agents hand each other on the Kanban
  board, in the runtime's `kanban_*` tools. The reads are open in every turn. A
  card's run completes, blocks, comments on and keeps alive its own card and
  makes none. A chat makes and changes cards in a turn the person typed or
  spoke, one a card's report started, and one that brings a teammate's answer, a
  finished command or a delegation's result, and no delegated child does. The
  tools that attach a file or ask for a review are closed, an unknown `kanban_`
  tool is refused, and so is a board other than `default`. A new card names an
  agent in the root home's `kanban.dispatch_profiles`, a `dir` workspace below a
  job folder and a `max_runtime_seconds` of 3 hours at most, and none of the
  fields that change its model, place or way of running; an agent makes 20 a day
  (counted in `plugin-data/kanban-cards/` of its home). A call that cannot be
  checked is refused. It also puts a short section in the system prompt on how
  to work with cards, for a chat and for a card's run; the chat's says what goes
  on a card, every change of code included. It takes no setting and
  registers no tool. Enabled in the seven core agents, not in the root home
  ([`kanban.md`](./kanban.md)).
