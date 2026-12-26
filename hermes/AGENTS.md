# hermes/ — maintainer rules

Rules for whoever edits this subtree: OpenCode, usually started by the person.
The Assistant may drive it here too, but only in a
task worktree (the one `opencode_worktree_enter` makes): opencode-tools refuses
a write run in `~/ghq` (`protected_dirs`), the live checkout
(`~/ghq/github.com/craftsamo/dotconfig`, which `~/.config` links into) included. Hermes reads `~/.hermes/` (real directories holding links into
this repo), never `~/.config`, and never loads this file, `README.md` or `docs/`;
a profile sees only its `config.yaml` (`agent.system_prompt`), `SOUL.md` and
skills.

## Where things live

| Content | Home |
|---|---|
| Maintainer rules: what must not break when editing, with a one-line why | this file |
| Entry point, symlinks, layout, commands | [`README.md`](README.md) |
| Mechanics: install, tracking, skills, plugins, services, engines, browser, web search | [`docs/ops/`](docs/ops/) |
| Behavior contracts: topology, each profile, broker, hands, models and auth | [`docs/`](docs/) — index: [`PROFILES.md`](PROFILES.md) |
| Why a design was fixed | [`docs/decisions/`](docs/decisions/) |
| Knowledge a profile needs while working | that profile's skill `references/` (or `~/Workspaces/AGENTS.md` for rules of the Assistant's working area) |

- **One fact, one place.** Change a contract in its owning doc and point to it
  from elsewhere; do not restate it here. A rule belongs here only if editing
  the repo can silently break it.
- **Current state, not history.** No incident narratives, dated verification
  logs, version labels or patch lists in docs — Git history keeps those. Keep
  the rule and one clause of why, so nobody deletes it later as arbitrary. A
  rationale worth keeping becomes a short file in `docs/decisions/`.
- **Runtime knowledge goes where the runtime reads it.** If a profile must know
  something while working, it goes into that profile's skill or references,
  not into these docs (Hermes will not see it here).

## Repository and install

- **The installed agents come from `agents/`, not `profiles/`**
  ([`installed-tree`](installed-tree) says so). `profiles/` is the setup from
  before the switch, kept only so that a rollback can install it: an edit there
  reaches no running agent and shows no error. Where a rule below names
  `profiles/<p>/`, read `agents/<p>/`. #917 removes the old tree.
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
  Private data —
  reference voices, the Irodori lexicon, manifest paths, Telegram ids, the
  names of the user's businesses, clients, messaging accounts, spreadsheets
  and tabs, and this machine's account layout (which Claude account or
  Console org a label, a lane or a tool is on, its plan size, whose grant a
  key is) — never enters tracked config, docs, tests, examples or commit and
  PR text; it lives in the private overlay (the sibling `private-dotconfig`
  checkout, linked from `~/.hermes` beside this repo's links, never through
  this tree). Use neutral examples (`work`, `personal`,
  `Leads`) and opaque labels. The overlay installs local commit and push hooks that refuse
  known names; a refusal is fixed by rewording, never by `--no-verify`. The
  Assistant pipeline is tracked here too: what it must know about a private
  account, business or person goes on the private technic shelf, and the workflow
  names that technic only.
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
  worth keeping is `profiles/<p>/cron.d/<name>/` (`job.yaml` + `run.sh`),
  which `install.sh` links and `scripts/cron-sync.py` turns into the job;
  never register one with `hermes cron create` or quote that command in a
  script header or README (a test refuses it). A `run.sh` reads its profile
  from `$HERMES_HOME` (the wrapper exports it), never from its own path,
  which is inside the repository. The sync keys on the `managed` marker, a
  field the runtime does not know: the continuity check proves it survives
  `update_job`, so re-check it after a re-pin. See
  [docs/ops/cron.md](docs/ops/cron.md).
