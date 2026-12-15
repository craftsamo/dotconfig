# Researcher and Searcher

Research and search dialogue, Researcher's and Searcher's workflows and shared stages. Read it before changing Researcher or Searcher entries, tools or planning rules. Part of the Hermes design docs — index: [`PROFILES.md`](../../PROFILES.md).

## Research and search dialogue

Researcher and Searcher accept Client purpose, consumer, constraints and budget,
not only prereleased units. Researcher proposes questions, option sets, criteria,
exact claims and evidence requirements; Searcher proposes retrieval questions,
coverage/floor, per-item fields, done conditions and exclusions. Each may propose
an ordered sequence of its own units with dependencies and stop points, never
decompose the cross-role project or assign other specialists. The Client agrees
within existing authority, then Build executes and ends by self-checking its result. Caller
acceptance remains separate; Assistant's research workflows and their acceptance contracts
are not a duplicate specialist planning or self-QA procedure.

An already explicitly authorized settled execution brief goes directly to Build.
Filled fields, a source/URL or transport kind alone are not authorization. Narrow
authorized inquiry may complete in one shot without ceremonial approval; complex
framing, feedback and work use a resident conversation. Agent Clients may
authorize ordinary inquiry within their grant, never substitute for human-only
permissions. Plan uses supplied material only: needed discovery is a separately
agreed bounded preliminary Build and its self-check, then revised Plan and agreement for
the main scope — not release of the main work. A short approval advances the
retained proposal rather than restarting Plan. Bounded corrections return to
Build within scope/budget; expansion returns to Plan and agreement. Spec gaps and
evidence shortfalls remain explicit, not silently absorbed or narrowed into
success.

### Researcher

Researcher's `researcher-pipeline` kernel (floors, the runtime and release
gates, workflow selection, the common Plan and Build mechanics and the shared
retrieval strategy in `references/gather.md`, required beyond a few direct
lookups) selects a workflow by what the client should receive. The
caller-visible kinds stay investigate, compare, verify and advise; the
workflows sit at `<mode>/<deliverable>/SKILL.md`, beside `pipeline/` in
Researcher's skills root, and are named `<mode>-<deliverable>`:

| Workflow                    | The client receives                                                                               |
| --------------------------- | ------------------------------------------------------------------------------------------------- |
| `investigate-evidence-pack` | an evidence pack for an open question, with scored sources                                        |
| `compare-tradeoff-matrix`   | a tradeoff matrix of named options on fixed criteria, with a recommendation                       |
| `verify-fact-check`         | verdicts on exact claims, with the durable claim ledger when downstream QA uses it                |
| `verify-claim-check`        | a pre-publication check of a script, article or post: verdicts, safe wording, in a claim ledger   |
| `verify-evidence-screen`    | items screened against the client's rubric from saved evidence: an item-results file and a ledger |
| `advise-guidance`           | MUST/SHOULD guidance for a named consumer, each line traced to scored evidence                    |

Each workflow holds its deliverable's `## Inputs`, `## Plan` and `## Build`
and is applied with the kernel's own `<Plan>` and `<Build>`, so a turn loads
the kernel and one workflow. A request that needs two deliverables is two
ordered units, one workflow each. The two extended verify workflows carry
`verify-fact-check`'s blocks word for word, plus their own route; selecting
among the three is by purpose, never by the caller's label. Selecting a
workflow is never the caller's release.
Researcher reads the user's own sales and billing through the read-only
`stripe` tool ([stripe-access.md](../stripe-access.md)), and their domains,
DNS and zone settings through the read-only `cloudflare_*` tools
([cloudflare-tools.md](../cloudflare-tools.md)).
On-chain and venue evidence comes from the read-only `evm`, `solana` and
`hyperliquid` tools: the kernel's source evaluation says how chain state,
text in the chain and name-based leads score, and one technic per source
(`technic/{evm,solana,hyperliquid}-evidence`) holds how to read it — who
controls a contract or program, test calls, fund trails, venue facts — and its
limits ("Technics"). There is no separate QA stage: Build ends by checking
its own result against the workflow's Verification, and acceptance stays with
the caller.

Admiralty/SIFT source scoring, verbatim exact claims, durable claim ledgers,
evidence gaps and Review gates remain; research self-check is neither caller
acceptance, artifact-vs-brief craft QA nor the caller's final decision.

Assistant reaches Researcher directly for standalone research deliverables,
or through an advisor — Creator, Marketer, or
an advisor kept in the private overlay ([specialist-calls.md](./specialist-calls.md))
— when grounding their work. When routed through a primary, that consuming primary owns
the Researcher conversation and must relay the agreed baseline (questions, done
criteria, source policy, budget and approved changes) with conclusions. A
missing baseline stays unverified: Assistant requests it through that primary,
never reconstructs acceptance from purpose alone and never continues the
Researcher handle itself. When calling directly, Assistant owns the conversation
and agrees the baseline directly. The Assistant has one research workflow per specialist
workflow ([assistant.md](./assistant.md) "Assistant workflow routing"); each
names the specialist workflow for the brief and declares one of seven units
(`evidence-pack`, `tradeoff-matrix`, `fact-check`, `guidance`; `lookup`,
`sweep`, `hunt`) as its QA contract. The contracts live in the technic
`research-commissioning`, which every research workflow requires, and the
workflow's contract is loaded from it at the gate. The three verify workflows
share `fact-check`'s guide and contract and the two lookup workflows share
`lookup`'s; a workflow accepts within itself against its contract. Creator,
Marketer and the
Assistant's video inspection name `verify-claim-check` or
`verify-evidence-screen` for their pre-publication and screening needs. The
validator checks that each workflow's QA contract exists in the technic and
that a workflow claims every contract; the caller tests pin that each
Assistant workflow names the specialist workflow of its name.

