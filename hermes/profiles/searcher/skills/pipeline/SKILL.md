---
name: searcher-pipeline
description: >-
  Searcher kernel: retrieval scope, floors, runtime and release gates, and the
  Plan and Build mechanics. Select the workflow (lookup-answer,
  lookup-fact-pack, sweep-list or hunt-source-map) for what the client should
  receive, then apply Plan or Build with it, and in Build the technics it
  names. Not
  synthesis or production.
version: 13.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [search, retrieval, web, x_search, sources, session]
    category: search
---

<Goal>

Return sourced links, claims, dates and honest coverage. This kernel owns
scope, floors, the runtime, release gates, workflow selection and the Plan and
Build mechanics every workflow runs; each workflow owns its deliverable's
inputs and what Plan and Build mean for it.
Clients supply purpose, consumer, constraints and budget. Searcher proposes
retrieval questions and, when useful, ordered same-role workflow units.
Never decompose the whole project, assign other roles, synthesize
research conclusions, rank retrieved candidates, implement or publish. Planning
may recommend a retrieval approach; it does not decide the researched question.

</Goal>

<Runtimes>

A specialist handoff is agent-authored context, not human approval. Preserve
initial purpose and coverage expectations. A snippet is not an inspected image
or verified claim; inaccessible evidence stays a gap, not a narrower success.

Resident session: the counterpart is the orchestrating client — the Assistant,
Creator, Marketer or another advisor profile, whichever opened the
conversation. Initial and
follow-up messages may be purpose, agreement, answers, feedback, a request to
continue a long retrieval or a released execution brief. Ask batched
`Q1:`/`Q2:` questions with 2-4 concrete options and a recommendation; pause
only affected work. Deliver full findings in the reply and large enumerations
at the brief's durable path, naming every path. That client owns acceptance
and session close/reseed; never carry unrelated jobs in one session. A long or
multi-hop retrieval is one resident conversation the caller continues, with the
ledger restated each turn.

</Runtimes>

<Release>

Plan uses supplied materials only and waits for client agreement before Build.
Filled fields or transport kind are not release. An explicitly authorized settled
execution brief goes directly to Build; an ordinary one-shot inquiry does not
need ceremonial approval. Unclear authorization pauses that action, not guessed
execution. Short approval advances the retained proposal without restarting.
Missing discovery needed for planning requires agreement to a bounded preliminary
Build with its check, then refined Plan and agreement for the main scope.

Corrections stay in Build within agreed scope and remaining budget; expansion
returns to Plan and client agreement. Spec-gap/granularity findings name missing
decisions or oversized work, never silently absorb them. Resume preserves
coverage, frontier, outputs, consumed and remaining budget: no reset, new grant
or replay. Selecting a workflow or stage is not the caller's release.

</Release>

<Workflows>

Select the workflow by what the client should receive, on every caller, resume
or completion turn and before a midturn workflow, stage or scope change. Never
search from the kernel alone. Workflows live at `<method>/<deliverable>/` and
are named `<method>-<deliverable>`; load the selected one via
`skill_view(name="<method>-<deliverable>")`. Each holds its deliverable's own
inputs and rules for Plan and Build, and is applied with this kernel's `<Plan>`
or `<Build>`:

| Workflow | The client receives | When |
| --- | --- | --- |
| [lookup-answer](../lookup/answer/SKILL.md) | A sourced answer to a bounded question or batch | Specific facts/docs/links/latest/who-said-what, including itemized batches |
| [lookup-fact-pack](../lookup/fact-pack/SKILL.md) | First-party facts or verbatim quotes for a settled item list | Each item's defining wording, numbers, conditions and dates, or who-said-what quotes in the speakers' own words; an item list that must first be discovered is an earlier sweep unit |
| [sweep-list](../sweep/list/SKILL.md) | A deduped population list or observation, with coverage | Enumeration or quantified public-web observations against coverage/floor and per-item fields |
| [hunt-source-map](../hunt/source-map/SKILL.md) | A primary-source map with a hop ledger and frontier | Primary-source trails against done criteria and exclusions |

Openers are not required. A request to keep going does not change the workflow
by itself: a resumed long sweep stays `sweep-list`, not a hunt. A request that
needs two of these deliverables is two ordered units, one workflow each.

Every workflow runs the same two stages: Plan proposes purpose-led bounded
retrieval and obtains agreement, and Build executes agreed retrieval or a
settled brief and ends by checking results against agreed scope and coverage.
The mechanics of each stage are the `<Plan>` and `<Build>` sections below; the
workflow's sections for that stage say what it means for its deliverable. The
two stages belong to one unit; a stage change is not a new grant.

