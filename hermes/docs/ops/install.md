# Install and dependencies

How the Hermes binary is installed, how secrets reach it, how the web dashboard
is exposed on the tailnet and which system packages and keys the capabilities
need. Read it when setting up a machine or when a capability reports a missing
dependency.

Part of the Hermes mechanics docs — entry: [`README.md`](../../README.md).

## Installing the binary

Outside the [Brewfile](../../../Brewfile). Run [`./setup.sh`](../../setup.sh) —
an idempotent installer that clones the agent via `ghq` (only if missing), runs
upstream `setup-hermes.sh --runtime-only --test-environment` (Hermes' package
manager, PM, installs the pinned uv, Python and tools, the hash-verified `all`
dependency generation and the checkout's test interpreter), syncs the `EXTRAS`
capability set into that same generation, and publishes the checkout's
launchers into `~/.local/bin`. It makes no shell-rc edits and runs no
interactive wizard. Trim `EXTRAS` at the top of `setup.sh` for a leaner
environment.

```sh
~/.config/hermes/setup.sh     # install (safe to re-run)
hermes --version              # verify
hermes-python --print         # Hermes' own interpreter
```

Requires `ghq` (from `./install.sh --deps`).

- **`setup.sh` installs only the binary.** Run
  [`install.sh`](../../../install.sh) separately for the `~/.hermes/` symlinks,
  and store keys with `keystow set …` (no `.env`).
- **`setup.sh` clones stock upstream, not the patched runtime.** This repo's
  configs assume the `local` branch (upstream plus the local `fix/*` / `feat/*`
  branches); see [README "Runtime dependency: local patches"](../../README.md#runtime-dependency-local-patches).
- **Update with `hermes update`, not `setup.sh`.**
- **Never hardcode a Python path.** PM owns the interpreter and the dependency
  generation; there is no in-tree `venv/`. Helpers that need Hermes'
  dependencies run through [`hermes-python`](../../../bin/hermes-python)
  (`hermes-python <script.py>`, `hermes-python -m <module>`; `--test` selects
  the checkout's test interpreter, `HERMES_AGENT_DIR` overrides the checkout).
- **Never start the live runtime's CLI (`hermes`, `python -m hermes_cli.main`)
  on a throwaway `HERMES_HOME`.** It first installs a dependency set into that
  home; with `HOME` replaced too, it no longer finds the home that owns the
  checkout, takes the launch for an unfinished source update and can build the
  frontends inside the live checkout. Use `hermes-python --test` with
  `HERMES_DISABLE_LAZY_INSTALLS=1`, which skips both
  ([`conftest.py`](../../conftest.py) sets it for the tests), and set the homes
  inside the process: the wrapper starts Hermes' own Python to find the test
  interpreter. The variable alone does not help `hermes`, which has no packages
  on such a home.
- **The full upstream installer is deliberately avoided:** it edits shell rc
  files (`~/.zshrc` is a symlink into this repo), seeds bundled skills and runs
  interactive stages.

## Secrets mechanics

What each keystow folder holds, how the multiplex gateway filters them per
profile and how the helper's one run is kept fast and complete are in
[`../models-auth.md`](../models-auth.md) "Secrets layering"; the maintainer
rules for editing the helper are in [`../../AGENTS.md`](../../AGENTS.md)
"Secrets, auth and accounts".

- **No `.env` files.** Keys live in the macOS Keychain; keystow passes the
  items of its `global/` and `hermes/` folders at launch
  ([`keystow/config.toml`](../../../keystow/config.toml)) to every `hermes`
  invocation, including every profile alias.
- **That launch does not isolate profiles.** Isolation happens in the multiplex
  gateway: each served profile's `secrets.command` runs
  `scripts/profile-secrets.sh <profile>`, because multiplex secret scopes never
  read the process env. The gateway's launcher and that helper take their items
  from keystow through `scripts/keystow-env.sh`, the one place that says which
  items the gateway and each profile get.
- **Store a key with `keystow set <folder>/NAME [type=<type>]`.** The value is
  read from a no-echo prompt (or standard input), never argv; an existing name
  is refused unless `--replace` is given. Read one value in a pipeline with
  `keystow get <folder>/NAME`; list names with `keystow ls <folder>/`. CLI:
  [keystow](https://github.com/craftsamo/keystow). Web3's wallets
  (`wallets/<project>/<NAME>`) and RPC keys (`hermes/web3-rpc/<NAME>`) are
  stored the same way, with `--exposure explicit`
  ([`../access-common.md`](../access-common.md) "Secret scoping").
- **Rotating an API key needs a gateway restart:** resident sessions inherit
  the environment injected at gateway launch.

## Capabilities & dependencies

**System packages** (declared in the [Brewfile](../../../Brewfile)): `ffmpeg`
(TTS / voice audio conversion), `portaudio` (CLI voice mode mic + playback),
`opus` (Discord voice-channel codec).

**Playwright's headless Chromium** has no formula either. `render-page`, in the
shell of the agents that make files ([`plugins.md`](./plugins.md)), draws a page
with the newest one installed, whoever installed it:

```sh
npx playwright install --only-shell chromium
```

**The recognition models of `transcribe`**, in the same shell, are fetched once a
machine at pinned revisions (about 2.5 GB, both under the MIT license) into
`~/.hermes/local/speech-to-text/`. Without them `transcribe` says that they are
missing and nothing else is affected:

```sh
hermes/engines/speech-to-text/install.py   # runs with uv; leaves alone what is in place
```

**The libraries of `render-film`**, GSAP and Three.js, which a page there loads by
their usual address, are installed once a machine and again after a new version
here, into `~/.hermes/local/page-libraries/`. npm holds them to the lockfile.
Three.js stays below 0.188, which drops the passes for WebGL (`GTAOPass`,
`SSRPass`) that a page is written with. Without the libraries `render-film` names
what a page did not get:

```sh
hermes/engines/page-libraries/install.sh
```

**`cua-driver`** (the macOS `computer_use` toolset — background desktop control)
has no Brewfile formula and needs one-time GUI grants:

```sh
hermes computer-use install      # fetches trycua/cua -> ~/.local/bin/cua-driver
cua-driver permissions grant     # grant Accessibility + Screen Recording
hermes computer-use status       # verify
```

`hermes update` refreshes the driver automatically when it's on `PATH`.

Two copies exist: the one `~/.local/bin/cua-driver` links to under
`/Applications/CuaDriver.app` (the one with the TCC grants, updated with
`cua-driver update`), and the one Hermes' package manager pins under
`~/.hermes/tools/`. Hermes' client spawns the pinned copy, but the daemon that
copy reaches is whatever LaunchServices resolves for the bundle id — the
`/Applications` one — and two versions disagree on the daemon contract, so
every `computer_use` call fails with `cua-driver session setup failed`. The
gateway launcher therefore sets `HERMES_CUA_DRIVER_CMD` to the `/Applications`
binary when it exists, so client and daemon are the same build. Keep that copy
current with `cua-driver update`; a running daemon of another version is
stopped with `cua-driver stop` and starts again on the next call.

**`screen-listen` helper** (the Assistant's `screen_listen` toolset — an allowed
app's audio, transcribed; one window of it on video; the user's own voice when
asked) is built from in-tree
Swift with Xcode or its Command Line Tools and needs one GUI consent, one more
each for video and for the user's own voice:

```sh
hermes/scripts/screen-listen.sh identity      # once; a self-signed identity so rebuilds keep the consents
hermes/scripts/screen-listen.sh install       # builds ~/.hermes/local/screen-listen/ScreenListen.app
hermes/scripts/screen-listen.sh grant         # answer "System Audio Recording" once
hermes/scripts/screen-listen.sh grant-screen  # video only: "Screen Recording"
hermes/scripts/screen-listen.sh grant-mic     # own voice only: "Microphone"
```

Contract: [docs/screen-listen.md](../screen-listen.md).

**SearXNG** (the web search floor every web-enabled profile falls back to) runs
as a Docker container; with Docker Desktop installed and running:

```sh
hermes/launchd/searxng-launchctl.sh install   # pulls the pinned image, loads the LaunchAgent on 127.0.0.1:10104
hermes/launchd/searxng-launchctl.sh status
```

Without it the cascade still answers through the vendors and `ddgs`; it only
loses its most reliable layer. Design: [`web-search.md`](./web-search.md).

**API keys** — stored in keystow, in the folders the `hermes` command, the
gateway and each profile read (which gets what:
[`../models-auth.md`](../models-auth.md) "Secrets layering"). Run these
yourself (the value is read from a no-echo prompt, never argv):

```sh
# OpenRouter tiers + moa + vision + video analysis
keystow set hermes/OPENROUTER_API_KEY type=api-key
# Skills Hub
keystow set hermes/GITHUB_TOKEN type=token
# cloud STT (local faster-whisper needs no key)
keystow set hermes/GROQ_API_KEY type=api-key
# web search (see web-search.md)
keystow set global/EXA_API_KEY type=api-key
keystow set global/PARALLEL_API_KEY type=api-key
keystow set global/FIRECRAWL_API_KEY type=api-key
```

Other optional keys: `FAL_KEY` (image/video generation fallback, paid SFX/music;
resolved through the scoped secrets helper — no `.env`, provider-key terminal
passthrough or ElevenLabs subscription setup is needed for SFX),
`ELEVENLABS_API_KEY` (premium TTS / Scribe STT), `XAI_API_KEY` (x_search /
video_gen), `BROWSERBASE_API_KEY` (cloud browser). Bot tokens go in the per-bot
folders (see "Secrets mechanics" above). The web-search backends are in
[`web-search.md`](./web-search.md).
