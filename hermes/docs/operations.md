# Gateway and tracking

How the multiplex gateway runs as a LaunchAgent and which of an agent's files are tracked. Read it before changing the launcher, the plist or the symlink set. Part of the Hermes design docs — index: [`PROFILES.md`](../PROFILES.md).

## Gateway as a persistent service

The **default** profile hosts the ONE multiplex gateway keychain-pure via a
**LaunchAgent**; it serves every profile directory, with no allowlist.
Secondary profiles never run their own gateway (never use
`hermes -p <name> gateway stop` on a role that must stay reachable). Three
tracked, machine-agnostic files in `hermes/launchd/`:

- **`bin/hermes-gateway-multiplex`** — the launcher. Sets its own `PATH` (a
  LaunchAgent can start with a stripped one), `cd`s to the Workspaces root
  ([workspace layout](workspace-layout.md); `~/Workspaces` by default), logs to
  `~/.hermes/logs/gateway-multiplex.log`, re-syncs the Brave clone, then execs
  the checkout's
  `.hermes/bin/hermes gateway run --accept-hooks --external-supervisor`
  through `scripts/keystow-env.sh run gateway --`, which puts every eligible
  `global/` item (messaging names included) except the unlabeled Cloudflare pair,
  and the `hermes/` items without messaging names and without that pair, into the
  process env for raw-env readers and subprocess inheritance (the exact rule is
  in that script; the unlabeled pair is also removed from the inherited
  environment) — the scope-aware keys come per profile from `secrets.command`
  (see [`models-auth.md`](./models-auth.md) "Secrets layering"). It runs with
  `HERMES_SUPERVISED_CHILD=1` (no `-p` — default is the multiplex host; no
  `--replace` — a KeepAlive respawn must not re-arm takeover). The supervisor
  flags let `hermes update` drain the process and leave the respawn to launchd.
  Every path is `$HOME`-relative; no `.env`.
  When the keystow CLI is missing or a listing fails, the launcher ends with
  status 75 and launchd starts it again (KeepAlive, after its throttle): it
  does not start a gateway while keystow cannot be read. It exports no
  `HERMES_PROFILE`: one process serves many profiles.
- **`ai.hermes.multiplex.plist.tmpl`** — LaunchAgent template with a
  `__HOME__` placeholder (launchd can't expand `~`). Runs the launcher as
  `ProgramArguments[0]`, so the login item reads `hermes-gateway-multiplex`, not
  `sh`. The `ai.hermes` label prefix gives Hermes its launchd identity (drain
  budget from `ExitTimeOut`, restart route), while not being `ai.hermes.gateway*`
  means `hermes gateway install/start/update` never regenerates it over the
  Keychain launcher. `KeepAlive` is `SuccessfulExit: false` (a clean exit parks
  the job; exit 75 and crashes relaunch), `ThrottleInterval` 30,
  `ExitTimeOut` 60 (the per-user launchd domain clamps it there, so the root
  config's `agent.restart_drain_timeout` stays at 50: Hermes reserves 10 s of
  that budget for cleanup and warns at boot when the drain exceeds it).
  `ProcessType` is `Standard`: under `Background` every child
  inherits the CPU and I/O throttling, and a web3 approval hook that reads the
  Keychain then overruns Hermes' 30 s `pre_tool_call` timeout, which blocks every
  tool of that profile for a while. The message sync agents stay `Background`.
- **`gateway-launchctl.sh`** — renders the template (`__HOME__` → `$HOME`) into
  `~/Library/LaunchAgents/` (host-local, never committed) and loads it; on
  install it also unloads the launcher's `LEGACY_LABELS` agents so two
  gateways never compete for the same listeners. `restart` sends SIGUSR1 and waits for launchd's
  relaunch; `install` does the same when the job is loaded and the rendered
  plist is unchanged, because reloading SIGTERMs the gateway as an unplanned
  stop (no turn resume, replies in flight left for the next boot). The
  gateway waits for in-flight turns to finish with no cap
  (`agent.restart_after_turn_timeout` only logs a warning) and only then
  drains, so the launcher waits up to `RESTART_WAIT`, printing what the gateway
  is waiting on every 30 s, and exits 2 rather than forcing the stop when the
  wait passes: the restart is still pending inside the gateway. A quick
  check can shorten the wait with `RESTART_WAIT=60`. `stop` drains the same
  way, but first writes `~/.local/state/hermes/<label>.hold` (outside
  `~/.hermes`, so restoring the home does not lift it), which the launcher
  checks first and exits 0 on, so the job stays parked until `start`.

**Adapters.** No synchronous SQLite in the gateway: gateway DB calls
run off the asyncio loop (`AsyncSessionDB` / `asyncio.to_thread`) because
synchronous access from `_handoff_watcher` blocks the loop every adapter runs
on. The person talks to each agent in its own chat in the Hermes Mobile app /
Webapp, or from the CLI; no messaging bot serves any profile (every agent sets
Telegram and Discord to `enabled: false`, and they have no tools there or in the
root home; [decision](decisions/mobile-access.md)). Cron reports land in the app's Inbox,
and the gateway's lifecycle notices reach the phone through the Mobile
connector's `push`.

**Per-profile tool resolution.** In one multiplex process, toolset resolution
must be memoized per profile scope as well as per registry generation (upstream
behavior) — otherwise warming one profile's `tts` entry hides
scope-registered tools such as character-voice from another.
Registration-only tests and direct CLI synthesis cannot detect this
gateway-specific failure. The runtime's
`tests/gateway/test_multiplex_toolsets_profile_isolation.py`, part of the
continuity check, holds each profile's toolsets to its own config.

Activate on the **gateway host only** (one gateway process owns the Webapp and
webhook listeners; stop any gateway elsewhere first):

```
hermes/launchd/gateway-launchctl.sh install      # render template + load
hermes/launchd/gateway-launchctl.sh restart       # planned restart (drain + resume)
hermes/launchd/gateway-launchctl.sh stop          # drain, then stay down
hermes/launchd/gateway-launchctl.sh start         # lift the hold and start
hermes/launchd/gateway-launchctl.sh status        # check
hermes/launchd/gateway-launchctl.sh uninstall      # unload + remove
```

## Tracking

An agent's tracked files are in `hermes/agents/<agent>/`. How `install.sh`
wires them into its home is in [README "Symlinks"](../README.md#symlinks); what
is tracked and what stays machine-local, and the adoption steps
("Tracking a profile"), are in [`ops/tracking.md`](ops/tracking.md). The board's
`~/.hermes/kanban.db` and `kanban/` ([`ops/kanban.md`](ops/kanban.md)) stay
untracked too.