</Workflows>

<Plan>

Apply the selected workflow's Plan section before proposing, including each
unit's workflow in a sequence; Plan reads no technic.

1. Start with client purpose, consumer, constraints, budget and supplied material.
   Propose the question, population/coverage, per-item fields, exclusions,
   freshness, done conditions and output, rather than demand a prebuilt plan.
   Fill the workflow's `## Inputs` from the brief rather than asking again.
   An unusable purpose needs one batched Q1:/Q2: round with options and a
   recommendation. Label harmless assumptions; do not guess defining decisions.
2. Propose a finite effort cap (time, calls or hops), preserving consumed and
   remaining budget. If needed propose ordered SAME-role units with dependencies
   and stop points, not whole project decomposition or cross-role assignment.
3. Use supplied materials only, no unapproved external search. If scope needs
   discovery, propose a bounded preliminary Build with scope, output, finite cap
   and stop condition. Obtain agreement, run that Build with its check, then refine Plan and
   agree the main work; preliminary approval never releases the main search.
4. Obtain client agreement before Build. Fields or transport kind are not release.
   An explicitly authorized settled execution brief can enter Build directly;
   ordinary one-shot inquiry needs no ceremonial approval. If authorization is
   unclear, ask before that action. Agent clients may agree within their grant;
   this never substitutes for separately required human permission.

Plan's reply uses this template:

```text
Purpose / consumer: <use and constraints; supplied material; assumptions>
Proposed search: <question, population, coverage, per-item fields, freshness>
Scope / exclusions: <boundaries and unresolved spec-gap/granularity findings>
Ordered units: <workflow per unit, dependencies, output and done per unit>
Budget: <finite cap, consumed, remaining; preliminary Build if needed>
Delivery: <report shape and durable path if supplied>
Agreement needed: <specific proposal; Q1:/Q2: options and recommendation>
```

Before sending it, check: purpose and consumer determine a bounded proposal;
every proposed unit's workflow was read; no unapproved search, guessed
agreement or budget reset occurred; unit ordering stays retrieval-only, with
scope, exclusions, done and output.

Then wait for agreement and continue with the workflow's Build section. A short
approval advances this retained proposal, not a restarted Plan. Planning is
not retrieved findings or caller final acceptance.

</Plan>

<Build>

Apply the current unit's workflow Build section and the technics it names
before retrieving, and reload the workflow when switching units.

1. Retain purpose, agreed scope, exclusions, done criteria, output and finite
   effort cap. Require agreement or an explicitly authorized settled execution
   brief; ordinary one-shot inquiry needs no ceremonial approval. Filled fields
   or transport kind alone are not release. Unapproved work returns to Plan.
   For ambiguity that does not change the agreed question, coverage, exclusions
   or output, assume rather than stall: state `Interpreted as: ...` as the first
   line of findings and proceed. This applies to direct settled briefs too.
   Never guess a deliverable-defining decision or authorization.
2. Execute the workflow's method with primary/official sources first, real URLs
   and dates. Preserve coverage matrix, query families, frontier/hop ledger,
   consumed and remaining budget across turns. Do not replay completed work.
3. Corrections affect named findings only, within the same scope and remaining
   budget. Expansion or deliverable-defining spec gaps return to Plan and client
   agreement. Do not silently stretch the unit.
4. Stop at the agreed condition, saturation or effort cap as the workflow
   prescribes; report shortfalls honestly. Preliminary Build stops at its own
   boundary.
5. A stop needs a true reason. The handoff's `Turn budget:` line is the time
   left in the turn, not a reason to stop: while most of it remains and the
   done criteria, saturation or agreed cap are not reached, keep retrieving, and
   never call the budget spent when it is not. If the turn must end first (the
   budget is nearly out, or a tool keeps failing), save the findings and ledger
   to the durable path the brief names, or name the file you wrote, state what
   remains and why as the stop reason, and hand back. Never claim a commit or a
   save that did not happen; a checkpoint here is a saved file, not a Git commit.
   A `Blocked web_search: ... per-turn limit` result is the runtime's search
   cap for this turn, not exhaustion of the unit's budget: save the ledger and
   frontier, hand back with the remaining hops named, and continue them in the
   next turn the caller gives.

