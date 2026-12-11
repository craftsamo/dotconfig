# Researcher and Searcher

Research and search dialogue, Researcher's mode entries, Searcher's workflows and shared stages. Read it before changing Researcher or Searcher entries, tools or planning rules. Part of the Hermes design docs — index: [`PROFILES.md`](../../PROFILES.md).

## Research and search dialogue

Researcher and Searcher accept Client purpose, consumer, constraints and budget,
not only prereleased units. Researcher proposes questions, option sets, criteria,
exact claims and evidence requirements; Searcher proposes retrieval questions,
coverage/floor, per-item fields, done conditions and exclusions. Each may propose
an ordered sequence of its own units with dependencies and stop points, never
decompose the cross-role project or assign other specialists. The Client agrees
within existing authority, then Build executes and ends by self-checking its result. Caller
acceptance remains separate; Assistant's Client guides and acceptance contracts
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

Researcher's `researcher-pipeline` kernel routes four modes, one per kind of
question: investigate (an open question, answered as an evidence pack),
compare (named options on fixed criteria, a tradeoff matrix), verify (exact
claims, verdicts and a durable claim ledger) and advise (directives for a
named consumer). Each mode has one entry per stage at
`pipeline/<mode>/<stage>/SKILL.md`, named `<stage>-<mode>`: the
Plan entry owns the framing the proposal needs, the Build entry owns the
synthesis, output template and the Verification its Build ends by
self-checking against. The stage mechanics themselves (the proposal, the
evidence Method and the self-check) are the kernel's own `<Plan>` and
`<Build>` sections, so a turn loads the kernel and one stage entry;
`references/gather.md` stays shared and is required beyond a few direct
lookups.
Researcher reads the user's own sales and billing through the read-only
`stripe` tool ([stripe-access.md](../stripe-access.md)), and their domains,
DNS and zone settings through the read-only `cloudflare_*` tools
([cloudflare-tools.md](../cloudflare-tools.md)).
On-chain evidence comes from the read-only `evm` and `solana` tools: the
kernel's source evaluation says how chain state, text in the chain and
name-based leads score, and `references/platforms/evm.md` and `solana.md`
(one per chain, like Marketer's per-service references) hold each chain's
patterns — who controls a contract or program, test calls, fund trails — and
limits. This is
the shape of Marketer's and Creator's advisory entries: modes named for the
work, one kernel, shared references. `validate_researcher_entries` enforces the
closed tree, kernel routing and links, canonical recovery paths and each
entry's stage sections. There is no separate QA stage: as in those advisory
entries, Build ends by checking its own result against the mode's
Verification, and acceptance stays with the caller.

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
and agrees the baseline directly. The Assistant has one research domain whose
Plan and Execute entries serve both Researcher and Searcher; its Plan guides and
the Execute entry's acceptance contracts keep the seven deliverable names (`evidence-pack`,
`tradeoff-matrix`, `fact-check`, `guidance`; `lookup`, `sweep`, `hunt`), which
map to the investigate, compare, verify and advise modes and to Searcher's
workflows of the same kinds; the validator enforces that caller-side mapping.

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
workflow loads in Build when the agreed sources include that service;
Researcher keeps only the chains' references. `x_post_read` (`search`) is only
the fallback for when `x_search` is unavailable, within those lower caps on
the shared X reads. It never gets the messaging tools, the user's own drafts,
statistics or channels, or any write.

### Technics

Some research purposes recur with the same sources, fields and checks every
time. Those are **technics** of Researcher: flat `technic/<name>/` leaves,
each naming one of its modes in `metadata.hermes.mode` and routed by the
kernel's `references/capabilities.md`. A technic is loaded beside its mode
entry and adds the purpose's brief fields, source route, per-item record and
extra checks; it never replaces the mode's procedure, the shared stages, the
floors or release, and choosing one is not release. The mode stays the shape
every caller mirrors (the Assistant's units and QA contracts are unchanged), so
a technic needs no caller-side unit or QA contract of its own. The Assistant's
research Plan entry and Marketer's and Creator's pipelines name each technic
with its unit and the brief fields it needs, and tests keep those tables equal
to `technic/`. `validate_mode_technics` checks each leaf's mode, its loading
and recovery contract and that its capability row routes it to the same mode.

Searcher's technics are different: each holds how to retrieve from one service
(the platform technics above), no deliverable's inputs or rules, and is never
selected on its own. A workflow names the ones it uses; a technic never
replaces the workflow's procedure, the stages, the floors or release, and
loading one is not the caller's release. The Assistant names a Searcher unit
by its kind and workflow, never by a technic.

Both kernels carry the "People are not unmasked" floor for every unit: no unit
ties a pseudonymous account to a legal identity or collects private life.

A long or multi-hop retrieval is one resident conversation the caller
continues; there is no `goal_mode`. A hunt keeps running hops until saturation,
its done criteria or the agreed cap, and a turn that must end first hands back
its ledger and gaps. The caller may author a complete brief, and an explicitly
authorized settled one goes directly to Build.

### Entries and status

Neither tree keeps an alias for `plan-`, `build-` or `qa-` entries or per-stage
unit references, and neither adds a second common-mode index. Researcher's
eight stage entries and Searcher's four workflows follow the shared
[entry loading contract](../topology.md#entry-loading-contract), each with
the kernel that owns its stage. Selection/resume never resets
coverage/frontier or consumed/remaining budget. Parent references are Hermes-specific dependencies:
never duplicate Gather, the stages, evidence floors or the kernel to satisfy
the generic portability check. No other profile gains these entries.
