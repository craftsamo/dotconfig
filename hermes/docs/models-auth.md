# Models, authentication and secrets

Model fallback chains, authentication inheritance and secrets layering. Read it before changing a profile's model chain, a credential or a secret layer. Part of the Hermes design docs — index: [`PROFILES.md`](../PROFILES.md).

## Models and fallback chains

Each profile carries its own `model:` (tier 1) plus a `fallback_providers:`
list (tiers 2+); the actual chains live in `profiles/*/config.example.yaml`, the
private real `profiles/*/config.yaml` and the root `config.yaml`, this section keeps only the rules behind them.
`fallback_providers` is **per-turn**: it triggers on errors (429 / 5xx / 401 /
404 / malformed) and the primary is restored on the next turn. A tier may reuse
the same provider with a different model; only an identical provider+model pair
is skipped.

Models are chosen per role by the capability the role needs, not by the
strongest model; the budget is each subscription's usage allowance, not
dollars. **Hermes chat and auxiliary models run on Claude first**, on the
Hermes Claude account; `searcher` is the exception and leads on Grok (the
xAI subscription, "xAI" below). The ChatGPT subscription belongs to OpenCode,
and Hermes touches it for image generation and, on every profile, as a
last-resort chat tier ahead of the OpenRouter tail (see "Codex" below).

