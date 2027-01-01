# Services and launchers

The LaunchAgents and engine/launcher scripts the Hermes setup runs: naming
rules, what each launcher manages and where its design lives. Read it before
adding, renaming or restarting a service, or when you need the command that
manages one.

Part of the Hermes mechanics docs — entry: [`README.md`](../../README.md).

## Services and launchers

LaunchAgents are host-rendered from the templates in `launchd/`; the rendered
plists land in `~/Library/LaunchAgents/` and are never committed.

**Naming.** The live gateway is `ai.hermes.multiplex` — it must start with
`ai.hermes` (Hermes reads its launchd identity from that prefix) and must not be
`ai.hermes.gateway*` (`hermes gateway install` would overwrite it). The one
other gateway is the staging root's, `ai.hermes.staging`
([build.md](../../agents/build.md#the-staging-root)). Every other
LaunchAgent is `local.hermes.<plugin-or-engine>.<role>`, managed by the matching
`launchd/<plugin-or-engine>-launchctl.sh`, so it never looks like the gateway to
Hermes. Each plist's `ProgramArguments[0]` is a `launchd/bin/hermes-<name>`
launcher that only `exec "$@"`, so Login Items and Background Items show that
name instead of "Python".

### Gateway

`launchd/gateway-launchctl.sh {install,restart,stop,start,status,uninstall}` manages the
multiplex gateway (`ai.hermes.multiplex`), **one host only** (one process owns the
Webapp and webhook listeners). **Restart = `restart`** (or `/restart` in chat): SIGUSR1, the
gateway's planned restart — it waits for running turns to finish with no cap,
drains the rest, marks interrupted turns to resume, exits 75 and launchd
relaunches it. The launcher waits up to `RESTART_WAIT` and never forces the stop
(the budget: [operations.md](../operations.md)
"Gateway as a persistent service"). `install` re-renders the plist and takes the same
path when nothing changed; only a changed plist is reloaded, which SIGTERMs the
gateway as an unplanned stop. **Stop = `stop`**: turns finish as for `restart`, then
a hold file, `~/.local/state/hermes/<label>.hold`, keeps the gateway down, also
across a login, until `start`; `install` and `restart` refuse meanwhile.
The hold binds the LaunchAgent only; a Hermes client left open (TUI, Desktop)
may start a gateway of its own, so close them for maintenance.
`uninstall` removes the job. **Never** run `hermes gateway run`
or `restart` in a terminal while it is loaded — a second gateway competes for the
same listeners (`pgrep -fl 'gateway run'` shows this one, and the staging
root's while that runs). Design and plist
semantics: [docs/operations.md](../operations.md) "Gateway as a persistent
service"; rules: [`AGENTS.md`](../../AGENTS.md) "Gateway".

### Engines

**Runtime root.** Every engine's machine-local state — venvs, model weights,
cloned servers and browsers, voice catalogs and bundles, rendered settings —
lives under one root outside the repository: `HERMES_LOCAL`, by default
`~/.hermes/local/`, as `<root>/<engine>/`. The engine directory names
(`web3`, `qwen3-tts`, …) are fixed: the access guards recognise
`local/<engine>` in a command. Every launcher, script, plugin and engine
resolves the root through that one contract, never from its own source
location, and every artifact an engine writes under its directory names
other files there relative to it (the Qwen catalog and its manifests, the
Stable Audio marker and weight links) —
so the root can move, and `HERMES_LOCAL` is the only thing that has to know
where it is. What the launchers render for launchd (plists, Irodori's `.env`,
SearXNG's settings) carries absolute paths by nature and is re-rendered by
`install`. A non-default root is one value for the whole machine: the
gateway's environment (the plugins read it once at load), every launcher
`install` and every maintainer command must see the same `HERMES_LOCAL`, and
its engine directories keep their names, which the access guards recognise
in either spelling (`local/<engine>`, `$HERMES_LOCAL/<engine>`).

- `launchd/qwen3-tts-launchctl.sh {install,register,unregister,voices,status,uninstall}`
  — Qwen3-TTS on `:10102`; see [tts-engines.md](tts-engines.md) "Qwen3-TTS voice
  catalog".
- `launchd/irodori-tts-launchctl.sh {install,register,register-lexicon,unregister,restart,voices,status,uninstall,purge}`
  — Irodori-TTS on `:10103`; see [tts-engines.md](tts-engines.md) "Irodori voice
  registration".
- `launchd/searxng-launchctl.sh {install,restart,status,uninstall}` — SearXNG
  metasearch on `127.0.0.1:10104` (`SEARXNG_PORT` overrides), the keyless floor
  of the web search cascade; see [web-search.md](web-search.md) "Floor". It runs
  the container pinned in `engines/searxng/image.lock` through Docker Desktop
  (`scripts/searxng-run.sh` in the foreground, so launchd owns its lifetime) and
  renders `engines/searxng/settings.yml.tmpl` into `~/.hermes/local/searxng/`
  with a host-generated cookie key. Hermes engine ports run `1010x`; pick the
  next free one for a new engine, never a common development port.

### Webhook tunnel

`launchd/cloudflared-launchctl.sh {install,restart,status,uninstall}` keeps a
Cloudflare Tunnel connector (`local.hermes.cloudflared.tunnel`) running, so a
public hostname reaches the gateway's loopback webhook listener on `:8644`
([webhook.md](webhook.md)). It carries machine ingress only: the Webapp and
OpenCode stay on the tailnet ([mobile.md](mobile.md)). The tunnel is a dashboard-managed one (Zero Trust
→ Networks → Tunnels): the dashboard, or the Assistant's
`cloudflare_tunnel_route_*` tools ([cloudflare-tools.md](../cloudflare-tools.md)), says which hostname maps to `http://127.0.0.1:8644`, and the
hostname never enters a tracked file.
This machine holds only the connector token, the keystow item
`hermes/cloudflare-access/CLOUDFLARE_TUNNEL_TOKEN`, stored with:

```sh
keystow set hermes/cloudflare-access/CLOUDFLARE_TUNNEL_TOKEN type=token --exposure explicit
```

`explicit` keeps the item out of every automatic launch; `install` and `restart`
check that it exists with `keystow show`, and at start
`scripts/cloudflared-run.sh` passes it to `cloudflared` as `TUNNEL_TOKEN`
through `keystow run`, by name, never on a command line.
`cloudflared` itself comes from Homebrew and is told not to self-update under
launchd (`--no-autoupdate`); `status` reads its readiness on
`127.0.0.1:20241/ready` (`CLOUDFLARED_METRICS_PORT` overrides). Route the
hostname to the webhook path prefix of each profile that has a route
(`p/<profile>/webhooks`, one rule each) rather than the whole origin: the
listener answers every unsigned POST with a 4xx anyway, but the health and
profile-ingress paths need not be public.

### Account sync agents

What keeps the local mirror of a chat account current belongs to the account's
package and is managed by the `service` commands of its command line, never by a
launcher of this repository: [Signal](../signal-tools.md),
[Telegram](../telegram-tools.md), [WhatsApp](../whatsapp-tools.md),
[Discord](../discord-tools.md).

### Engine and access scripts

Not LaunchAgents: they build an engine (a hash-locked venv, or a helper app from
in-tree sources, under the machine-local `~/.hermes/local/`) and report state without printing
secrets.

- `scripts/youtube-access.sh {install,status}` — the youtube-access yt-dlp venv
  and Deno/ffmpeg; see [docs/youtube-access.md](../youtube-access.md).
- `scripts/web3.sh {install,status,addresses,new-wallet}` — the web3 engine venv,
  stored wallet items and keys by name, and new Hermes wallets; see
  [docs/web3.md](../web3.md).
- `scripts/screen-listen.sh {identity,install,status,grant,grant-screen,grant-mic}` — the
  screen-listen helper app (built with the system Swift toolchain, not a venv,
  signed with a local identity so rebuilds keep their consents), which
  processes are playing audio, the one-time System Audio Recording consent,
  and the Screen Recording one for video; see
  [docs/screen-listen.md](../screen-listen.md).
- `scripts/brave-agent-sync.sh {sync,check,path,remove}` — the real-profile Brave
  clone ([browser.md](browser.md)). `sync` (default) re-clones when
  `/Applications/Brave Browser.app` changed version or the clone is missing,
  terminating a running clone first (the gateway launcher runs it before every
  start; run it by hand after a Brave update rather than wait); `check` exits 0
  when the clone matches; `path` prints the `real_profile_binary` value;
  `remove` deletes the clone and any running instance.

## Work continuity and candidates

`scripts/verify-work-continuity.py --runtime <hermes-agent-checkout> --private
<paired-private-checkout>` is the gate before a change that the runtime has to fit
goes live, and after an upstream update; it installs and restarts nothing. It runs
the strict validator, the `--check` of both syncs, paired tests and runtime regressions.
A pass shows that the paired sources fit each other and the runtime, not what a
model does, whether an approval is kept or what a service did. Taking a change
live still needs its own approval, a controlled restart and a look in a fresh
session. Rolling a configuration back undoes no Git or service effect that has
happened. The rules around it: [`AGENTS.md`](../../AGENTS.md) "Candidates and
cutover". To run public tests that read private config against a paired
candidate, set `HERMES_PRIVATE_ROOT=<private-checkout>` (absent = those tests
skip); it selects a source tree for tests, not runtime wiring.