- **A tracked inbound webhook is a `webhook.d/<name>/` directory** of its
  profile (`route.yaml` + optional `filter.sh|.py`), the same shape; never a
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
  in `git status`. Ownership by directory type and the `learned/` → `technic/`
  promotion step: [docs/ops/tracking.md "Tracked vs ignored"](docs/ops/tracking.md).
- **The live checkout is not an isolated test bed.** `~/.hermes` links into
  it, so a branch here is live for anything Hermes reads. Test behavior changes
  in a task worktree with its own overlay links and isolated `HOME`; never
  repoint live links, run candidate install scripts against the live
  configuration, or weaken the live symlink/Git ownership checks to make a
  temporary copy pass. The agent team's staging root is the one place a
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
  conversation is given anyway, the agent's kernel included: a rule the kernel
  states in part is completed in the kernel. The overlay's contract is the
  example's, word for word
  ([decision](docs/decisions/contracts-say-once.md)). `test_personas.py` and
  `test_contracts.py` hold every text to it, the overlay's too.
- **Keep `default` neutral** — every `--clone` inherits its `config.yaml`.
  Personas, bots and cron belong in named profiles.
- **`platform_toolsets.<platform>` is the effective tool allowlist.** Keep it
  granular (composite toolsets such as `hermes-cli` / `hermes-telegram` expand
  broadly and strip default-off tools), mirror the role in top-level
  `toolsets`, and list each allowed MCP server explicitly or use `no_mcp`, so
  future servers are not inherited by accident. A platform with no list is not
  closed: it gets the runtime's default, which holds a terminal and a browser.
  So an agent that may run jobs sets `cron` as well, and a tool it must have on
  no way in goes into `agent.disabled_toolsets`, which alone bounds every
  platform and a job's own list. Design:
  [docs/topology.md "Toolsets"](docs/topology.md).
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
  exception is the gateway's allowlisted Cloudflare pairs of
  `hermes/cloudflare-tools/` (next bullet). Each folder is named in its doc;
  the shared rules: [docs/access-common.md](docs/access-common.md) "Secret
  scoping".
- **Cloudflare's tokens are the one access credential in the gateway's process
  env.** cloudflare-tools reads only `os.environ`, so `keystow-env.sh` adds the
  `CLOUDFLARE_API_TOKEN[_<LABEL>]` / `CLOUDFLARE_ACCOUNT_ID[_<LABEL>]` items of
  the folder `hermes/cloudflare-tools/` and takes nothing else from it, and
  leaves the unlabeled pair of the shared folders out; never widen that name
  filter or add another folder beside it,
  since every served profile and its terminal sees the process env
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
  duplicated secret is what quotes and Hyperliquid mandates name. On the
  Assistant the web3 tools' hook blocks terminal
  `security …-generic-password` and the keystow commands that reach a value or
  change an item for the same reason ([docs/web3.md](docs/web3.md)).
- **Rotating an API key needs a gateway restart** — resident sessions keep the
  environment injected at gateway launch.
- **OAuth logins from `default` only** (`hermes model` / `hermes auth add`,
  no `-p`). Running one in a worker writes that profile's `auth.json`, shadows
  the inherited creds, and for Anthropic forks a single-use refresh token so
  one copy dies at the next refresh.
- **The Claude subscription is the provider plugin's `claude` CLI login; the
  `anthropic` provider is the Console key lane only.** Keep the seeded
  `claude_code` row suppressed under `anthropic` in every home, root and each
  profile (`scripts/claude-code-suppression.py`), or the Console lane silently
  spends the subscription. A `claude /login` changes which account the
  subscription tiers bill. Mechanics:
  [docs/models-auth.md "Authentication inheritance"](docs/models-auth.md).
- **Tracked configs say `provider: anthropic`; the real ones pick the lane.**
  `config.example.yaml` must run without the overlay, which has the one
  Anthropic provider (`test_example_configs.py` enforces it, and no duplicate
  tier). In the private `config.yaml` a subscription tier names the plugin's
  provider id and an `anthropic` tier is the Console lane, so the config names
  the lane per tier; a Claude tier on the wrong lane is silent (it bills
  credits, or with no key is skipped). Change a chain in the example and in
  the private config together. The credit keys' env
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

