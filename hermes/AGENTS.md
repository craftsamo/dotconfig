# hermes/ — maintainer rules

Rules for whoever edits this subtree: OpenCode, started by the person, in a task
worktree, or Engineer in a copy of its own, which it sends as a pull request. Never the
live checkout (`~/ghq/github.com/craftsamo/dotconfig`, which `~/.config` links into):
its files are live at once. Hermes reads `~/.hermes/` (real directories holding links into
this repo), never `~/.config`, and never loads this file, `README.md` or `docs/`;
a profile sees its `config.yaml` (`agent.system_prompt`), `SOUL.md` and skills, and
the `AGENTS.md` of the folder it works in (`~/Workspaces`).

## Where things live

| Content                                                                               | Home                                                                                                                                                                           |
| ------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Maintainer rules: what must not break when editing, with a one-line why               | this file                                                                                                                                                                      |
| Entry point, symlinks, layout, commands                                               | [`README.md`](README.md)                                                                                                                                                       |
| Mechanics: install, tracking, skills, plugins, services, engines, browser, web search | [`docs/ops/`](docs/ops/)                                                                                                                                                       |
| Who the agents are and how they work together                                         | [`agents/`](agents/README.md)                                                                                                                                                  |
| Behavior contracts: models and auth, the gateway, each account's tools                | [`docs/`](docs/) — index: [`PROFILES.md`](PROFILES.md)                                                                                                                         |
| Why a design was fixed                                                                | [`docs/decisions/`](docs/decisions/)                                                                                                                                           |
| What an agent must know while working                                                 | its contract (`agent.system_prompt` in its `config.yaml`); how a tool works, the skill of the plugin that ships it; rules of the shared working area, `~/Workspaces/AGENTS.md` |

- **One fact, one place.** Change a contract in its owning doc and point to it
  from elsewhere; do not restate it here. A rule belongs here only if editing
  the repo can silently break it.
- **Current state, not history.** No incident narratives, dated verification
  logs, version labels or patch lists in docs — Git history keeps those. Keep
  the rule and one clause of why, so nobody deletes it later as arbitrary. A
  rationale worth keeping becomes a short file in `docs/decisions/`.
- **Runtime knowledge goes where the runtime reads it.** If an agent must know
  something while working, it goes into its contract or into the skill of the
  tool's plugin, not into these docs (Hermes will not see it here).

## Repository and install

- **An agent is a directory of `agents/`; `profiles/` names the homes.** The
  sources of an agent are `agents/<agent>/`, here and in the private overlay, and
  its runtime home is `~/.hermes/profiles/<agent>/`. A path that says `profiles/`
  means the homes: this tree has no such directory, and a file put into one here
  would reach no agent and show no error.
