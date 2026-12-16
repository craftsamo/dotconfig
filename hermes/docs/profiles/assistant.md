# Assistant

Front-door Client: quality gate, visual design, creative early delivery,
workflow routing, tiers and pinned topics. Read it before changing the
Assistant's workflows, gate or topics. Part of the Hermes design docs — index:
[`PROFILES.md`](../../PROFILES.md).

## Assistant quality gate

For non-creative work, the assistant is the quality gate. Every specialist
deliverable (a resident session reply) is a candidate until the assistant has
verified the actual artifact per its acceptance contract under
`profiles/assistant/skills/` (the workflow that owns the deliverable, against
its domain's technic) and the floor in the kernel's `<QualityAssurance>`
section. Engineering accepts within its
workflow, through the `engineering-commissioning` technic's Quality assurance
section; a building workflow also applies its `references/inspection.md` row
for the job's archetype, and an answer-only workflow is accepted for the
requested answer. Writing
acceptance is the requester's contract: the `writer-commissioning` technic's
`references/acceptance/{index,prose,script}.md`, which it loads for a Writer
job and no other Assistant skill copies. Research acceptance likewise is the
`research-commissioning` technic's `references/acceptance/<unit>.md`, which
the research workflow that owns the deliverable reads. Writer's own editorial QA is a
separate pass ([writer.md](./writer.md) "Writer craft and independent
editorial QA").

- Defects go back to the same resident session as itemized feedback; the
  session is closed on acceptance.
- Delivery happens only after verification.
- External factual claims still ride researcher evidence supplied in the flow.

## Visual design

Assistant is the hands' only client and commissions them itself
([broker.md](../broker.md)); it adds no aesthetic gate. For newly authored video
it passes intent and acceptance (purpose, audience, destination, fixed words,
brand rules, exclusions, inputs, references and what each is for); the producer
designs the storyboard, which Assistant relays for the user's approval. When the
look is open, Creator proposes named directions that travel in the form's fields
and `note`, never a design ([creator.md](./creator.md)). Static UI images use the
`creative-commissioning` technic's `references/ui-design.md`. The hands keep
their own proposal and preview approvals.

## Creative early delivery candidate

Creative production is Plan -> Execute -> delivery, with no routine perceptual
acceptance stage:

- The Assistant does not repeat measurements, run learned verification as a
  second gate, polish a candidate before showing it, or consult Creator as a
  reviewer of a finished candidate. Do not restore routine broker inspection
  through learned skills or delivery references.
- It reads report completeness, obvious settled-constraint conflicts and spend,
  then forwards artifacts and limitations.
- Required failures still block final readiness and dependent use, but a
  viewable preview may be shown with them disclosed. Delivery is not acceptance;
  an early preview establishes neither final readiness nor approval.
- A check of returned media against its brief runs only on the user's explicit
  request, from `creative-commissioning` (its `references/inspection.md`), never as
  an automatic completion step: one scoped findings pass, not a repair grant or
  a chain of reviews. An item-by-item defect inspection of videos is the
  `video-inspection` technic instead.
- Unresolved direction gets an early representative sample (for a moving
  reference, composition and progression, not a static frame); rejecting the
  idea returns to interpretation, not polish. Samples keep their approval and
  spending rules.

## Assistant workflow routing

The `assistant-pipeline` root is tracked in this repository like every other
pipeline. Names of private accounts, businesses and people stay on the private
technic shelf, which the workflows reach by skill name only. The root owns
lifecycle, grants and delivery policy, and Chat mode whole (its `<Chat>`
section: Chat has no domains, so a skill of its own would hold only what
the kernel shares). Its independent child skills are the workflows of every
domain, one skill per deliverable beside the kernel's `pipeline/`; no domain
has a `qa-` skill. Creative's workflows deliver directly and hold the
explicitly requested inspection in the `creative-commissioning` technic.
Engineering, writing, research and marketing accept in their workflows,
against the technics `engineering-commissioning`, `writer-commissioning`,
`research-commissioning` and `marketing-commissioning` (marketing's campaign
parts are accepted in `plan-campaign`).
A workflow is one skill per deliverable. Writing's sit at
`<domain>/<destination>/<format>/`, named `<destination>-<format>`
(writing's `x-post`, `x-article`, `note-article`, `zenn-article`,
`substack-article`, `mail-message`, `chat-message`, `github-issue` and
`github-pull-request`). Research's sit at `research/<mode>/<deliverable>/`,
named `<mode>-<deliverable>` like the specialist workflow each one names
(Researcher's `investigate-evidence-pack`, `compare-tradeoff-matrix`,
`verify-fact-check`, `verify-claim-check`, `verify-evidence-screen` and
`advise-guidance`; Searcher's `lookup-answer`, `lookup-fact-pack`,
`sweep-list` and `hunt-source-map`). The unit each declares, the guides it
shares and the contracts are in [research.md](./research.md).
Engineering's sit at `engineering/<verb>/<object>/`, named `<verb>-<object>`,
one per deliverable: `explain-code` (an answer from a read-only OpenCode plan
run), `survey-report` (inventory, audit or handover), `diagnose-failure` (a
bug, failing test or incident, from a debug run; a fix is a separate
approval), `review-change` (a review of someone's change), `change-repository`
(a feature, change, refactor, migration, performance work, a typo or one
config value in an existing repository), `build-product` (a new product, or a
feature that adds screens or stored data, with HTML mocks before a roadmap) and
`create-repository` (a new repository, then planning on the clone). The shared
text is the `engineering-commissioning` technic: its Plan, Execute and Quality
assurance sections and the references `github-ops.md` (the job's record on
GitHub, the repository lifecycle, merge), `acceptance.md` (delivery and
optional close-out) and `inspection.md` (outcome evidence per archetype). The
building workflows `change-repository` and `build-product` apply the kind
technics `content-site`, `stateful-webapp`, `script-automation` and
`rendered-web-ui`; each building workflow and kind technic declares its
inspection row as "QA `<archetype>`", and the validator checks that every row
is claimed exactly once.
Creative's sit at `creative/commission/<subject>/`, named
`commission-<subject>`, one per hands subject: image-creator's `card`, `icon`,
`emoji`, `mascot`, `reimagine`, `kit`, `diagram`, `pixel-art` and
`illustration`; video-creator's `clip`, `music-video`, `ad`, `tour`,
`explainer-video`, `promotion`, `master`, `story` and `pixel-animation`;
audio-creator's `speech`, `sfx`, `music` and `mix`. The verb tells the
workflow from the hands' leaf `<verb>-<subject>` in the one skill index both
appear in. A workflow holds its subject's Client guide for Plan (use, Client
decisions, references, acceptance; not every subject has one) and its
commissioning for Execute (leaves, choosing and filling, transport,
round-trip and approvals), and loads the `creative-commissioning` technic by
name. The technic holds both modes' shared procedure under Plan and Execute
and the cross-subject references `reference-research.md`, `ui-design.md`,
`inspection.md` and `media-ops.md`; a creative job whose subject is not
settled yet starts from its "Choose the conversation, not a production leaf",
which names the workflow for each requested outcome that has a Client guide;
its "Subject workflows" under Execute lists every subject's. Creative stays
Plan, Execute and direct delivery, with no QA stage.
Marketing's sit at `marketing/<verb>/<object>/`, named `<verb>-<object>`, and
mirror Marketer's eight workflows one to one with the same names: `plan-discovery`,
`plan-positioning`, `plan-offer`, `plan-channels`, `plan-campaign`,
`review-strategy`, `review-content` and `analyze-outcomes`
([marketer.md](./marketer.md)). Each names the Marketer workflow it pairs
with, and the validator checks that every Marketer workflow has exactly one
Assistant workflow of the same name and that none is an orphan. `plan-campaign`
holds the campaign job: the released Writer, hands and own-text parts, their
acceptance, the optional review and the save through the `service-drafts`
technic. `review-content`, `plan-positioning` and `analyze-outcomes` hold the
rules of their deliverables, and the other four open with which Marketer
workflow serves them. The shared text is the `marketing-commissioning`
technic: its Plan (the role split and how to consult Marketer) and its Execute
(one Marketer conversation per job, reading its answers, the job's boundaries),
and the references `funnel.md`, `marketing-state.md` and `offer-channels.md`; a
marketing request whose deliverable is not settled yet starts from its "Plan".
The kernel selects a
workflow in every mode of its job, and the workflow accepts within itself (a
creative workflow delivers directly instead). The Assistant writes a deliverable no Writer
workflow serves itself, in its own turn and under the section "When no Writer
workflow serves the deliverable" of `writer-commissioning`; no Writer
commission or Writer acceptance applies. A Writer job is commissioned as Writer's
`<workflow>` workflow with the operation write, edit or analyze. The validator
lists workflows in a table of their own
([decision](../decisions/assistant-workflows-and-technics.md)).
A domain directory only groups its workflows (a destination
directory only its formats); each child's `SKILL.md` owns its index. No workflow
lives inside the kernel's directory, whose `references/` holds only the
shared lookups `workspace-layout.md`, `execute/resident-sessions.md` and
`execute/lookups.md`; what every domain shares in a mode is the kernel's
`<Plan>`, `<Execute>` and `<QualityAssurance>` sections. No `chat/`
directory (the validator refuses one), no aliases,
generated index, new overlay/symlink install mapping or default
`skills.external_dirs` expansion.

Authoring rules for the tree (no profile reads them at runtime, so they live
here and not in the kernel):

- **One work category, one reference per mode that needs it.** Each creative
  workflow owns its subject's Client guide and commissioning; the guide is
  never copied into the Execute part or the technic. The tree grows lazily: a
  reference is added when a category earns its own rules, and the owning
  `SKILL.md` names each direct reference.
- **Mode discipline.** A category never repeats content across modes: `plan/`
  holds feasibility, cost, decomposition and grant judgment where the
  Assistant owns them (a creative workflow's Client guide holds concrete
  visual intent, reference analysis and acceptance criteria), `execute/` holds brief content, and
  `quality-assurance/` holds verification contracts only.
- **What every domain shares in a mode is the kernel's.** A rule that holds in
  one domain goes into that domain's technic or workflow. A procedure every
  use of a workflow needs is never a `references/` file: a session can skip a
  reference, and after a compaction only a skill can be named for reloading.
  `references/` holds what applies by case (a subject, a deliverable type),
  and the workflow says which case requires which file.
- **Placement, asked in this order.** A piece of runtime text goes to the
  first home that fits:
  1. How a tool is called, which every holder of the tool needs: the tool's
     plugin skill.
  2. What every domain needs on every use of a mode, and how Chat sorts a
     request: the kernel.
  3. What one domain workflow reads by case (a subject, a deliverable type):
     that workflow's `references/`.
  4. A procedure reached from more than one workflow or mode, knowledge that
     must stay private, or anything that ships scripts: a technic, loaded by
     name (`cron-jobs`, `message-reply`, `account-operations`,
     `service-drafts`, `writer-commissioning`, `research-commissioning`, `engineering-commissioning`,
     `creative-commissioning`, `marketing-commissioning`); what a technic holds and what stays in the
     skill that loads it is in the
     [decision](../decisions/assistant-workflows-and-technics.md).
  5. Lookup knowledge reached from more than one workflow that is no procedure:
     the kernel's shared `references/` (`workspace-layout.md`,
     `execute/lookups.md`). A technic's description is read on every turn,
     so a short lookup does not earn one.
- **Chat sorts; the work it routes to is described elsewhere.** The
  kernel's `<Chat>` says what is answered inline and which technic or Plan
  the rest goes to. How a piece of that inline work is done (registering a
  job, reading a received message, running a
  project's script) is a technic, never a reference of Chat's own. The one procedure the section
  keeps is reading the previous session: a few lines, needed before any
  skill can be chosen.

Loading follows the shared [entry loading contract](../topology.md#entry-loading-contract),
with one delta: a turn selects its mode, and Chat, having no workflow, needs the
kernel alone (the operating contract names the kernel's path for recovery);
an approval-only reply follows existing job state and scope and never restarts
planning or widens a grant. Default's CLI adapter reads the same tree (see
[topology](../topology.md) "Default is the neutral CLI baseline").

### Routing and tiers

- **Telegram** auto-loads the root skill through the chat-wide
  `channel_skill_bindings` entry (DM plus fixed and user-created topics).
  **Discord** binds the allowlisted guild channel; auto-created threads inherit
  it. A Discord DM binding needs the literal DM channel ID (no user-ID
  wildcard): the first authorized DM is bootstrap-only, then its channel ID goes
  into `channel_skill_bindings` and `channel_prompts`, the gateway restarts, and
  `/new` starts the first working session.
- The gateway injects the skill body into a session's first turn;
  `compression.protect_first_n` does not prove the bodies stay present.
- **A session's skill index is built once and kept** (the session row stores
  its system prompt, so a gateway restart restores it unchanged). After an
  approved restart, a running session learns renamed or added skills through
  `/reload-skills`: the next turn carries what was added and removed, and
  `skill_view` resolves by name, so the new names work while the index still
  lists the old ones. `/new` is for a conversation that should start over; it
  starts a session on the refreshed index but carries nothing of the previous
  session over ("Reaching a previous session" below).
- The flow (Classify → Locate → Mode → Deliver), the question policy and tier
  choice (`inline` / resident session / OpenCode run) are owned by the root `SKILL.md`.
  The contract here: tier follows context
  dependence, not size; anything the user will give feedback on is a resident
  session started through `specialist_call(kind="work")`.
- The org is **flat by design**: profiles are global, resident sessions belong
  to their originating Client, and specialists never register work of their
  own: follow-up they propose returns in their reply and the assistant decides.
  Grants never propagate between specialists. Keep routing in sync with each
  `profile.yaml` description.

### Account and service tools

The write side of each account below is the Assistant's alone (never on A2A);
some tools are shared read-only with other profiles (the contract doc lists who
gets which action). Reads come from a local mirror or a live read, and a write
asks the user as its contract says (a card naming exactly what it does, with a
few contract-defined exceptions such as a transfer to the user's own address).
Nothing publishes, schedules or sends where nobody can approve. Mechanics live
in the plugin skills; the contract in the linked doc. What the Assistant adds
around a call, in any mode, is the technic `account-operations`
([skills](../ops/skills.md#skill-placement)).

| Service                                                   | Toolset                       | Notes                                                                                                                                                                                                                                                                           | Contract                                      |
| --------------------------------------------------------- | ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------- |
| Google Sheets, Gmail, Drive, comments, Cloud Run, YouTube | `google-tools-*`              | third-party package; grants stay off; no general `gcloud`; Apps Script stays a browser exception (technic `sheets-apps-script`); skills `google-tools:*`                                                                                                                        | [google-tools.md](../google-tools.md)         |
| WhatsApp                                                  | `whatsapp-tools-*`            | third-party package; grants stay off                                                                                                                                                                                                                                            | [whatsapp-tools.md](../whatsapp-tools.md)     |
| Signal                                                    | `signal-tools-*`              | third-party package; edit, delete and react stay off                                                                                                                                                                                                                            | [signal-tools.md](../signal-tools.md)         |
| Discord (user account, not the bot)                       | `discord-tools-*`             | third-party package; creating threads and forum posts stays off                                                                                                                                                                                                                 | [discord-tools.md](../discord-tools.md)       |
| Telegram (user account, not the bot)                      | `telegram-tools-*`            | third-party package; edit, delete, react, pin and mark read stay off                                                                                                                                                                                                            | [telegram-tools.md](../telegram-tools.md)     |
| X                                                         | `x-tools-*`                   | third-party package; read-only on X (media downloads on a card, grants stay off); browser stays off x.com except two saved-draft technics (`x-draft-post`, `x-draft-article`); Marketer and Searcher share reads                                                                | [x-tools.md](../x-tools.md)                   |
| note.com                                                  | `note_access`                 | drafts only, never publishes; browser stays off note                                                                                                                                                                                                                            | [note-access.md](../note-access.md)           |
| Substack                                                  | `substack-tools-*`            | third-party package; every write (drafts, releases, Notes) on the package's card, grants stay off; Marketer reads, Searcher reads posts only                                                                                                                                    | [substack-tools.md](../substack-tools.md)     |
| YouTube                                                   | `youtube_access`              | transcripts, downloads and Studio-only settings (after a `clarify`) for the Assistant; its API reads and writes go through `google-tools-youtube`; Marketer and Searcher read the API through `google_youtube_read` and use this tool for transcripts (Marketer also downloads) | [youtube-access.md](../youtube-access.md)     |
| EVM / Solana                                              | `evm_access`, `solana_access` | reads shared with Researcher, Searcher, Marketer; wallet actions the Assistant's alone                                                                                                                                                                                          | [web3.md](../web3.md)                         |
| Hyperliquid                                               | `hyperliquid_access`          | reads shared with Researcher, Searcher, Marketer; trading the Assistant's alone, increases on a card                                                                                                                                                                            | [hyperliquid.md](../hyperliquid.md)           |
| Stripe                                                    | `stripe_access`               | live or test per call; reads shared with Researcher, Marketer; every change on a card, refunds and invoices ask each time                                                                                                                                                       | [stripe-access.md](../stripe-access.md)       |
| Cloudflare                                                | `cloudflare-tools-*`          | third-party package; reads shared with Researcher, Marketer; every change on a card; tokens in the gateway's environment                                                                                                                                                        | [cloudflare-tools.md](../cloudflare-tools.md) |
| This Mac's audio (Discord app)                            | `screen_listen`               | one allowed app's output: minutes transcribed, or a session kept as a file; no account, no API, no card                                                                                                                                                                         | [screen-listen.md](../screen-listen.md)       |

Marketing work is the Assistant's to execute, with Marketer as its strategy
advisor ([marketer.md](./marketer.md)); its workflows are under
[Assistant workflow routing](#assistant-workflow-routing). An approved
service-side draft, whether a campaign's part, a service-bound writing
workflow's or creative's, is saved by the Assistant itself through the
`service-drafts` technic, exact remote-save consent first. Nothing publishes,
schedules or sends; the user publishes. Marketer's browser is never a fallback.

### Pinned Telegram topics

The assistant's `platforms.telegram.extra.dm_topics` (private `config.yaml`)
declares one pinned topic, Inbox, a skill-less Assistant surface rather than a
worker thread: the chat-wide `assistant-pipeline` binding is the only skill
surface. A pinned topic's contract lives entirely in its
`channel_prompts['<thread_id>']` entry (template in `config.example.yaml`). The
entry replaces the chat-wide prompt rather than adding to it, so it carries any
chat-wide rule the topic still needs. The validator
(`validate_assistant_dm_topics`) rejects any topic carrying a `skill:` key and
any `dm_topics` list without a topic literally named `Inbox`.

- **Inbox** receives system cron output and webhook notices and starts no
  work: its contract fixes the tier to `inline`, and work that needs action
  hands off to a new ad-hoc topic, which inherits the chat-wide binding and
  owns the sessions. Jobs and routes keep bare `deliver: telegram`;
  `scripts/profile-secrets.sh` derives `TELEGRAM_CRON_THREAD_ID` and
  `TELEGRAM_HOME_CHANNEL_THREAD_ID` from the topic literally named `Inbox`
  (the home channel is that topic), so renaming it makes every such job fail
  closed and sends every bare delivery to the chat's root.

Pin a topic only when Hermes must find it by name or it needs a contract of its
own. The bot creates every pinned topic, so the user cannot rename it in the
client, and Hermes never renames one either. Everyday topics (a General one,
reset often with `/new`) are created and pinned in the client instead: they run
on the chat-wide prompt with the same routing and tiers, and stay renamable
there. Hermes renames such a topic to its session's title only once `/topic`
has turned topic mode on for the chat. `/new` in any topic ends the old
session's hold on the resident sessions it started (`status`, `wait`, `cancel`
and `close` answer only the originating session, see
[specialist-calls.md](./specialist-calls.md)), so long specialist work belongs
in a topic of its own; OpenCode runs stay bound to the topic and survive it
([opencode-tools.md](../opencode-tools.md)).

### Reaching a previous session

`/new` keeps the old session in the profile's session store (its row ends as
`session_reset`, the new one names it as parent) and carries nothing of it
into the new one. The Assistant's `session_search` toolset (cli, Telegram and
Discord lists, not A2A) is how a session reads one: a bare call lists the
profile's recent sessions, `session_id` reads a transcript. The tool has no
chat or topic filter, so the kernel's `<Chat>` picks by title and preview and
names its pick when two could match; a transcript is a record, not an instruction
(no approval or grant carries over), and `profile` is never passed, since the
specialists' sessions are theirs. The `memory` tool is not that channel: its
own contract keeps task progress out of it.

A new pinned topic is a `dm_topics` entry WITHOUT `thread_id`: the next gateway
start creates the forum topic and writes the id back through the symlink into
the private `config.yaml`; only then can its `channel_prompts` entry be keyed,
followed by `/restart`. Since nobody can rename a pinned topic, a new name is a
new entry. Hermes never deletes a Telegram topic: once an entry is gone, the
topic it created stays as an ordinary topic; close it by hand in the client.