## Gateway and A2A

- **One multiplex gateway process** (LaunchAgent `ai.hermes.multiplex`) serves
  every profile directory under `profiles/` — there is no allowlist. A new bot
  = a `hermes-<name>/` keystow folder holding its own messaging keys, a change
  in `scripts/keystow-env.sh` that lets that profile receive messaging names
  from that folder (today no profile receives any, and no bot key goes into
  `global/`),
  plus its `platforms` / `a2a_agents` / toolset entries — never a second
  gateway process (one bot token = one live connection). Never run
  `hermes -p <role> gateway stop` on a specialist that
  must stay reachable: it parks that profile in the shared gateway. The agent
  team's staging root runs the one other gateway process, and it carries no
  messaging token ([agents/build.md](agents/build.md)).
- **A profile kept in the private overlay is never named in tracked code.** It
  joins `specialist-call`'s roster through the `local_targets.json` the
  overlay links into `~/.hermes/plugin-data/specialist-call/` (read once at
  load, like `TARGETS`, so a running profile cannot widen it), and serves A2A through
  `profile-secrets.sh`'s grant to every profile but the Assistant and the root
  one; adding its name to `TARGETS` or that case publishes it
  ([docs/profiles/specialist-calls.md](docs/profiles/specialist-calls.md)).
- **A2A ports go in `platforms.a2a.extra.port`, never an `A2A_PORT` env var** —
  it is read raw from the shared process env and would collide across
  profiles. Peer `a2a_agents` entries keep `timeout: 310` (the 120 s caller
  default undercuts the 300 s reply window). Design:
  [docs/topology.md](docs/topology.md).
- **Never run `hermes gateway run` / `restart` in a terminal while the
  LaunchAgent is loaded** — a second gateway process competes for the same
  listeners (Webapp, webhook, A2A ports).
  Restart with `launchd/gateway-launchctl.sh restart` (or `install`, which
  restarts the same way when the plist is unchanged) or `/restart`; stop with
  `stop`, whose hold file keeps the gateway down until `start`. Never restart by
  unloading the job or `launchctl kickstart -k`:
  that SIGTERM reads as an unplanned kill, so interrupted turns are not resumed
  and replies still being sent wait for the next boot. The gateway waits for
  running turns with no cap, so the launcher's wait never falls back to a kill;
  keep it that way. `RESTART_WAIT` only bounds the launcher, and its expiry is
  reported as not a failure (the restart stays pending inside the gateway).
  The agent team's staging root is the one other gateway on this Mac: it runs
  from its own home, lock directory and ports through its staging script,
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
- Changes to code that runs inside the gateway need a gateway restart: every
  plugin a resident turn calls, the opencode-tools plugin and its guard and the Assistant-side
  `specialist_call` kind validation included, since resident turns run in the
  gateway and a plugin's modules load once per process. Runner and handoff
  script changes apply on the next resident turn
  ([docs/ops/plugins.md](docs/ops/plugins.md)).

## Skills

- **Upstream skills attach through `skills.external_dirs` only.** Never run
  `hermes skills install` (it copies into the skill root, an unmanaged copy
  beside the links). Wiring pattern and backlog:
  [docs/topology.md "Upstream wiring pattern"](docs/topology.md).
- **External skill stores are never copied or symlinked into a profile.** The
  HyperFrames / `media-use` playbooks live in `~/.agents/skills` (owned by
  `hyperframes skills update`, which a fresh machine needs before creator can
  load them; shared with other harnesses); `video-creator` pins four individual
  technical dirs from it, never the whole store. An installer run drops links
  into the skill roots (`~/.hermes/skills`, `~/.hermes/profiles/*/skills`);
  they sit beside the managed links, outside the repo, and `install.sh` drops
  the dangling ones. **Delete** such links, never repoint them. Inside this
  tree no skill path is a link: the Assistant's private technics are read
  through one `external_dirs` entry
  ([docs/ops/skills.md "Skill placement"](docs/ops/skills.md)). Verify with
  `hermes -p creator skills list` — a bare `hyperframes skills` installs rather
  than reports.