- **Edit here, never `~/.hermes/…`** — the tracked files there are links back
  to this repo, and a profile's `scripts/` holds copies the next `install.sh`
  overwrites. New files need `../install.sh`; `link()` never overwrites a real
  file (it prints `WARN … not overwriting` and skips). Adopt real files with
  the steps in [docs/ops/tracking.md "Tracking a profile"](docs/ops/tracking.md).
  Nothing Hermes writes lands in this tree: `~/.hermes` and the profile homes
  are real directories, and links point from there into the repo, never the
  other way ([README "Symlinks"](README.md#symlinks)).
- **No secrets, no `.env`.** Keys live in the macOS Keychain: keystow passes
  them to `hermes`, and the gateway's launcher and the profile helper take
  theirs through `scripts/keystow-env.sh` (see the `keychain-secrets` skill).
- **Nothing private in this repo, which is public everywhere:** in its files and
  their names, its commits with their messages and authors, its branches, issues,
  pull requests and comments, where an edit leaves the old words in the history.
  Private is what belongs to the person (names, addresses, accounts with their
  plans and labels, businesses, clients), to this machine (its user and host
  name, what it holds, a path that only a task there made) and to the overlay:
  what is in it, by name or by kind. A tool, a note or an issue for a job on the
  machine alone belongs into the overlay. Use neutral examples (`work`,
  `personal`, `Leads`) and opaque labels. The overlay's hooks refuse the names
  they know on commit and push; a refusal is fixed by rewording, never by
  `--no-verify`.
- **`config.yaml` is rewritten by Hermes on load.** Match its output format
  (block style, key order) and keep diffs minimal; never hand-reformat or
  alphabetize. Custom top-level keys survive the rewrite.
- **The real `config.yaml` files are private; the repo tracks
  `config.example.yaml`.** Tests, the validator and a fresh machine read the
  example, so a worktree without the overlay still passes. A change to a
  profile's behavior goes into the example and the private copy in the same
  paired change; the example is also what a person without the overlay gets.
- **`cron/` is not in this repo; a tracked job is a `cron.d/<name>/`
  directory.** Never re-link `cron/` and never re-add it with `skip-worktree`
  (that hid new jobs and broke branch switches). A missing `jobs.json` reads
  as zero jobs, silently — back it up before touching the directory. A job
  worth keeping is `agents/<agent>/cron.d/<name>/` (`job.yaml` + `run.sh`),
  which `install.sh` links and `scripts/cron-sync.py` turns into the job;
  never register one with `hermes cron create` or quote that command in a
  script header or README (a test refuses it). A `run.sh` reads its profile
  from `$HERMES_HOME` (the wrapper exports it), never from its own path,
  which is inside the repository. The sync keys on the `managed` marker, a
  field the runtime does not know: the continuity check proves it survives
  `update_job`, so re-check it after a re-pin. See
  [docs/ops/cron.md](docs/ops/cron.md).
- **A tracked inbound webhook is a `webhook.d/<name>/` directory** of its
  agent (`route.yaml` + optional `filter.sh|.py`), the same shape; never a
  `hermes webhook subscribe` command quoted anywhere, and never a `secret`
  in the manifest (every POST is checked against the gateway's one
  `WEBHOOK_SECRET`, a Keychain item; a tracked-manifests test refuses the
  key). `scripts/webhook-sync.py` derives every profile's `webhook.d/` into
  the **root** home's `webhook_subscriptions.json` — the one listener is the
  root profile's and a served profile's routes answer under `/p/<profile>/`;
  never give a profile a `platforms.webhook` of its own (a second listener
  cannot bind). The derived record carries the same `managed` marker, and the
  continuity check hands every record to the runtime's own route checks. A
  route whose report the person continues is `mode: job` on a `cron.d/` job
  delivering to `inbox`, with a never-coming schedule (`0 0 29 2 *`), not a
  paused one (an event cannot fire a paused job). See
  [docs/ops/webhook.md](docs/ops/webhook.md).
- **A third-party plugin is installed at the commit `scripts/external-plugins.json`
  pins, by `scripts/external-plugins.py`** — never linked from a checkout,
  installed by hand at another commit, or edited in `~/.hermes/plugins`. Its
  npm twin in `opencode/opencode.jsonc` stays on the same release (a test
  holds them equal): both share one account state
  ([docs/ops/plugins.md](docs/ops/plugins.md) "Third-party plugins").
- **Managed skills never get `skip-worktree`**: their changes must stay visible
  in `git status`. Who owns which skill, and how a learned one enters the tree:
  [docs/ops/tracking.md "Tracked vs ignored"](docs/ops/tracking.md).
- **The live checkout is not an isolated test bed.** `~/.hermes` links into
  it, so a branch here is live for anything Hermes reads. Test behavior changes
  in a task worktree with its own overlay links and isolated `HOME`; never
  repoint live links, run candidate install scripts against the live
  configuration, or weaken the live symlink/Git ownership checks to make a
  temporary copy pass. The staging root is the one place a
  candidate runs online, within the limits of
  [agents/build.md](agents/build.md): its own home, nothing linked into live
  paths, no ownership check weakened.

## Profiles and config

- **`SOUL.md` = persona only** (voice/posture). Operating policy lives in
  `agent.system_prompt`; detailed playbooks live in skills. **Never run
  `/personality`** on a profile — it shares the `agent.system_prompt` slot and
  overwrites the operating contract.
- **Both texts are injected whole, so write them as instructions under
  headings** (`# SOUL`, `# Operating contract`, `## …`), never in XML tags:
  nothing refers to a part of them by a tag. A contract repeats nothing a
  conversation is given anyway. An overlay's contract is the
  example's, word for word
  ([decision](docs/decisions/contracts-say-once.md)). `test_personas.py` and
  `test_contracts.py` hold every text to it, the overlay's too.
- **What an agent remembers has two places, each with one writer.** What the
  person confirmed is an entry of `agents/user.yaml` or `agents/memory.yaml`, here
  or in the overlay, changed by a pull request; `memories/` in a home is the
  agent's alone. Never link or copy one into the other: with two writers, what
  brings them together has to guess which side is right
  ([decision](docs/decisions/memory-in-two-layers.md)). Which file and which side
  a line belongs to, how it changes, and how what the agents learned is reviewed:
  [docs/ops/memory.md](docs/ops/memory.md).
- **Keep `default` neutral** — every `--clone` inherits its `config.yaml`.
  Personas, bots and cron belong in named profiles.
- **`platform_toolsets.<platform>` is the effective tool allowlist.** Keep it
  granular (composite toolsets such as `hermes-cli` / `hermes-telegram` expand
  broadly and strip default-off tools), mirror the role in top-level
  `toolsets`, and list each allowed MCP server explicitly or use `no_mcp`, so
  future servers are not inherited by accident. A list leaves out a built-in
  toolset by not naming it, a plugin's only when
  `known_plugin_toolsets.<platform>` names it. A platform with no list is not
  closed: it gets the runtime's default, which holds a terminal and a browser.
  So an agent that may run jobs sets `cron` as well, and a tool it must have on
  no way in goes into `agent.disabled_toolsets`, which alone bounds every
  platform and a job's own list.
- **`agent.*` does not inherit from the root profile** — set it per profile
  ([docs/models-auth.md](docs/models-auth.md)).

## Secrets, auth and accounts

- **The secret helper must succeed in one fast run.** Hermes kills
  `secrets.command` at `helper_timeout_seconds`, and a platform or plugin that
  finds no secret at gateway start stays without it until the next restart. So
  `profile-secrets.sh` finishes well inside that timeout: it lists each keystow
  folder once and reads every value in one `keystow run` (through
  `scripts/keystow-env.sh`), every config keeps the timeout at 60, and you
  never add a `keystow get` per key. What a failed read does and does not
  recover: [docs/models-auth.md](docs/models-auth.md) "Secrets layering". After
  touching the helper, time it:
  `time sh scripts/profile-secrets.sh creator >/dev/null`.
- **Never put `BU_CDP_URL` / `BU_CDP_WS` in a folder the gateway's launcher
  passes** (`global/` or `hermes/`) — under multiplex one process-env value
  pre-empts real-profile browsing for every profile, silently
  ([docs/ops/browser.md](docs/ops/browser.md)).
- **Hermes gets the shared folders' items only.** `scripts/keystow-env.sh` is
  where it is decided: a launch takes the `inject` items directly inside the
  shared folders (`global/`, `hermes/`, and a profile's own `hermes-<name>/`),
  never a sub-folder's: the access plugins' credentials lie in sub-folders,
  and must not reach every profile. keystow's entry for `hermes` takes no
  repository's declaration and names `global/` and `hermes/` alone. The one
  exception is the allowlisted Cloudflare pairs of `hermes/cloudflare-tools/`
  in the secrets of two profiles (next bullet). Each folder is named in its doc;
  the shared rules: [docs/access-common.md](docs/access-common.md) "Secret
  scoping".
- **Cloudflare's tokens go into the secrets of the profiles in
  `CLOUDFLARE_PROFILES` alone.** `keystow-env.sh` adds the
  `CLOUDFLARE_API_TOKEN[_<LABEL>]` / `CLOUDFLARE_ACCOUNT_ID[_<LABEL>]` items of
  the folder `hermes/cloudflare-tools/` through that name filter; never widen the
  filter, add another folder beside it, or put them back into the gateway's
  process env, which every served profile and its terminal sees
  ([docs/cloudflare-tools.md](docs/cloudflare-tools.md#tokens)).
- **The web3 wallet reads `wallets/` and nothing else.** Its signer lists
  `wallets/` once and reads only the items `wallets/<project>/<NAME>` of type
  `mnemonic-phrase` / `private-key`; only names with the word `HERMES` sign or
  count as own, every other wallet is watch-only. The Hyperliquid trader reads
  keys only through the signer's `Secrets`, never on a path of its own, so the
  same rules hold for it, and an order that can add exposure skips its card
  only inside a mandate made on its own card and fitted against the account
  read at submit — never add another way around the card
  ([decision](docs/decisions/hyperliquid-mandates.md)). Never widen the kinds
  or the folder it reads, loosen that name rule, or pass a wallet secret
  through a process environment — a project's own deployer key would start
  signing. Wallets are stored `explicit`, which neither
  `scripts/keystow-env.sh` nor any launch lists (the helper and the gateway's
  launcher take `inject` items of the shared folders only). Never read a wallet
  or an RPC key whose exposure is `protected` or unknown: an unattended process
  would raise a Touch ID dialog. Keep the order wallets are taken in
  independent of the store's listing order: the surviving source of a
  duplicated secret is what quotes and Hyperliquid mandates name. For the
  plugins' owner the web3 tools' hook blocks terminal
  `security …-generic-password` and the keystow commands that reach a value or
  change an item for the same reason ([docs/web3.md](docs/web3.md)).
- **Rotating an API key needs a gateway restart** — the gateway keeps the
  environment it was launched with, and each home's secrets as it read them.
- **OAuth logins from `default` only** (`hermes model` / `hermes auth add`,
  no `-p`). Running one for an agent writes that home's `auth.json`, shadows
  the inherited creds, and for Anthropic forks a single-use refresh token so
  one copy dies at the next refresh.
- **A Claude subscription runs through a provider plugin on the `claude` CLI's
  login; the `anthropic` provider is the Console key lane only.** Keep the
  seeded `claude_code` row suppressed under `anthropic` in every home, root and
  each profile (`scripts/claude-code-suppression.py`), or the Console lane
  silently spends the subscription. A `claude /login` changes which account the
  subscription tiers bill. Mechanics: [docs/models-auth.md "Authentication
  inheritance"](docs/models-auth.md).
- **Tracked configs say `provider: anthropic`.** `config.example.yaml` must run
  by itself, so it names only `provider: anthropic`
  (`test_example_configs.py` enforces it, and no duplicate tier). Where a
  subscription provider plugin is installed, its tiers name that plugin's id
  and `anthropic` is the Console lane, so a config names the lane per tier; a
  Claude tier on the wrong lane is silent (it bills credits, or with no key is
  skipped). Change a chain in the example and in every config made from it
  together. The credit keys' env
  names (`ANTHROPIC_CREDIT_*`) are what the `anthropic` pool reads: renaming one
  empties that entry, in the root `auth.json` and in any per-profile copy.
  Details: [docs/models-auth.md "Console credit lanes"](docs/models-auth.md).
- **Never add a provider, plugin, chain tier or quota reader that reaches
  Google Antigravity with its OAuth login**, in the tracked configs or the
  private ones: Google's terms forbid it and suspend the account
  ([decision](docs/decisions/antigravity-provider.md)).
- **A new Claude model is not covered until checked.** Before adopting one,
  read its breaking changes against the Anthropic adapter's model-id lists
  (`agent/anthropic_adapter.py`: mandatory thinking, thinking off between
  tools; they shape every Console-lane request, and an unknown id gets the
  defaults) and try it on both lanes (a tier that fails every request is
  skipped silently). See
  [docs/models-auth.md "Models and fallback chains"](docs/models-auth.md).

## Gateway

- **One multiplex gateway process** (LaunchAgent `ai.hermes.multiplex`) serves
  every home under `~/.hermes/profiles/` — there is no allowlist, and never a
  second live gateway. No agent runs a messaging bot
  ([decision](docs/decisions/mobile-access.md)): `scripts/keystow-env.sh` hands no
  home a messaging key, none goes into `global/`, and the validator refuses a
  configuration that runs one. Never run
  `hermes -p <agent> gateway stop`: it parks that profile in the shared
  gateway. The staging root runs the one other gateway process, and it carries no
  messaging token ([agents/build.md](agents/build.md)).
- **An agent, a plugin, a skill or a job of an overlay is never named or described
  in tracked code, docs or tests.** Say what this repo knows of it: the owner that
  a plugin's settings name.
- **Never run `hermes gateway run` / `restart` in a terminal while the
  LaunchAgent is loaded** — a second gateway process competes for the same
  listeners (Webapp, webhook).
  Restart with `launchd/gateway-launchctl.sh restart` (or `install`, which
  restarts the same way when the plist is unchanged) or `/restart`; stop with
  `stop`, whose hold file keeps the gateway down until `start`. Never restart by
  unloading the job or `launchctl kickstart -k`:
  that SIGTERM reads as an unplanned kill, so interrupted turns are not resumed
  and replies still being sent wait for the next boot. The gateway waits for
  running turns with no cap, so the launcher's wait never falls back to a kill;
  keep it that way. `RESTART_WAIT` only bounds the launcher, and its expiry is
  reported as not a failure (the restart stays pending inside the gateway).
  The staging root has the one other gateway on this Mac: it runs
  from its own home, lock directory and port through its staging script,
  never from a terminal against `~/.hermes`
  ([agents/build.md](agents/build.md)).
- **The Webapp (what Hermes Mobile and a browser sign in to) stays on loopback
  behind Tailscale Serve.** The gateway reads only the root home's `webapp:`
  block; never bind it beyond loopback, route it through the Cloudflare tunnel
  or Funnel, or give a profile a `webapp:` block: a signed-in client acts as
  the owner of every served profile. Keep `catalog` and `project` in every
  profile's `agent.disabled_toolsets` (a Webapp session adds them to the CLI
  list, and `catalog` installs plugins around the pinned installers), and
  `mobile_device` wherever the Hermes Mobile connector is enabled;
  `test_example_configs.py` pins both. Plain `hermes webapp` restarts the
  gateway too: use `--status` or `--build-only`
  ([decision](docs/decisions/mobile-access.md)).
- Changes to code that runs inside the gateway need a gateway restart, every
  plugin included: a plugin's modules load once per process
  ([docs/ops/plugins.md](docs/ops/plugins.md)).

## Skills

- **Upstream skills attach through `skills.external_dirs` only.** Never run
  `hermes skills install` (it copies into the skill root, an unmanaged copy
  beside the links). How: [docs/ops/skills.md "Skills"](docs/ops/skills.md).
- **External skill stores are never copied or symlinked into a profile.** The
  HyperFrames / `media-use` playbooks live in `~/.agents/skills` (owned by
  `hyperframes skills update`; shared with other harnesses), and no agent reads
  them. An installer run drops links
  into the skill roots (`~/.hermes/skills`, `~/.hermes/profiles/*/skills`);
  they sit beside the managed links, outside the repo, and `install.sh` drops
  the dangling ones. **Delete** such links, never repoint them. Inside this
  tree no skill path is a link: a private skill reaches an agent through its
  `external_dirs` or the overlay's own installer
  ([docs/ops/skills.md "Skill placement"](docs/ops/skills.md)). Verify with
  `hermes -p creator skills list` — a bare `hyperframes skills` installs rather
  than reports.
- **`command_allowlist` holds no command.** Allowing `bash -c *` reopens what the
  runtime's guard of the terminal catches; an answer kept there is for a plugin's
  card. Where nobody can answer, a flagged command just fails, so a text that has an
  agent run something there names a script or a program, never an inline interpreter
  ([docs/ops/skills.md "Commands nobody can approve"](docs/ops/skills.md)).
- **Tool handlers take the model's JSON as one positional dict**
  (`handler(args, **kwargs)`); declaring schema fields as parameters registers
  a tool that fails on every call.
- **A new plugin tool installs its progress-line preview** through
  `plugins/_shared/tool_preview.py` right after `register_tool`. Without one,
  Hermes previews the first argument named `query`, `text`, `path` or `name`,
  so a message body, a search or a local path lands in the chat as written.
  A preview shows only schema-declared choices, never free text, and the
  call passes its own `emoji=` (a test refuses one without)
  ([docs/ops/plugins.md](docs/ops/plugins.md) "Progress lines").
- **A plugin's mechanics skill ships inside the plugin, in a directory named
  `skills/`.** `plugins/<group>/<name>/skills/<skill>/SKILL.md` is registered
  by the plugin's `register_skills` from its `SKILLS` table (skill → the actions
  it describes) as `<plugin>:<skill>`; a bare name does not resolve. The plugin is the
  subject, so the skill's name is `<how>` or `<how>-<object>`
  (`stripe-access:manage`, `screen-listen:attend-discord`) and never repeats it;
  `read` is the read-only skill, `manage` the one that writes, and a step with
  a procedure of its own gets its verb (`run-strategy`). It is read-only to
  Hermes (`skill_manage` cannot find it) and the `skill-topology` guard
  protects the path only because a path element is literally `skills` — never
  rename the directory. A profile gets a skill only if its tool can do what the
  skill describes, so a read-only profile never sees write procedures: split a
  skill by capability (`read` / `run-strategy`), never by
  `references/` (a loaded skill's references are readable by anyone who loads
  it). A procedure the model follows through a step (`run-strategy`) is a
  skill of its own, not a `references/` file: after a
  context compaction only a skill name can be reloaded, a reference only
  through its parent's name. `references/` keeps lookup knowledge (a design
  guide, a coordinate table). A registered plugin skill is also listed in the
  profile's available-skills index, so its description is read every turn:
  it says when to use the skill and where it stops, within the budget
  `test_plugin_skills.py` sets; what the skill does is the body's. It
  carries no `metadata.hermes.category` (the
  runtime files every plugin skill under `plugin`). The tool's description still
  names `skill_view(name="<plugin>:<skill>")` where the skill must be read. A
  contract repeats the index nowhere, not even as a list of examples, so a new
  tool needs no new row.
  `test_plugin_skills.py` is the audience table; a new
  skill or a wider audience is added there on purpose.
- **Engine runtime state lives under `HERMES_LOCAL` (`~/.hermes/local/`),
  never beside the source.** Resolve it through that contract alone, and make
  every artifact an engine writes there name other files relative to its own
  directory, so the root can move ([docs/ops/services.md "Runtime
  root"](docs/ops/services.md)). A `parents[N] / "local"`, a path spelled
  under the checkout, or an absolute path written into a marker, catalog or
  manifest silently pins the install to one location.
- **Moving a plugin between groups changes its depth, and the code that counts
  it fails silently.** Engines and tests locate `hermes/` (`agents/`,
  `scripts/`, `engines/`) with `parents[N]`, and tests mock the calls that would
  notice. After a move, re-count every `parents[N]` in the plugin and its tests;
  a plugin linked from an overlay has its link
  (`~/.hermes/plugins/<group>/<name>`) moved there in the same paired change. A
  plugin's private data never sits beside its source: it reads
  `~/.hermes/plugin-data/<plugin>/` . Never nest deeper than `<group>/<name>`:
  Hermes stops reading there. Per-plugin settings under `plugins.entries` are
  keyed `group/name` too (only `plugins.enabled` takes the bare name), so a move
  renames those keys in every profile config; `test_plugin_config_keys.py`
  checks it.
- **`plugins/_shared/` and `plugins/web3/_shared/` are code, not plugins.** Sibling
  plugins load their modules by path (`human_gate.py`, `card.py`; web3's
  `access.py`, reader and signer, with paths that `scripts/web3.sh` names), so
  moving or renaming one breaks them at import, and a `plugin.yaml` there would
  make Hermes load it as a plugin — never add one. `mandate_store.py` is the
  one place mandates are stored and authenticated (the MAC'd files, the head
  that alone decides what is in force, the Keychain key read on every check,
  the day ceiling each store sets, 30 by default); a consumer passes its own `Store` and never writes those
  files itself, and the on-disk format stays as it is, or every mandate in force
  stops verifying; `mandate_ledger.py` is likewise the one place a mandate's
  uses are counted (the `uses.jsonl` rows, their MAC and the fail-closed reads),
  and its format must not change either. web3's evm-access and
  solana-access are thin entry points over `access.py` and share its one
  in-memory record of approval decisions; hyperliquid-access reaches it
  through `hl_access.py`, which must load it under the same module name
  (`hermes_web3_access`), or it gets a second record of its own
  ([docs/web3.md](docs/web3.md)). `unpacked_guard.py` keys on the `.unpacked` folder
  name that the four chat packages give an unpacked archive: should a release rename
  it, the guard stops matching without a failure
  ([docs/access-common.md](docs/access-common.md#chat-files-and-archives)).
- **A card's rule key comes from `plugins/_shared/approval_tier.py`.** An action
  not in its table gets the exact key. To let one answer cover later calls to a
  target, add a `standing` rule there and to the snapshot in
  `scripts/tests/test_approval_tiers.py` on purpose. Never build a broad key by
  hand in a plugin, or bind one to an action with no target: the helper falls
  back to the exact key for any card level the rule does not list, and a
  hand-made key skips that. The level passed in is the card's own, from the one
  function that builds the card's effect, and a write is verified against a
  digest of what the card showed, never against the key, which for a standing
  rule names only the target ([decision](docs/decisions/approval-tiers.md)).

## Creator

One agent, `creator`, makes every picture, film and sound on its contract, with no
skill and no adviser beside it ([decision](docs/decisions/one-creator.md)); what it
lacks goes where [core-agents.md](docs/decisions/core-agents.md) says.

## Media and engines

- **`auxiliary.vision` stays `auto`** — pinning it to a video-capable model
  disables the main model's native image vision; video analysis runs through
  the `video-analyze-mimo` override instead
  ([docs/ops/plugins.md](docs/ops/plugins.md)).
- **Native vision shows the model only the newest 3 tool images per request;**
  older ones read "Image loaded" with nothing visible, and models re-request in
  a loop. The `vision-window` plugin (Creator's) fixes this through
  `transform_tool_result` — do not solve it with a hermes-agent patch
  ([docs/ops/plugins.md "Media stack"](docs/ops/plugins.md)).
- **TTS routes by language through the fallback chain; do not add a router.**
  The explicit character-voice path is the opposite contract: it must never
  read `tts.fallback.chain`, never retry on another engine, and never drop a
  style control silently. Do not weaken the shared TTS text cleaner — the
  character path works around it on purpose. Both contracts:
  [docs/ops/tts-engines.md](docs/ops/tts-engines.md).
- Engine pins stay hash-locked in `engines/`; private voice/lexicon paths go
  through the launchers' `register*` commands, never into tracked files.
- **The local TTS engines hold their model only while it is used, and a cold
  engine must stay usable.** A check that reads "not loaded" as "not ready"
  (a provider's `is_available()`, a launcher's startup wait) keeps the engine
  from ever being asked to load, silently for a pinned voice. Irodori's release
  lives in `engines/irodori-tts/idle_server.py`, which reaches internals of the
  pinned server: after a re-pin, check in the engine log that the model is
  still released (`model released`), or it stays loaded. Never make that
  release call the server's own unload or drop a runtime something still
  references: a cancelled request leaves a worker using it
  ([docs/ops/tts-engines.md](docs/ops/tts-engines.md)).

## Browser and web search

- **Browser:** read [docs/ops/browser.md](docs/ops/browser.md) before touching
  browser config. Invariants: one dedicated Brave profile per consenting Hermes
  profile, never shared (Google rotates session cookies and signs out every
  other holder); never edit the cloned bundle (it breaks the signature and
  cookie decryption); never copy IndexedDB between profiles.
- **Web search:** every web-enabled profile searches through the `cascade`
  backend (`plugins/web/cascade`), whose layer order per profile and the
  floor (SearXNG, then `ddgs`) at its end are pinned by
  `test_web_search_cascade.py`; `web.provider_tier.<vendor>: free` is what
  fixes where the keyless ring walk starts, so a profile's one `free` pin
  names a ring vendor. Never put a keyed vendor in another profile's chain
  (budget isolation), and keep `default` on no backend. Design and how to
  verify: [docs/ops/web-search.md](docs/ops/web-search.md).

## Engineer's shell

Contract: [docs/ops/plugins.md](docs/ops/plugins.md) "Shell of the agent that changes
code"; why: [decision](docs/decisions/engineer-commissions-opencode.md). Keep these (each fails
silently otherwise):

- **The plugin starts git in a copy only inside the sandbox.** A command there can leave a
  hook, a filter or a file monitor in the copy's settings, and git runs it with the
  rights git has. What the plugin does itself it does in the bare repository beside
  it (`gate.py`), which no command can write.
- **What `repository_deliver` refuses stays in the tool.** It is the limit on the turns
  nobody reads: a rule in the contract, a skill or a job's prompt is no limit there.
- **What a program outside goes by in a copy stays closed to every command.** The names
  that the profile and the clone share are in `places.py`, and a spelling the file system
  folds is a way around them (`sandbox_rules.spelled`). A copy's git settings
  say what holds outside; what holds inside alone is in the files they include. A setting
  in the wrong one breaks git in the sandbox, or runs a hook outside it.
- **`ground.py`, `launch.py` and what they load run on the system's Python, without the
  runtime.** A newer Python's feature or an import of the runtime there leaves the chat's
  shell working, and shows only where another program starts a command.
- **`terminal/_shared` is Creator's shell too.** Run the tests of both plugins after a
  change. A folder that commands write in stays under `sandbox_rules.kept`: once a
  command can put a link in its place, the next command's rules open what the link
  leads to.
- **A sandboxed shell's name goes into `plugins/_shared/sandboxed_terminal.py`** with the
  plugin. `guards/skill-topology` and `guards/keystow-interactive` go by it: without the
  name they refuse harmless commands they cannot place, and a shell named there that can
  reach the keychain or a skill is open to both.

## OpenCode integration

Runs of OpenCode make Engineer's changes
([docs/opencode-tools.md](docs/opencode-tools.md); why:
[decision](docs/decisions/engineer-commissions-opencode.md)). Keep these (each fails
silently otherwise):

- **One folder holds Engineer's copies, and five places name it**: `settings.copies` of
  `terminal/repo-shell` (its default), the package's `worktree_root`, the `folders` of
  `opencode/lib/agent-copies` in `opencode/opencode.jsonc`, the link `install.sh` puts
  there, and `git/config`. One that names another leaves runs refused, or git outside
  the sandbox.
- **A kept answer for a run goes in once the gateway has loaded the guard**: Hermes reads
  the list at the next call and a plugin at a restart only.
- **`guards/file-scope`, `guards/cron-manifests`, `guards/kanban-cards` and
  `terminal/repo-shell` read the guard's `wakes.py`.** A change there is theirs too.

- **`session-history/opencode_api.py` reaches OpenCode only through
  `opencode api`** (output to files, minimal environment): a piped reply is cut
  off with exit status zero, `--param` drops query parameters (queries go in the
  path), and a service the command starts keeps its environment for every
  session — never widen `ENV_NAMES` to a secret.

## Candidates and cutover

What the check proves and what it leaves open:
[docs/ops/services.md "Work continuity and candidates"](docs/ops/services.md). Seeing a
candidate run: [agents/build.md "The staging root"](agents/build.md).

- Pair the public and the private half of a change, for going live and for going
  back, and validate the two together.
- Run `scripts/verify-work-continuity.py --runtime <hermes-agent-checkout>
  --private <paired-private-checkout>` before a change that the runtime has to fit
  goes live, and after every upstream update. It installs and restarts nothing.
- A change never rewrites job files, kept answers or approvals. Commits, pushes and
  gateway restarts need explicit approval.

## After `hermes update`

Newer upstream enters as a re-pin, never as `origin/main` merged into `local`
or a patch branched from it: the patches must stay rebasable onto the next pin
alone ([README "Runtime dependency: local patches"](README.md#runtime-dependency-local-patches)).

1. `./scripts/check-local-patches.sh` — every local `fix/*` / `feat/*` branch in
   the hermes-agent checkout must still be merged into `local`, and while a pin
   tracks both case-collision twins the lowercase one must keep `skip-worktree`
   (without it every rebase and merge refuses to start; `git checkout --` only
   flips which twin is dirty). A pin that tracks one twin needs the flag cleared
   instead, or upstream changes to that file stay hidden. A missing patch fails
   silently at runtime, e.g. browser isolation.
2. `./scripts/validate-profile-skills.py --all`; delete any seeded category
   directory under `~/.hermes/skills/` and `~/.hermes/profiles/*/skills/`
   other than the managed links and `learned` (upstream seeds past
   `.no-bundled-skills`; the validator does not look there). A lone seeded
   `DESCRIPTION.md` is harmless and comes back each launch.
3. `scripts/verify-work-continuity.py` (above) and the test suite.
4. Re-check behavior rather than a branch: a browser attach daemon that
   outlived its clone keeps a dead port (unpatched upstream;
   [docs/ops/browser.md](docs/ops/browser.md)), and whether shutdown /
   `/restart` notifications reach secondary profiles.
5. Check whether the runtime added a new way to start a turn (a new delivery
   door, room or worker kind) and teach `human_gate.automatic_turn` to refuse
   it: an unknown door passes as a person's turn, since only the doors it
   names are refused. `plugins/_shared/tests/test_turn_signals.py` (in the
   continuity check) fails when a signal it reads is renamed. Check the turns
   Hermes or an app starts by itself in an agent's own chat as well, and teach
   `guards/opencode-tools-guard/wakes.py` one it does not refuse yet: with an
   answer kept, nothing else stops its OpenCode writes. That guard's
   `tests/test_wakes_runtime.py` (in the continuity check too) fails when a
   turn it has the gateway run is no longer told apart as before, or when the
   runtime looks a kept answer up before a plugin's block; the turns it lists
   as `BUILT`, and a card's runs, it makes itself, so a re-pin can change those
   unseen.

## Maintenance loop

Commands: [README "Commands"](README.md#commands).

- Validator and tests as in the README. The Hermes test interpreter is required
  (PM owns it; there is no venv path) and `--import-mode=importlib` is not
  optional (plugin suites share the `tests/test_plugin.py` basename in
  hyphenated, non-importable dirs). Private overlay tests likewise run with
  `hermes-python --test -m unittest …`. In Engineer's shell the tests marked
  `outside_a_sandbox` are left out: where one covers what you changed, say that it
  has not run.
- A test that scopes the runtime's skill discovery builds its stub with
  `scripts/tests/skill_roots.py`, not a literal tuple: the runtime's skill
  scanner (`skill_search_dirs` / `find_all_skills`) changes its names and return
  shape between runtimes, which breaks every test that hard-codes one; tests
  reach it only through that module. The native file-read modules move the
  same way, so a test that arms the real `read_file` gets them from
  `scripts/tests/runtime_files.py`.
- `../install.sh` after adding files; `hermes update` to update (not
  `setup.sh`); `hermes doctor` for providers and model tiers.
- **`hermes -z` is YOLO.** Started from a terminal it has Hermes approve every
  plugin approval card unasked, as `--yolo` and `approvals.mode: off` do (one a
  Hermes turn starts follows `approvals.single_query_mode`). Use it to check reads. A write is tried
  only in a gateway chat, where a person answers its card. A plugin that
  escalates writes to a card must itself refuse where no person can answer:
  through `plugins/_shared/human_gate.py` (or web3's `_no_human`). A new
  plugin that returns an `approve` directive needs one of these, and builds
  its card with
  `plugins/_shared/card.py`: a card of its own shape reads unlike every other
  one and is cut by the chat rather than fitted
  ([card shape](docs/access-common.md#card-shape)). A third-party plugin
  keeps its own card when that card shows what the call carries and pins it;
  a dotconfig guard then refuses its writes where no person can answer
  (`guards/signal-tools-guard`, `guards/telegram-tools-guard`,
  `guards/discord-tools-guard`, `guards/whatsapp-tools-guard`,
  `guards/github-tools-guard`, `guards/cloudflare-tools-guard`,
  `guards/x-tools-guard`, `guards/google-tools-guard`,
  `guards/substack-tools-guard`, `guards/writing-tools-guard`,
  `guards/desk-tools-guard`, `guards/opencode-tools-guard`;
  decisions: [Signal](docs/decisions/signal-tools-plugin.md),
  [Telegram](docs/decisions/telegram-tools-plugin.md),
  [Discord](docs/decisions/discord-tools-plugin.md),
  [WhatsApp](docs/decisions/whatsapp-tools-plugin.md),
  [GitHub](docs/decisions/github-tools-plugin.md),
  [Cloudflare](docs/decisions/cloudflare-tools-plugin.md),
  [X](docs/decisions/x-tools-plugin.md),
  [Google](docs/decisions/google-tools-plugin.md),
  [Substack](docs/decisions/substack-tools-plugin.md),
  [Writing](docs/decisions/writing-tools-plugin.md),
  [Desk](docs/decisions/desk-tools-plugin.md),
  [OpenCode](docs/decisions/opencode-tools-plugin.md)).
  A write goes without a card in three cases: an answer the person keeps for a
  tool on a target; a branch with its pull request that Engineer sends to the
  person's own repositories, which the tool's own checks and a number a day hold
  (`terminal/repo-shell`); and a write inside a mandate the user approved on a card
  of its own (Hyperliquid orders): it
  runs with no card, so the mandate's own bounds, re-checked and counted at the write,
  are the control — never let anything but such a card widen them
  ([Hyperliquid](docs/decisions/hyperliquid-mandates.md)).
  Of the first case, what a Kanban run may write too, with nobody there, is the table
  in `plugins/_shared/card_saves.py` and the OpenCode runs that
  `guards/opencode-tools-guard` lets a card's run and a scheduled job drive, and
  nothing else: an entry added to the table runs unattended at once where such an
  answer is kept already, so it takes only what makes something new that the person
  goes on with, a private draft or a note in their own tracker
  ([agent team](docs/decisions/agent-team.md)).

## Commits

Conventional Commits with the `(hermes)` scope: `feat(hermes): …`,
`chore(hermes): …`, `docs(hermes): …`, `refactor(hermes): …`.