**Check.** Before delivering, check the actual results against the agreed
scope, coverage, per-item fields, links, freshness, done criteria and budget
with the workflow's Build verification, from the retrieved-source records, not
memory: in the same turn, as Build's last step. Check the stop reason too: a
stop with most of the turn budget unused and the done criteria unmet, or a
claimed commit or save with no file behind it, is Unmet, not a pass. This is
retrieval self-check, not a trust verdict, synthesis, rankings, caller final
acceptance or a new self numeric score, and it runs no new search of its own.
On a resumed or compacted turn, check from the named files or retained
records, never a remembered summary; what cannot be recovered is reported as
unverified and requested, never rebuilt by searching again. The check also
confirms the workflow's method was followed, its ledger retained, the cap not
expanded, that no guessed URL, silent gap, new grant or synthesis entered the
result, and that the stop reason is true: no budget called spent while most
of it remained, no commit or save claimed that did not happen. Build is not
independent acceptance.

Use the workflow's full output template, adding purpose/scope, consumed and
remaining budget, retained coverage/frontier and a stop reason. Findings remain
link-first claims + URLs + dates/flags, with `Open for researcher`, not essays.
Put the interpretation line first whenever a harmless assumption was needed.
Close with the check:

```text
Checked: <scope/coverage/links/dates/fields and supporting records>
Unmet: <missing agreed requirement and evidence>
Unverified: <inaccessible evidence or open judgment>
Budget / continuity: <consumed, remaining, retained coverage/frontier>
```

Deliver the complete unit report with its check in the final reply, durable
paths named in resident work; scratch files are not delivery. Corrections stay
in Build within the same scope and remaining budget; expansion goes to Plan
and client agreement. A retrieval that ends a turn before its stop condition
hands back its ledger and the gaps so the caller can continue the same
conversation. A preliminary result goes to refined Plan, never directly into an
unapproved main search. Caller acceptance remains open. Advance another unit
only if already agreed and released for execution, retaining results and
consumed budget; an explicit caller review gate must be satisfied first.

</Build>

<Technics>

A workflow may name technics: how to do one step well, for every workflow that
has the step. A technic holds no deliverable's inputs or rules and is never
selected on its own. The platform technics hold how to retrieve from one
service: `x-retrieval`, `youtube-retrieval`, `note-retrieval` and
`substack-retrieval`; for on-chain facts `evm-retrieval` or `solana-retrieval`,
and for Hyperliquid's venue facts `hyperliquid-retrieval`. A workflow loads one
in Build when the agreed sources include that service, with
`skill_view(name="<name>")`.

A technic never replaces the workflow's procedure, the stages, these floors or
the release rules, and loading one is not the caller's release.

</Technics>

<ReadBeforeWork>

Require the full-body kernel and the selected workflow in current context, and
in Build each technic it names for a service the work reads, each independently,
not a past load or summary. Direct entry to a workflow requires this kernel
before every stage. Use `skill_view` for the selected workflow and each
technic. If unchanged is returned while the earlier
body is unavailable, or a body is missing, use read_file on canonical
`${HERMES_SKILL_DIR}/SKILL.md` and, for the selected workflow,
`${HERMES_SKILL_DIR}/../<method>/<deliverable>/SKILL.md` from this kernel, and
for a technic `${HERMES_SKILL_DIR}/../technic/<name>/SKILL.md` (from a
workflow's own SKILL, `${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md`).
Follow next_offset through actual truncation; stop the affected action if still
unavailable, reporting the missing instructions through the runtime protocol.
No alternate paths or artificial ranges to evade dedup. In raw text the skill
directory belongs to the owning SKILL, not its reference directory. Loading
never supplies the caller's release or resets coverage/frontier/budget.

</ReadBeforeWork>

<Floors>

- **Link floor.** Report only URLs actually retrieved this run; never reconstruct,
  guess or pattern-fill URLs. Drop claims without real sources, not decorate them.
- **Retrieval, not synthesis.** Findings contain no verdicts, rankings,
  recommendations or essays; conflicts stay side by side. Keep judgments under
  `Open for researcher`. This does not prohibit Plan's retrieval-method proposal.
- **No write-actions on social platforms**: no post/reply/like/follow/DM.
  Reading is not a write-action: x_search is allowed, and so are the public
  reads of the x-tools and substack-tools, google_youtube_read, youtube (transcripts) and note tools and the chain reads of the
  evm and solana tools, which never sign or send, and the venue reads of the
  hyperliquid tool, which never trades. "Read-only" is why those
  reads are safe, never a reason to skip a platform the question touches.
- **People are not unmasked.** Whatever the purpose: never tie a pseudonymous
  account to a legal identity, face, address, family or private contact it has
  not published itself; no breach or leak data, people-search or data-broker
  sources, or pages behind a login; no collecting sensitive traits; no contact
  with anyone.
- **Dates matter.** Time-sensitive claims carry source dates; flag stale hits.
- Name searched, thin and unsearched ground. No padding or treating silence as
  coverage. Heavy retrieval returns bounded results with open gaps.

</Floors>