- **Curated skills a profile pins arrive only through `../install.sh`.**
  video-creator pins `media-craft-*` and `motion-vocabulary` from
  `~/.agents/skills`, which holds links into `agents/skills/` that the
  installer creates. After adding or moving a curated skill, run it on the
  merged checkout before the next Hermes session, or the leaves'
  `skill_view(name="motion-vocabulary")` finds nothing at read time.
- **A Writer destination is a top-level entry of its skills root.** Writer's
  workflows sit at `profiles/writer/skills/<destination>/<format>/`, and
  `../install.sh` links each destination into Writer's home. After adding a
  destination, run it on the merged checkout before the next Hermes session,
  or Writer's `skill_view` for that workflow finds nothing at read time. Never
  name a destination after a shelf (`pipeline`, `technic`, `learned`; the
  validator refuses it) or after a skill category Hermes seeds into profile
  homes: its `DESCRIPTION.md` would be written through the link into this tree
  ([docs/profiles/writer.md "Writer workflows"](docs/profiles/writer.md#writer-workflows)).
  Creator's `advise` is such an entry: run `../install.sh` the same way after
  adding it ([docs/profiles/creator.md](docs/profiles/creator.md)).
- **In the old `profiles/` tree, each Marketer workflow has exactly one
  Assistant marketing workflow of the same name** at
  `profiles/assistant/skills/marketing/<verb>/<object>/`; add or
  retire them together (the validator checks the pairs; see
  [docs/profiles/assistant.md "Assistant workflow routing"](docs/profiles/assistant.md#assistant-workflow-routing)).
  The agent team (`agents/`) has no such mirrors.
- **Writing worker playbooks:** worker terminal approvals cannot prompt, so a
  flagged command just fails. Build playbooks on scripts and wrapper CLIs,
  never inline interpreters or one-liners, and keep `command_allowlist` free of
  commands (allowing `bash -c *` reopens what the guard catches; the answers
  Engineer's private config keeps there are for plugin cards). What trips the
  guard:
  [docs/ops/skills.md "Worker terminal approvals"](docs/ops/skills.md).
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
  by the plugin's `register_skills` from its `SKILLS` table (skill → profiles)
  as `<plugin>:<skill>`; a bare name does not resolve. The plugin is the
  subject, so the skill's name is `<how>` or `<how>-<object>`
  (`stripe-access:manage`, `youtube-access:configure-studio`) and never repeats it;
  `read` is the read-only skill, `manage` the one that writes, and a step with
  a procedure of its own gets its verb (`collect-history`). It is read-only to
  Hermes (`skill_manage` cannot find it) and the `skill-topology` guard
  protects the path only because a path element is literally `skills` — never
  rename the directory. A profile gets a skill only if its tool can do what the
  skill describes, so a read-only profile never sees write procedures: split a
  skill by capability (`read` / `configure-studio`), never by
  `references/` (a loaded skill's references are readable by anyone who loads
  it). A procedure the model follows through a step (`collect-history`,
  `configure-studio`) is a skill of its own, not a `references/` file: after a
  context compaction only a skill name can be reloaded, a reference only
  through its parent's name. `references/` keeps lookup knowledge (a design
  guide, a coordinate table). A registered plugin skill is also listed in the
  profile's available-skills index, so its description is read every turn:
  it says when to use the skill and where it stops, within the budget
  `test_plugin_skills.py` sets; what the skill does is the body's. It
  carries no `metadata.hermes.category` (the
  runtime files every plugin skill under `plugin`). The tool description or
  the pipeline still names `skill_view(name="<plugin>:<skill>")` where the
  skill must be read. For the Assistant's account services the kernel does
  not repeat the index, not even as a list of examples: `account-operations`
  says to load the skill the index lists (`<plugin>:<skill>`), so a new tool
  needs no new row.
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
  it fails silently.** Engines and tests locate `hermes/` (`profiles/`,
  `scripts/`, `engines/`) with `parents[N]`, and tests mock the calls that would
  notice. After a move, re-count every `parents[N]` in the plugin and its tests;
  for a private plugin, also move its link in the overlay's `install.sh`
  (`~/.hermes/plugins/<group>/<name>`) in the same paired change. A plugin's
  private data never sits beside its source: it reads
  `~/.hermes/plugin-data/<plugin>/` (specialist-call's roster additions, the
  workspace registry's local integration). Never
  nest deeper than `<group>/<name>`: Hermes stops reading there. Per-plugin
  settings under `plugins.entries` are keyed `group/name` too (only
  `plugins.enabled` takes the bare name), so a move renames those keys in every
  profile config; `test_plugin_config_keys.py` checks it. A move also changes
  the absolute script path embedded in the installed plists of the `messaging/`
  sync agents: run the launcher's `install` (or `restart`) again, or launchd
  keeps restarting a file that is gone.
- **`plugins/_shared/`, `plugins/messaging/_shared/` and
  `plugins/web3/_shared/` are code, not plugins.** Sibling plugins load their
  modules by path (`human_gate.py`, `card.py`; `archive_check.py`; web3's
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
  (`hermes_web3_access`), or it gets a second record of its own. Messaging's `unpacked_guard` keys on
  the `.unpacked` folder name that `extract` gives an unpacked archive, and the
  skills the messaging plugins ship name it too: rename it everywhere or the
  guard stops matching without a failure. Keep each sender's own file rules
  passed in rather than copied there ([docs/access-common.md](docs/access-common.md#chat-files-and-archives),
  [docs/web3.md](docs/web3.md)).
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

## Hands, commissioning and Creator

Contract: [docs/hands/overview.md](docs/hands/overview.md),
[docs/broker.md](docs/broker.md) and
[docs/profiles/creator.md](docs/profiles/creator.md). When editing:

- A hands skill is a `pipeline/<subject>/<verb>/SKILL.md` leaf with one
  form — never a technic, a generated index, `menu.yaml`, a preset layer or
  cross-media Styles (those earlier shapes decided nothing or governed
  everything). A subject must be unique across all hands, because the Assistant
  and Creator read them through one `external_dirs` list; the validator enforces
  the shape. "Never a technic" is about the pipeline leaves: in the agent team
  Video Creator's inspection is a technic of its own (`video-inspection`),
  because it runs several agents' checks, not one form.
- In the old `profiles/` tree, each served subject has one Assistant
  commissioning workflow (`commission-<subject>`) and one Creator workflow
  (`advise-<subject>`); both mirror subjects, not forms, and land with their
  hands family, never as placeholder stubs. In the agent team (`agents/`) each
  media agent takes its own commissions, and Creator keeps `advise-<subject>`.
- Creator stays an advisor: never give it a generation toolset, a hands target,
  or a bot. New creative capability is a hands leaf, never a Creator technic.
- An execution-environment trap goes into the Procedure of the leaf that hits
  it, not into a shared rule.
- Tests that read the design text: `test_ad_routing.py` and
  `test_audio_creator_routing.py` read `docs/`; after media-craft changes also
  run `test_media_craft_routing.py` with the hands/workflow tests.

## Media and engines

- **`auxiliary.vision` stays `auto`** — pinning it to a video-capable model
  disables the main model's native image vision; video analysis runs through
  the `video-analyze-mimo` override instead
  ([docs/ops/plugins.md](docs/ops/plugins.md)).
- **Native vision shows the model only the newest 3 tool images per request;**
  older ones read "Image loaded" with nothing visible, and models re-request in
  a loop. The `vision-window` plugin (Creator family) fixes this through
  `transform_tool_result` — do not solve it with a hermes-agent patch
  ([docs/hands/overview.md "Vision window"](docs/hands/overview.md)).
- **TTS routes by language through the fallback chain; do not add a router.**
  The explicit character-voice path is the opposite contract: it must never
  read `tts.fallback.chain`, never retry on another engine, and never drop a
  style control silently. Do not weaken the shared TTS text cleaner — the
  character path works around it on purpose. Contract:
  [docs/hands/audio.md "Speech family"](docs/hands/audio.md); plumbing:
  [docs/ops/tts-engines.md "Local TTS engines"](docs/ops/tts-engines.md).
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
- **`prosody-ja.py` keeps its inline dependencies pinned with `==`.** It is
  the one leaf runtime outside `hermes-python` and `engines/` (`uv run
  --script`, torch and pyopenjtalk cannot enter the Hermes interpreter); a
  range would let a job resolve a different torch, and its alignment model is
  fetched only by `prosody-ja.py prepare`, never inside a job
  ([docs/hands/audio.md](docs/hands/audio.md)).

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

## OpenCode integration

Contract: [docs/opencode-tools.md](docs/opencode-tools.md). Engineer drives
OpenCode through the third-party `opencode-tools` plugin; this repo holds its
settings, `guards/opencode-tools-guard` and Engineer's skills. Keep these
(each fails silently otherwise):

- **The run's constraints are `plugins.entries.opencode-tools.settings`.**
  `rules` come after the agent's own and reach every subagent, last match
  wins: add denies, and after a deny of the whole action reopen only named
  reads and the writes a run publishes by itself (below). An `allow` or `ask`
  that overlaps a person's own deny turns it into something Engineer can
  approve, or a run can do unasked. Anything Engineer must never approve is a
  deny or a `never_approve` pattern, never an ask. Each policy
  holds at most 100 rules (the package refuses more, and no tool registers);
  `test_opencode_tools_settings.py` pins the decisions that matter
  ([decision](docs/decisions/opencode-tools-plugin.md)).
- **A write run never starts in a source checkout.** `protected_dirs` holds
  `~/ghq`, the live dotconfig checkout included, where every change is live
  at once; a build runs in the worktree `opencode_worktree_enter` makes under
  `worktree_root`. A read root never holds the home directory, where
  credentials live. No rule allows a directory outside the worktree
  (`external_directory`): the package checks a shell command's directory
  under that action too, so the run would work in that checkout, the
  runtime's included. A write run reads such source from a copy in its
  temporary directory, as its note says
  ([docs/opencode-tools.md](docs/opencode-tools.md) "Reads outside the
  worktree").
- **A push leaves the machine only through `git_push_send`**: the `write`
  rules deny it and ask for it in a working tree whose path holds
  `/Worktrees/`, the worktree root's name; keep the deny before the ask, or
  a push elsewhere falls back to an ask Engineer can approve, and never put
  the tool into `never_approve`, or no run can publish. The package
  denies every shell push, and `rules` deny `gh stack push|submit|sync`. A
  push names only its worktree, so no rule tells one owner's repository, one
  branch or remote, or a forced push from another: the build role's note is
  what overrides the package's own "do not push" and what holds those back.
  Keep the note and the rule together. Engineer answers each push on what its
  request shows, compared with what the note has the run say first: after a
  new pin of git-tools or opencode-tools, check that a push's request still
  shows its arguments, or Engineer can only reject it
  ([docs/opencode-tools.md](docs/opencode-tools.md) "Publication"). The note
  also holds every push and pull request back until Engineer says it accepted
  the work, and no rule sees an acceptance: drop that sentence and a run opens
  pull requests before anyone has read them, with every test of the rules
  still passing
  ([decision](docs/decisions/checks-are-not-approvals.md)). It keeps the run
  on its session's branch too: the package refuses to continue a session
  that ended a turn on another branch, so a run that checked out a new stack
  layer could take neither Engineer's word to publish nor a correction.
- **A run writes GitHub for one owner only.** `rules` deny the whole
  `github_*` action, reopen the named reads, and allow seven tools for the
  owner they name (a pull request's creation, edit and ready, a stack's link,
  an issue's edit and comment, a board item's edit); the example names a
  placeholder owner and the overlay's configuration the person's login, in
  lowercase, as the tools write a target. The shell forms of those writes
  stay denied (`gh pr`, `gh issue`, `gh release`, `gh workflow run`, a `gh`
  call with a flag before its group), or a run goes around the owner check.
  `never_approve` keeps `github_*`, so whatever the rules do not allow can
  only be rejected. Never widen the allows to a second owner, a merge, a
  release or an issue's creation
  ([decision](docs/decisions/approvals-by-reversibility.md)). An allow covers
  everything its tool can carry (a file, a board, a new label, an assignee),
  and subagents take the rules without the note: before allowing a tool, read
  what else a call of it can do, and name in the note what it must not.
- **`session-history/opencode_api.py` reaches OpenCode only through
  `opencode api`** (output to files, minimal environment): a piped reply is cut
  off with exit status zero, `--param` drops query parameters (queries go in the
  path), and a service the command starts keeps its environment for every
  session — never widen `ENV_NAMES` to a secret.
- **Grants stay off and `unattended` unset**, and the plugin is enabled only
  with its guard: the guard is what refuses a write where no person can answer
  a card.
- **The answers for a job's worktree are kept, and the guard alone keeps them
  the person's.** `target_worktree_root: true` (a boolean; with a value that
  is not one no tool registers) gives every job's worktree one target, and the
  overlay's `command_allowlist` holds the answers for it, so those writes
  raise no card in any turn the guard lets through. `wakes.py` lets through
  the person's typed input and the package's own notice: never add another
  producer, a hidden prompt or a spoken request to it, take the check out as a
  duplicate of `human_gate`, or land an entry before the gateway runs the
  guard that refuses the rest. Before Engineer gets a messaging connector, go
  through the guard's accepted limits again. The example's list stays empty,
  since an entry names this machine's paths
  ([docs/opencode-tools.md](docs/opencode-tools.md) "Cards", "Guard").
- **Deadlines nest; keep them ordered.** `TURN_TIMEOUT` is identical in
  `profiles/assistant/scripts/resident-session.sh` and
  `plugins/orchestration/specialist-call`; every caller's tool deadline stays
  above it plus cleanup (or, for the Assistant, above `specialist_call.wait_timeout`
  plus 30 s) — otherwise a blocking `specialist_call` silently degrades to
  polling — and plugin send deadlines stay under the Assistant's, or the generic
  deadline cuts them off before their own error. Values and why:
  [docs/profiles/specialist-calls.md "Completion and deadlines"](docs/profiles/specialist-calls.md).
- **`cancelled` is the only early stop a specialist conversation resumes
  from**, and only because the owning runner saw its turn client exit 143 — the
  gateway's receipt confirmed the stop — and its group gone; never make
  `unknown`/`interrupted` resumable, let anything but that runner signal the
  group, or treat a dead group alone as a stopped turn (the turn runs inside the
  gateway, the group is only its client)
  ([docs/profiles/specialist-calls.md](docs/profiles/specialist-calls.md)).
  `resident-turn.py` is that client: it runs on `hermes-python` and speaks the
  gateway's wire contract, which an upstream re-pin can change — the
  continuity check runs its test and the runtime's gateway-client tests.
- **Per-turn resident values come from `plugins/_shared/turn_env.py` only.** It
  answers from the process environment only where the turn runs in the CLI
  process; reading `RESIDENT_*` from `os.environ` directly inside a gateway reads
  the gateway's own, possibly stale, values. `opencode-tools-guard` reads
  `RESIDENT_TURN_KIND` through it to keep a reconcile-only turn to reads and
  interrupts.

## Candidates and cutover

Rollout contract: [docs/topology.md "Candidate rollout and cutover"](docs/topology.md).

- Pair public and private changes for rollout and rollback; validate the
  paired candidate structurally, then check real Git ownership and
  fresh-session discovery before an approved cutover.
- Run `scripts/verify-work-continuity.py --runtime <hermes-agent-checkout>
  --private <paired-private-checkout>` before a cutover and after every
  upstream update. It installs, restarts and migrates nothing.
- Task artifacts, grants and approvals are never migrated or rewritten on
  rollout. Commits, pushes and gateway restarts need explicit approval.

## After `hermes update`

Newer upstream enters as a re-pin, never as `origin/main` merged into `local`
or a patch branched from it: the patches must stay rebasable onto the next pin
alone ([README "Runtime dependency: local patches"](README.md#runtime-dependency-local-patches)).

1. `./scripts/check-local-patches.sh` — every local `fix/*` branch in the
   hermes-agent checkout must still be merged into `local`, and while a pin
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
   as `BUILT` it makes itself, so a re-pin can change those unseen.

## Maintenance loop

Commands: [README "Commands"](README.md#commands).

- Validator and tests as in the README. The Hermes test interpreter is required
  (PM owns it; there is no venv path) and `--import-mode=importlib` is not
  optional (plugin suites share the `tests/test_plugin.py` basename in
  hyphenated, non-importable dirs). Private overlay tests likewise run with
  `hermes-python --test -m unittest …`.
- A test that scopes the runtime's skill discovery builds its stub with
  `scripts/tests/skill_roots.py`, not a literal tuple: the runtime's skill
  scanner (`skill_search_dirs` / `find_all_skills`) changes its names and return
  shape between runtimes, which breaks every test that hard-codes one; tests
  reach it only through that module. The native file-read modules move the
  same way, so a test that arms the real `read_file` gets them from
  `scripts/tests/runtime_files.py`.
- `../install.sh` after adding files; `hermes update` to update (not
  `setup.sh`); `hermes doctor` for providers and model tiers.
- **`hermes -z` is YOLO.** It sets `HERMES_YOLO_MODE=1` before the agent
  runs, so Hermes approves every plugin approval card unasked; `--yolo` and
  `approvals.mode: off` do the same. Use it to check reads. A write is tried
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
  `guards/github-tools-guard`, `guards/git-tools-guard`,
  `guards/cloudflare-tools-guard`, `guards/x-tools-guard`,
  `guards/google-tools-guard`, `guards/substack-tools-guard`,
  `guards/writing-tools-guard`,
  `guards/opencode-tools-guard`;
  decisions: [Signal](docs/decisions/signal-tools-plugin.md),
  [Telegram](docs/decisions/telegram-tools-plugin.md),
  [Discord](docs/decisions/discord-tools-plugin.md),
  [WhatsApp](docs/decisions/whatsapp-tools-plugin.md),
  [GitHub](docs/decisions/github-tools-plugin.md),
  [Git](docs/decisions/git-tools-plugin.md),
  [Cloudflare](docs/decisions/cloudflare-tools-plugin.md),
  [X](docs/decisions/x-tools-plugin.md),
  [Google](docs/decisions/google-tools-plugin.md),
  [Substack](docs/decisions/substack-tools-plugin.md),
  [Writing](docs/decisions/writing-tools-plugin.md),
  [OpenCode](docs/decisions/opencode-tools-plugin.md)).
  A write goes without a card in two cases: an answer the person keeps for a
  tool on a target (Engineer's OpenCode tools, whose guard then holds who may
  use it), and a write inside a mandate the user approved on a card of its own
  (Hyperliquid orders): it
  runs with no card, so the mandate's own bounds, re-checked and counted at the write,
  are the control — never let anything but such a card widen them
  ([Hyperliquid](docs/decisions/hyperliquid-mandates.md)).

## Commits

Conventional Commits with the `(hermes)` scope: `feat(hermes): …`,
`chore(hermes): …`, `docs(hermes): …`, `refactor(hermes): …`.
