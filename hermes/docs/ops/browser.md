# Browser

How browser tools attach to a real, signed-in Brave profile through a cloned
bundle, and the invariants that keep logins from being invalidated. Read it
before touching `browser.*` config, the Brave clone, or anything that relaunches
a browser.

Part of the Hermes mechanics docs — entry: [`README.md`](../../README.md).

## Browser

The real-profile path depends on local hermes-agent patches; run
`scripts/check-local-patches.sh` after every `hermes update` (a missing patch
fails silently at runtime, e.g. browser isolation).

**Routing and precedence.** With `browser.backend` unset, `browser_exec` runs the
pinned Browser Use harness on Hermes' own Python and attaches it over CDP to the
endpoint Hermes resolves; it is the only browser tool. A `BU_CDP_URL` /
`BU_CDP_WS` in the **process env** wins over everything, silently — it is copied raw from `os.environ`, so under
multiplex one value pre-empts real-profile browsing for every profile. Never add
either key to a keystow folder the gateway launcher passes (`global/`, `hermes/`).

**Real-profile pins.** Which agent has a browser at all follows from its tool
list. The Assistant has the signed-in profile
([`config.example.yaml`](../../agents/assistant/config.example.yaml)). Only a
profile that needs the owner's logins sets
`browser.use_real_profile: true`, `real_profile_pin:` (a Brave profile
**directory** — the `Local State → profile.info_cache` key, not the display
name) and `real_profile_binary:` (the clone, `scripts/brave-agent-sync.sh
path`), in its real `config.yaml`; the tracked examples set none. A browser
without them is upstream's on-demand packaged Chromium in a throwaway
profile. To sign an agent in, log in to services in its pinned profile in the
everyday Brave; cookies/logins are merged into the profile's ignored
`browser-profile/brave@<profile directory>/` on every cold clone launch. There is no separate
headful login step.

- **One Brave profile per consenting Hermes profile, never shared** — Google
  rotates its session cookies and treats an older value as a stolen session, so
  every client sharing one Google login signs the others out.
- **The owner must not browse in a pinned profile** — the owner is one more
  client of the same rotation. Log in, close, work elsewhere; "log in again" in
  the everyday Brave just supersedes the clone's session and moves the sign-out.
- **Preconditions never switch accounts:** the macOS default browser must be
  Brave, the pinned profile directory must exist, and the clone binary must be
  executable. When one fails, the call does not fall back to another profile:
  it runs on a fresh, signed-out browser and its result carries a
  `real_profile_unavailable` note naming the cause. A signed-out page in a
  pinned profile's work therefore means a failed precondition, not a lost login.

**Why a cloned bundle.** macOS treats one app bundle as one running app, so while
a headless Brave launched from `/Applications/Brave Browser.app` is alive, the
everyday Brave cannot open. An APFS clone (`cp -Rc`) at another path has no
shared identity, and its untouched signature still satisfies the Keychain
`Brave Safe Storage` ACL (bundle id + team, not path), so cookies decrypt
without a prompt. The clone lives in the machine-local
`~/.hermes/local/brave-agent/Brave Agent.app`; the gateway launcher runs
`scripts/brave-agent-sync.sh sync` before every start to re-clone on version
drift. **Never edit the clone** — any change breaks the signature and with it
cookie decryption; re-clone instead. `browser.real_profile_binary` is honored
only through a local patch; without it the real bundle launches and the Dock
clash returns.

**Clone lifetime.** The clone starts with `--remote-debugging-port=0` and lives
until the Hermes process that launched it exits (only the atexit hook reaps it),
so one headless Brave stays running per profile that has browsed.
Each Hermes home gets its own real-profile browser (the launcher keys it per
home). `browser_exec` drives a browser through Browser Use harness daemons, which
upstream keeps per Hermes home. On a shared browser, the clone included, calls
without `session` share one daemon, where each conversation keeps a tab of its
own. A daemon stays on the browser it started on and refuses a call for another,
so a task with a packaged Chromium of its own gets its own daemon and its own
private-URL sidecar (local patch); without it, the second of two such tasks
cannot browse. The browser janitor stops a task daemon once nothing has used it
for ten minutes (or the browser inactivity timeout, if longer), and a later call
of the task starts a fresh one; the clone stays, and stopping a daemon never
refreshes cookies.

**Cookies mirror only on a cold launch.** `_mirror_profile_auth` runs only on the
cold path of `_real_profile_cdp`; a call that finds a running clone attaches to
it and mirrors nothing, also one that outlived a crashed gateway. To pick up a
fresh login, **relaunch the clone, not the gateway**. The cookie store is merged row by row, newest `last_update_utc`
wins, so a relaunch keeps the clone's freshly rotated tokens (local patch;
schema drift falls back to overwrite). Only a completed copy of the same source
profile is merged into; a first copy or a switch to another pinned profile
overwrites the store, so another account's cookies never stay. Deletions do not
propagate: a sign-out in the everyday Brave leaves the clone signed in.

**The launching process must be allowed to read the everyday profile.** A cold
launch copies from the everyday Brave's data directory, so the interpreter that
runs the gateway (`realpath` of its `sys.executable`, the python under
`~/.hermes/tools/`) needs read access to it; on macOS that is Full Disk Access,
because the OS can deny one app's data to another process. The denial surfaces
as "macOS denied this process read access …", which is **not** a lock: only
Windows reads a `PermissionError` on the cookie DB as "browser running" (local
patch), and on macOS neither quitting Brave nor `hermes browser close-profile`
clears it. Grant the interpreter and restart the gateway (a grant reaches only
processes started after it). A surviving clone hides a missing grant until the
next cold launch.

**To relaunch, stop the clone and nothing else.** The next `browser_exec` finds
the process gone, launches the clone cold and hands its new endpoint to the
harness; a harness daemon ends with the clone it was attached to, or fails its
probe and is replaced. So never sweep the harness' pid files, sockets or
directories: send the one clone SIGTERM, and launch nothing. No Hermes command
does this: `hermes browser
close-profile` quits the **everyday** Brave the profile comes from, and turning
`use_real_profile` off deletes the copy. Debugging trap: `Browser.getVersion`
reports `Chrome/…` on Brave, so check the process, not the product string.

**UA gate pages are not a relaunch case.** Sites gating on the UA string reject
headless `HeadlessChrome/<v>`, so the headless launch passes `--user-agent` with
the binary's major version (local patch; headed is untouched). An "update your
browser / unsupported browser" page is a UA gate — never a relaunch case and
never evidence that the owner's login expired.

**Session-restore purge.** The long-lived copy directory would let Chromium's
session restore replay old tabs into every new clone until the browser wedges, and
a first copy would bring the owner's own tabs. So `<profile>/Sessions` and its
encrypted twin `Sessions_Encrypted` are never copied and are purged from the copy
before each launch (local patch). Tab growth is launcher state — never fix it
with prompt-side rules. A clone whose pages and memory keep rising means that the
purge went missing.

**IndexedDB-backed logins.** The snapshot excludes `IndexedDB` (it wedges a fresh
renderer) and only auth DBs re-sync per launch, so a site that keeps its session
there (WhatsApp Web) arrives signed out even when the everyday Brave is signed
in. Such a site needs its own login **in the clone** (WhatsApp: pair it as a
separate linked device); that persists across relaunches but not across a
snapshot rebuild or `use_real_profile` going off. **Never copy IndexedDB across
profiles** — for WhatsApp that shares one linked-device identity between two
clients, the same failure as a shared Google session.

The worker-facing rule (spawn your own browser with port 0, never attach to
Hermes' instance) belongs into the `AGENTS.md` of the folder they work in.