- **Opus 5.5 leads the judgment profiles** (`default`, `assistant`, `marketer`,
  `video-creator`), **Fable 5.2 leads `creator`, `researcher` and `writer`**,
  and **Sonnet 5.5 leads** `image-creator` and `audio-creator`. An Opus-led
  chain takes **Fable 5.2 as T2** (`default` is the exception, below), never
  another Opus: every Opus model draws on the same Opus weekly sub-cap, so an
  Opus T2 fails exactly when that cap is why T1 failed, while Fable draws on
  its own 50%-of-week ceiling. A Fable-led chain takes Opus 5.5 as T2 for the
  same reason (`writer` is the exception, below). (An Opus on the Console API
  lane is a different account, with no shared sub-cap: see "Console credit
  lanes".) **Sonnet 5.5 is the last Claude tier** of an Opus- or Fable-led
  chain: Anthropic meters Opus separately from "all other models", so Sonnet
  stays alive when the Opus cap is the reason T1 failed. A Sonnet-led chain
  takes Opus 5.5 as T2, then Fable 5.2 where it has one. **`writer` takes
  Sonnet 5.5 as T2 after its Fable T1, then Opus 5.5**: its T2 is the Console
  lane's Sonnet on the private configs ("Console credit lanes"), a different
  account from Fable's, so it covers a spent Fable ceiling and a spent
  subscription alike, and Opus stays as the subscription's last Claude
  tier. `researcher` and
  `writer` share Fable's ceiling with `creator` and the Opus-led chains' T2,
  and researcher's search round trips read a lot: a busy Creator week can
  spend it for all of them ([decision](./decisions/researcher-fable-assistant-astra.md)).
  **`assistant` carries GPT-6 Astra between Fable and Sonnet** (same
  decision): the one tier of the chain that spends the ChatGPT allowance
  before the Claude tiers are exhausted. The profile configs own the exact
  chains.
- **`default` stays off Fable deliberately** — every `--clone` inherits its
  chain, and a neutral starting point should not lead with the model that has
  the tightest sub-cap.
- **The Creator family splits by hand.** `video-creator` leads on Opus 5.5
  and `creator` on Fable 5.2; `image-creator` and `audio-creator` lead on Sonnet 5.5, which
  matches Opus on image and audio leaves at about 0.6x the tokens but is clearly
  behind on authored video (rule and reason:
  [decision](./decisions/creator-family-model-split.md)). All four keep
  `openrouter` / `minimax/minimax-m3` as the tail, so a hand still inherits
  `creator`'s vision fallback for eyeballing generated assets. A video job makes
  hundreds of `vision_analyze` calls, so concurrent Opus video jobs hit a 429
  concurrency limit, not the usage cap. A silent drop to the Sonnet or minimax
  tier degrades Creator and video output: watch the Opus sub-cap.
- **Searcher leads on grok-4.7** (`xai-oauth`), then GPT-6.1 Sol, then
  Sonnet 5.5, then the OpenRouter tail. Retrieval is the one chat workload
  that fits the xAI weekly pool (`x_search` runs on the same login), and a
  Grok lead keeps searcher off both the Claude weekly pool and the ChatGPT
  allowance until Grok fails. Its window is pinned to Grok's
  (`model.context_length: 500000`, `compression.threshold: 0.5`) so
  compression starts at 250k; `codex_gpt55_autoraise: false` stays for the
  Sol tier, whose autoraise would pin the trigger to 85 % of its window.
- **Every named profile carries `xai-oauth` / grok-4.7 after its last Claude
  tier and ahead of GPT-6.1 Sol**, so a spent Claude pool spends the xAI
  subscription before the ChatGPT one. `default` stays off it (neutral chain,
  below).
- The coding model inside OpenCode is a separate layer: its roles use OpenCode's
  own per-agent defaults (Claude Code's login through OpenCode's Claude Agent
  provider, the login Hermes' subscription tiers use, so both draw on its
  pool), optionally overridden by `model`
  on a role in
  `plugins.entries.opencode-tools.settings.roles`; see
  [`opencode-tools.md`](./opencode-tools.md) "Settings". A GPT-family
  alternate draws on the ChatGPT allowance below.

The tracked examples name only `provider: anthropic` so they run without the
private overlay. In the private configs, every subscription tier names the
provider plugin's id and the `anthropic` tiers on assistant, marketer and
writer are the Console lane ("Console credit lanes").

A `fallback_providers` entry carries no per-entry `reasoning_effort` or
`api_mode`: on each fallback activation Hermes re-resolves both from provider /
base URL / model. **There is no per-tier effort knob** —
`agent.reasoning_overrides` is a _session_ concept (driven by `/model`), not a
config key, so a profile's single `agent.reasoning_effort` applies to every tier
in its chain.

Provider facts:

- **Anthropic native** — the subscription is the provider plugin's `claude`
  CLI login, shared by every profile (see "Authentication inheritance").
  **Fable is written straight into
  `config.yaml`**: the `hermes model` picker's curated Anthropic list lags a
  new Fable release.
- **Codex** — **images, plus one last-resort chat tier**: GPT-6.1 Sol sits ahead
  of the OpenRouter tail on every profile (`default` included), so a spent
  Claude weekly pool degrades to a capable model instead of a cheap one. The
  ChatGPT subscription is sized for OpenCode (the lead of its `reviewer`,
  `reviewer-deep`, `debugger`, `explore-high` and `explore-medium`, a
  backup step behind Claude for each of its other
  specialist subagents except the two searchers, plus the
  `alternate` of the Assistant's OpenCode roles;
  [`opencode/README.md`](../../opencode/README.md) "Model fallback for
  agents") and shares one Plus allowance
  with Hermes. The tier only runs once the Claude and Grok tiers above it have failed, but a
  `video-creator` job reads tens of millions of tokens, so a long spell on it
  drains the allowance: re-size OpenCode's usage before adding the tier to an
  aux task. `assistant` is the exception with GPT-6 Astra ahead of Sonnet
  (above). Searcher's aux tasks stay `auto`, so they run on its lead, grok-4.7.
  GPT-6.1 Sol and Astra reject `reasoning.effort` `none` / `minimal`, so keep
  `reasoning_effort` at `low` or above. On the Codex route Astra's window is
  272k (the runtime's `-900k` opt-in is a picker alias, not a chain tier):
  the profile's `compression.threshold` applies to that window once the chain
  is on it, and a turn whose context already exceeds it fails over to the
  next tier like any rejected request. The Codex OAuth login in `default`
  stays on purpose: the `image-fallback` chains still try `openai-codex`.
- **xAI** — `xai-oauth` is the flat-rate **xAI subscription** (the Grok side
  of The X Subscription), not the metered `XAI_API_KEY` API. Chat, `x_search`,
  Grok Imagine image and video all draw on its one weekly pool, which also
  feeds Grok on X, the Grok apps and Cursor; the plan's tier sets the pool
  size. The pool is what the Grok tiers and the xai-first image chain are for:
  it refreshes weekly and does not roll over. TTS and STT are the exception:
  xAI bills `/v1/tts` and `/v1/stt` to the API, so the runtime prefers
  `XAI_API_KEY` there and the OAuth path can answer 403. grok-4.7 is not on
  Hermes' reasoning-capable allowlist (`model_metadata.py`), so Hermes drops
  `reasoning_effort` for it on purpose: xAI answers an unsupported
  `reasoningEffort` with 400.

  **A lapsed xAI OAuth hides `x_search`** and drops searcher to its Sol tier.
  The credential gate removes `x_search` from
  the schema, which `hermes doctor` misleadingly reports as
  `x_search (missing XAI_API_KEY)`. Re-authenticate with `hermes model` from
  the **default** profile — never with `-p`, which would write the worker's own
  `auth.json` and shadow the inherited credential.

- **Auxiliary models are pinned, not `auto`.** `auto` resolves to the profile's
  own main provider _and main model_ (`agent/auxiliary_client.py`), which would
  run compression, titles and triage on the most expensive model. Every task
  except `vision` and `web_extract` is pinned to a cheap Claude sibling with a
  `fallback_chain` to the OpenRouter text-only tail (searcher stays `auto`);
  below that sit the configured chain and a last-resort hop to the main model,
  so a pinned aux model is never a single point of failure. **`vision`
  deliberately stays `auto`** — pinning it disables the main model's native
  image vision (see [`ops/plugins.md`](ops/plugins.md)). **`background_review`**
  is pinned to Sonnet on `assistant`: on `auto` it replays the whole
  conversation on Opus every few turns. Auxiliary usage is read from
  `session_model_usage` in each profile's `state.db` (`task <> ''`), not from
  `sessions`.
- **OpenRouter tails split vision vs text-only.** Profiles whose fallback turns
  may need to SEE something keep a vision-capable tail (`xiaomi/mimo-v2.5`;
  Creator's hands `minimax/minimax-m3`; video analysis stays decoupled via the
  `video-analyze-mimo` plugin, [`ops/plugins.md`](ops/plugins.md)); text-only
  work (`writer`) rides the cheaper `deepseek/deepseek-v4-flash`.
- **Copilot is in no chain** — catalog drift 404s a tier silently.
  `GITHUB_TOKEN` stays in the `hermes/` folder for the Skills Hub; it is not a
  model-provider credential.

### Fable and the Claude weekly pool

These facts govern the paired Claude tiers:

1. **Fable is not a separate quota tank.** It is capped at **≤50% of the weekly
   pool**, drawn from the _same_ pool as Opus, and burns it faster. A Fable ⇄
   Opus step only rescues the case where one model's sub-cap is exhausted while
   the overall weekly has room; if the shared weekly or the 5-hour session limit
   tripped, both are dead and the chain continues to Sonnet 5.5 and then the
   OpenRouter tail. **That is why the second Claude model sits at T2**: the
   sub-cap case is the _long_ failure (until the week rolls over) and in exactly
   that case the other Claude model is still alive. The same login backs
   every profile, so a busy Creator week can drain an account for all of them.
2. **A family plan-window 429 benches a model, an account-wide window benches
   the login.** A 429 for one family's plan window (Opus's weekly cap, say)
   becomes a cooldown on that model only, so the login's other models stay
   available and the T2 step works; a local runtime patch makes this apply to
   the subscription provider plugin too. An account-wide window (the shared
   weekly or the 5-hour session limit) benches the login: the subscription is
   one login, so the walk skips every later tier on that provider
   (`_candidate_pool_exhausted`) and degrades to the next provider until the
   window runs out. Extra usage is turned off at the account, so a spent plan
   window never bills overage. The first 429 is retried once after its
   Retry-After (capped at 600 s) before that, so a turn can stall up to ten
   minutes. A model cooldown lasts until the reset time the 429 carried,
   uncapped, which can be days ahead even when the account recovers sooner;
   nothing probes it early. `hermes auth reset <subscription provider id>`
   clears it on disk, but a running gateway honours a reset only for entries
   whose status is exhausted or dead, so one still `ok` keeps its model
   cooldown in every cached session until
   `launchd/gateway-launchctl.sh restart`.
3. **A cap that carries no reset is retried every hour.** The "included Fable
   usage for this week" message carries no reset, so a fixed 1-hour cooldown
   applies while the agent-level fallback cooldown is only 60 s: once such a
   weekly cap is hit, that costs **one wasted request per turn until the week
   rolls over**.
   Low-turn profiles absorb that. The **assistant** is the latency-sensitive
   front door: when its T1's weekly cap is reached, switch the topic with
   **`/model <model> --provider <provider> --session`**; that manual escape is
   what makes a capped Claude T1 acceptable there. **The switch sticks.** It
   is stored as the route's `model_override` (root `state.db`,
   `gateway_routing`), outranks `config.yaml` on every later turn and across
   gateway restarts, and becomes the session's primary, so fallback restores
   to it, never to T1. Undo it the same way, naming the profile's T1
   (`/model claude-opus-5-5 --provider <subscription provider id> --session`), or start
   the topic over with `/new`. The override pins the provider id too, so one
   that names `anthropic` bills the Console lane. Clearing every route's
   override at once needs the gateway stopped (`uninstall`, edit, `install`):
   a running gateway keeps its routes in memory and can write them back.
4. **Adaptive thinking, not manual budgets.** Modern Claude gets
   `thinking: {type: adaptive}` + `output_config: {effort: …}`; the legacy
   `budget_tokens` table does not apply. Prefer `high` over `xhigh` for long
   structured output, or Hermes can burn the whole output budget on reasoning;
   if that warning appears, drop to `medium` or raise `max_tokens`.
5. **A new Claude model is checked before it is adopted.** Models differ in
   which request shapes they refuse (thinking cannot be disabled, forced
   `tool_choice` is rejected), and a chain tier that fails on every request
   is skipped silently. On the Console lane Hermes builds the request, from
   the model-id lists in the runtime's `agent/anthropic_adapter.py`
   (mandatory thinking, thinking off between tools; an unknown id gets the
   defaults); on the subscription lane the `claude` CLI builds it, so an older
   CLI refuses a model it does not know yet (`claude update`). Read the
   release's breaking changes against both, and try the model on both lanes,
   before it enters a chain.

### Console credit lanes

The `anthropic` provider is the Console API-key lane only; the Claude
subscription runs through the provider plugin ("Authentication inheritance"),
so the two bill different accounts and never each other (a Console key is
`sk-ant-api…`, `sk-ant-usr…`, `sk-ant-svc…` or `sk-ant-admin…`). Max plans grant monthly API
credits, one Console org per plan, spent before any purchased balance and lost
at the end of the billing cycle; Claude Code and extra usage cannot spend them,
only an API key can. OpenCode spends the same credits
([`opencode/README.md`](../../opencode/README.md) "Console credit lanes").
Which org each lane key belongs to, and which plan each org carries, is this
machine's account layout and lives in the private overlay, not here.

- **Tier.** assistant carries `anthropic` / Opus 5.5 right after T1, then the
  rest of its chain; a credit Opus draws on no subscription sub-cap, which is
  why it may sit ahead of Fable. **marketer leads on the lane** (Opus 5.5) and
  falls back to the subscription's Opus; **writer carries the lane's Sonnet 5.5**
  right after its Fable T1, then the subscription's Sonnet and Opus: credits
  expire, and a balance needs a steady consumer to be spent by its renewal,
  which two low-turn profiles supply. assistant stays
  subscription-first: its volume would empty a lane in days and a lane 429
  would slow the front door. Creator's family stays off the lane: one video job
  would empty it. While the subscription's reset is ahead, turns stay on the
  lane: that drains the credits by design.
- **Rate limits** are per Console org, shared with OpenCode's parallel
  specialists; a higher tier is a request in the Console.
- **Several orgs, one tier.** The `anthropic` credential pool holds the keys as
  env-sourced entries (`source: env:<VAR>`, no secret on disk, re-hydrated on
  every load; there is no CLI for one, the row is written into the root
  `auth.json`): `ANTHROPIC_CREDIT_TEAM_ACCOUNT_KEY` (priority 0), then
  `ANTHROPIC_CREDIT_MAIN_ACCOUNT_KEY` (1). The names are opaque labels. A key
  whose grant expires on someone else's schedule goes first, so it is spent
  while it lasts. OpenCode walks the lanes in the same order.
- **Failure.** An empty balance is a plain 400 ("credit balance is too low")
  that the classifier treats as billing, so the turn moves on at once: a billing
  400 benches that key for an hour and rotates to the next pool entry, a 429 is
  retried once and then rotates, a 401 rotates, and with every key spent the
  turn moves to the next fallback entry. Benches are saved to disk, and while
  more than ten minutes of one remain the walk skips the lane without a request.
  In the last ten minutes of a bench the lane counts as unconfigured and is
  skipped for the rest of that cached session: after the credits refill, restart
  the gateway if a session stays off the lane (for a profile that leads on the
  lane, also check `billing_provider` in its `session_model_usage`). The
  primary's own restore cooldown is 60 s, doubling on repeated rate-limit or
  billing failures up to 4 h, or the provider's reset time when a 429 gives one.
- **Auxiliary tasks follow the turn.** An `auto` auxiliary call (`vision`,
  `web_extract`) uses the main runtime, so while turns stay on the lane those
  calls bill the credits too. After a payment error it tries the task's own
  `fallback_chain`, then the main model, and does not walk `fallback_providers`;
  an auxiliary call treats only 402/403/404/429 as a payment error, so a lane's
  400 does not fall through.
- **Cost.** A lane turn reports an estimated cost from Hermes' price table; the
  real spend is the Console's. OpenCode's `/credits` balance counts it: it
  reads every profile's `session_model_usage` rows billed to `anthropic`
  (read-only) and charges them in the pool's order. That order is
  `hermes.order` in `~/.config/opencode/credit-lanes.json` (a private overlay
  file; the tracked `opencode/lib/credit-lanes/lanes.example.json` shows the
  shape); change it with the
  pool's priorities, or the estimate charges the wrong org.
- **Keys.** The env names sit in the shared `hermes/` folder and, as a second
  copy of the same value, in OpenCode's `opencode/` keystow folder. The pool entries
  read the variable by name, so rotate both copies and restart the gateway. A
  profile without its own `anthropic` rows reads the root `auth.json` read-only;
  its first rotation or bench writes a copy of its own, which then shadows the
  root: `hermes auth list` at the root does not show or clear that profile's
  bench, and a rename at the root does not reach it.
- **Exposure.** Terminal and code-execution children drop secrets by name, and
  the list holds each registered provider's variables, not these names, so a
  child of any profile that holds them can read every lane key (in the shared
  folder, every profile). A leak costs at most the orgs' monthly credits; a key
  that is someone else's grant stays only while that grant lasts.

### `agent.*` does not inherit from the root profile

A named profile's config is `$HERMES_HOME/config.yaml` deep-merged with the
built-in `DEFAULT_CONFIG` **only** — the root `~/.hermes/config.yaml` is never a
parent. `--clone` copies it once at creation time; that is not live inheritance.

`DEFAULT_CONFIG["agent"]` has **no** `reasoning_effort`, so omitting it does not
inherit the root's `medium` — it resolves to `None`, and each provider path then
differs (native Anthropic sends no `thinking`/`output_config`, Codex defaults to
`medium`, OpenRouter to `medium` enabled): a T1 left unspecified while its
fallbacks run `medium`. **Set `agent.*` keys per profile, always.**

## Authentication inheritance

`auth.json` is per-profile, **but** a named profile with no entry for a provider
falls back **read-only** to the default profile's `~/.hermes/auth.json`.

- **OAuth logins happen in default only** (`hermes model`, no `-p`). Codex,
  Copilot and xAI-OAuth creds are then inherited by every profile. Running
  `hermes model` _inside_ a worker writes that profile's `auth.json` and shadows
  the inherited creds for that provider (writes never propagate).
- **Shadowed creds survive a default re-login, and `hermes doctor` will not see
  it.** Doctor inspects default, so it reports the provider healthy while a
  worker still loads its own stale entry; the symptom is uneven (the model keeps
  answering while a tool that resolves through the credential pool, such as
  `x_search`, goes missing). Confirm with `providers` in
  `~/.hermes/profiles/<name>/auth.json`; repair by dropping that provider key so
  the profile inherits default again. Prefer editing the file over
  `hermes auth logout`, which may revoke upstream and take the shared credential
  down with it.
- **Anthropic subscription = the `claude` CLI's login, through a provider
  plugin.** The plugin (named and pinned in the private overlay, installed by
  `scripts/external-plugins.py`) drives the official `claude` CLI, so the
  subscription bills the account `claude` is logged into: a `claude /login`
  changes which account the subscription tiers bill. Hermes holds no
  subscription token of its own, so there is no row to add, refresh or fork.
  Which account that is, and the provider id each tier names, is this
  machine's layout and lives in the private overlay.
- **The `anthropic` provider is the Console API-key lane only, so keep its
  `claude_code` row suppressed.** Upstream seeds that row (the Claude Code
  Keychain login) into the `anthropic` pool; left alone it would spend the
  subscription from a lane that is meant to spend credits. `hermes auth remove
anthropic claude_code` suppresses it, and `auth add` clears every suppression
  of the provider, so remove it again after each add. **The suppression is per
  home:** a profile reads `suppressed_sources` from its own `auth.json` only, so
  one that borrows the root rows still seeds the row until its own file
  suppresses it.
  `../bin/hermes-python scripts/claude-code-suppression.py` lists every home
  missing it (exit 1) and `--fix` adds it through the runtime, touching no
  pool; restart the gateway afterwards.
- **OpenCode runs on the same `claude` login.** Its Claude models go through
  OpenCode's built-in Claude Agent provider, which drives the same CLI on its
  own login ([`opencode/README.md`](../../opencode/README.md) "Accounts"), so
  a `claude /login` changes the account OpenCode's Claude models run on too,
  and both draw on that account's pool.
- **Parallel OAuth refresh.** Several workers refreshing the same rotating
  refresh token at once can race to `invalid_grant`; move high-parallelism
  workers' T1 to an API-key provider if it bites.

## Secrets layering

No `.env`. Two paths fill an environment, and both read only the `inject` items
directly inside a folder, never a sub-folder's:

- **The `hermes` CLI** (TUI, dashboard, a profile alias running bare
  `hermes -p <name>`) gets `global/` + `hermes/` from keystow's own entry.
- **The gateway and each profile's helper** get their selection from
  `scripts/keystow-env.sh`, the one place that decides it. Every profile gets
  `global/` whole; only the Assistant gets messaging names (`TELEGRAM_*`) from
  `hermes/` and from its own `hermes-<profile>/`, and no profile gets
  `DISCORD_*` bot names from them; a later folder's item replaces an earlier
  one's of the same name.

Mechanics: [`ops/install.md`](ops/install.md) "Secrets mechanics". What belongs
in each folder:

- **`hermes`** — keys only Hermes uses, needed by every profile and worker
  session (OpenRouter, `GITHUB_TOKEN`, `FAL_KEY`, `GROQ_API_KEY`, the dashboard
  auth pair and the two `ANTHROPIC_CREDIT_*` lane keys shared with OpenCode).
  The messaging keys (`TELEGRAM_*`) parked here are the **assistant's**:
  `keystow-env.sh` passes them to assistant and drops them from `hermes/` for
  the other profiles. It drops `DISCORD_*` for every profile: the Assistant's
  Discord bot is retired ([decision](decisions/mobile-access.md)). Do not
  delete the Telegram keys as dead weight.
- **`global`** — keys keystow shares with other tools (editor, MCP servers,
  CLIs), including the web-search keys.
- **`hermes-<profile>`** — the bot's own `TELEGRAM_BOT_TOKEN` +
  `TELEGRAM_ALLOWED_USERS` (plus `TELEGRAM_HOME_CHANNEL` /
  `TELEGRAM_DM_CHAT_ID`). Only `hermes-assistant` carries them:
  the assistant is the one bot, and `keystow-env.sh` drops messaging keys
  from every other profile's own folder. One bot, one folder; never share a bot
  token between folders.
- **OAuth** is not a layer: see "Authentication inheritance".

**Multiplex changes where these folders land.** Scope-aware reads inside the
gateway (bot tokens, search keys, `GITHUB_TOKEN`, TTS keys, …) resolve ONLY from
each profile's secret scope and never fall back to the process env. Every
gateway-served profile therefore carries `secrets.command` →
`scripts/profile-secrets.sh <profile>`, which emits `global/` + `hermes/`
(messaging keys filtered per profile) + `hermes-<profile>/` as dotenv lines at
startup (and derives `TELEGRAM_CRON_THREAD_ID` from the persisted Inbox topic for
assistant), the selection above. Raw-env readers (dashboard auth) still read the
process env the launcher passes — which is also why `BU_CDP_URL` must never be in those folders:
`browser_exec` copies it raw and it would pre-empt real-profile browsing for
every profile at once (see [`ops/browser.md`](ops/browser.md)).

**The helper must succeed in one fast run.** Hermes runs `secrets.command` per
`HERMES_HOME` and kills it at `helper_timeout_seconds`; a Telegram adapter that
then finds no token fails NON-retryably, so that bot is dead until the next
gateway restart. `profile-secrets.sh` therefore must be fast and complete in one
run: it lists each keystow folder once and reads every value in one `keystow
run`, and every config sets `helper_timeout_seconds: 60`. A successful result is
kept for the life of the process. When keystow cannot be read the helper exits
non-zero and Hermes rejects the result instead of caching an empty one: for a
served profile the source is then not marked as applied, so it is tried again at
that profile's next hydration; for the launch home (the root profile) the
attempt is marked applied either way, and that profile also has the launcher's
environment. A later successful read does not start a bot adapter that found no
token when the gateway started: that still takes a gateway restart. Rules for
editing the helper live in `AGENTS.md`.

Worker sessions need no unique secret (see [`topology.md`](./topology.md)
"Topology"); the gateway launcher's own `PATH` and keystow launch are in
[`operations.md`](./operations.md) "Gateway as a persistent service".