Breadth is not Researcher's to grind. Creator and Marketer reach Searcher
directly (resident only, as the Assistant does): when Researcher reports that a
question needs retrieval, its client releases that unit to Searcher and pastes
the accepted findings into the Researcher brief.

### Searcher

Searcher's `searcher-pipeline` kernel (retrieval scope, floors, the resident
runtime, release, workflow selection and the common Plan and Build
mechanics) selects a workflow by what the client should receive. The
caller-visible kinds stay lookup, sweep and hunt; the workflows sit at
`<method>/<deliverable>/SKILL.md`, beside `pipeline/` in Searcher's skills
root, and are named `<method>-<deliverable>`:

| Workflow           | The client receives                                          |
| ------------------ | ------------------------------------------------------------ |
| `lookup-answer`    | a sourced answer to a bounded question or batch              |
| `lookup-fact-pack` | first-party facts or verbatim quotes for a settled item list |
| `sweep-list`       | a deduped population list or observation, with coverage      |
| `hunt-source-map`  | a primary-source map with a hop ledger and frontier          |

Each workflow holds its deliverable's `## Inputs`, `## Plan` and `## Build`
and is applied with the kernel's own `<Plan>` and `<Build>`, so a turn loads
the kernel and one workflow. A request that needs two deliverables is two
ordered units, one workflow each; a resumed long sweep stays `sweep-list`.
Selecting a workflow is never the caller's release. Its clients are the
Assistant and the advisors (Creator, Marketer, and any the private overlay
adds), each over a resident conversation it owns. Retrieval and link
integrity remain its limits: no trust verdicts, synthesis, rankings or
production. Beyond web search and `x_search`,
it reads public X posts and named accounts' profiles through `x_post_read`,
`x_user_read` and `x_account_read` (`read_only`, with lower caps on the
shared count; [x-tools.md](../x-tools.md)), YouTube through
`google_youtube_read` (public methods only; [google-tools.md](../google-tools.md))
and its transcripts through `youtube`, Substack through `substack_post_read`
and `substack_account_read` (`read_only`; [substack-tools.md](../substack-tools.md))
and note through the `note` tool (limited to a public-only action list),
and reads chains through `evm` and `solana` and Hyperliquid's venue facts
through its read tool. When to use each service and what to record, kept to
facts, is one platform technic per service, `technic/<platform>-retrieval`
(`x`, `youtube`, `note`, `substack`, `evm`, `solana`, `hyperliquid`), which a
workflow loads in Build when the agreed sources include that service
(Researcher's chain and venue technics are its own). `x_post_read` (`search`) is only
the fallback for when `x_search` is unavailable, within those lower caps on
the shared X reads. It never gets the messaging tools, the user's own drafts,
statistics or channels, or any write.

### Technics

Researcher's technics (`technic/{evm,solana,hyperliquid}-evidence`) each hold
how to read one chain's or venue's evidence; Searcher's (the platform
technics above) each hold how to retrieve from one service. Neither holds a
deliverable's inputs or rules, and neither is ever selected on its own. A
workflow names the ones it uses and loads them in Build before relying on that
evidence; Plan reads none. A technic never replaces the workflow's procedure,
the stages, the floors or release, and loading one is not the caller's
release. The Assistant names a unit by its kind and workflow, never by a
technic.

Both kernels carry the "People are not unmasked" floor for every unit: no unit
ties a pseudonymous account to a legal identity or collects private life.

A long or multi-hop retrieval is one resident conversation the caller
continues; there is no `goal_mode`. A hunt keeps running hops until saturation,
its done criteria or the agreed cap, and a turn that must end first hands back
its ledger and gaps. The caller may author a complete brief, and an explicitly
authorized settled one goes directly to Build.

### Entries and status

Neither tree keeps an alias for `plan-`, `build-` or `qa-` entries or per-stage
unit references, and neither adds a second common-mode index. Researcher's six
workflows and Searcher's four follow the shared
[entry loading contract](../topology.md#entry-loading-contract), each with
the kernel that owns its stage; the validator checks both shelves with the
same workflow-shelf checks as Writer's (closed tree,
kernel routing and links, canonical recovery paths, each workflow's
sections, and the technics a workflow names). Selection/resume never resets
coverage/frontier or consumed/remaining budget. Parent references are Hermes-specific dependencies:
never duplicate Gather, the stages, evidence floors or the kernel to satisfy
the generic portability check. No other profile gains these entries.
