---
name: research-commissioning
description: "Retrieval, verification, comparison, synthesis, guidance. Use when commissioning Researcher or Searcher for a research unit: proposal and agreement, routing direct or through the consuming primary, the resident session, the unit loop, acceptance against the contracts this technic holds, long retrievals and part handoff. The deliverable's own decisions stay with the workflow that loads it."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [research, researcher, searcher, commissioning, acceptance]
    category: technic
---

# Commissioning research

What every research job shares, whatever its deliverable: how you agree the
proposal with Researcher or Searcher, release its units, supervise the session
and accept what it returns. The workflow that loaded this technic is the
deliverable's workflow, which adds the deliverable's own decisions: its
decision surface and, for a variant, the fields it adds to the unit's core.

## Plan

**The Client owns purpose and agreement; the specialist proposes the research.**
Send purpose, consumer, constraints, budget and durable path directly to the
specialist: searcher for retrieval, researcher for a standalone research
deliverable. Researcher work that grounds creative or marketing work goes
through creator or marketer instead; the Searcher units you release are
always direct. A purpose-first session/peer request starts specialist Plan
without a prebuilt detailed spec. Researcher proposes questions, options, criteria, exact
claims, source policy, exclusions, done conditions, output and ordered same-role
units. Searcher proposes questions, population, coverage, per-item fields,
freshness, exclusions, done conditions, output and ordered same-role units. The
immediate Client agrees within already granted discretion; escalate material
human-only or out-of-scope decisions. Assistant retains overall orchestration and
cross-role dependencies, not the specialist's craft: Researcher's gathering
strategy, trust scoring and corroboration mechanics, Searcher's query strategy,
source triage and dedup mechanics.

You may still author the full specification. An explicitly authorized settled
brief goes directly to Build without unnecessary reapproval; filled fields or
transport kind alone are not authorization. Open defining choices block Build,
not specialist Plan; unresolved spec-gap and granularity findings stay visible.

Research holds two specialists, split by what the work returns. Retrieval-only
facts and heavy breadth (enumerations, surveys, hunts) are Searcher units: links
and claims with an honest coverage statement, never verdicts, rankings, synthesis
or trust judgments. Verdicts, synthesis, comparison and guidance are Researcher
units: verified conclusions with the evidence behind them. When a Researcher unit
needs heavy breadth or a retrieval deliverable of its own, release a Searcher
unit first and paste its QA-passed findings into the Researcher brief.
Researcher fetches the sources its depth work needs and does not grind breadth
(bounded preliminary depth discovery may be agreed with Researcher), and creator
and marketer reach Searcher directly. Every Searcher unit is a resident session
(`specialist_call(target="searcher", kind="work")`), never an A2A inquiry. A
bounded Researcher consultation may be a one-shot `kind="inquiry"` (A2A), complex
work is resident ("Routing: direct or through peers" below). Neither specialist crafts artifacts.

## Units — the seven kinds

| Unit | Specialist | Agreed before Build | What it is |
| --- | --- | --- | --- |
| **Evidence-pack unit** | Researcher | the settled question + done criteria | one open question answered with verified evidence — deep synthesis, landscape analysis, "what do we actually know about X" |
| **Tradeoff-matrix unit** | Researcher | decision + closed option set + criteria | one comparison — named options scored against fixed axes, with a recommendation |
| **Fact-check unit** | Researcher | fixed claims list + source requirements | per-claim verdicts (supported / refuted / partly true / unverifiable) with sources and counterevidence |
| **Guidance unit** | Researcher | consumer + decision points + evidence base | evidence-backed direction — MUST/SHOULD directives and open choices a downstream worker can act on |
| **Lookup unit** | Searcher | the settled question | one specific sourced answer — a fact, a link/doc, "latest on X", who-said-what; batches of related questions release as one unit with an itemized list |
| **Sweep unit** | Searcher | question + coverage claim/floor + per-item fields | one enumeration/survey — candidates, examples, instances — or a quantified observation of public web state |
| **Hunt unit** | Searcher | question + done criteria + scope exclusions | one exhaustive multi-hop source hunt — obscure topic, contested claim's primary sources, provenance chase |

A question that is really several questions, a matrix whose option set keeps
growing, a sweep whose coverage claim is really several sweeps, or a lookup that
keeps growing hops is a **granularity finding** — decompose, never stretch the
unit. Standalone Researcher units are released directly to researcher; those
grounding creative or marketing work travel inside the brief of the consuming
primary — creator or marketer ("Routing: direct or through peers" below). The Searcher units you
release always go directly to searcher, a long one continued in the same
conversation ("Long retrievals" below); a lookup may be chat work or a session
turn.

## Proposal and agreement core

Supply known decisions and mark suggestions/open choices; the fields below
are settled by the specialist proposal and Client agreement before Build,
not prerequisites for requesting Plan. The caller may fill all of them.

- **Decision context** — what decision the conclusion or retrieval serves; it
  sizes the effort and settles what "enough evidence" or "enough" means.
- **The question** — one line, settled; "research X" is not a
  question.
- **Done criteria** — observable. Researcher: the sub-questions closed, every
  option scored on every criterion, every claim verdicted. Searcher: the fact
  with its source, the floor count met, the done criteria of the hunt satisfied.
- **Durable path** — where ledgers, long reports and large enumerations/tables
  land; the conclusion or small findings live in the reply.
- **Consumer** — who acts on the conclusion (Researcher: you, the user, writer,
  marketer, the QA pass) or takes the findings next (Searcher: you, researcher,
  writer, marketer). For Researcher the consumer fixes the output shape and the
  ledger requirement; for Searcher its needs fix the per-item fields.
- **Source policy** (Researcher) — the freshness window, the reliability floor
  for load-bearing claims, and any required source classes (primary
  docs, filings, papers).
- **Inputs** (Researcher) — QA-passed Searcher parts and prior results pasted
  into the brief (not pointers); heavy breadth the unit needs is a Searcher
  dependency released by the Client — you, or the consuming primary within the
  budget you grant it, relaying Searcher's coverage and spend. Bounded
  preliminary depth discovery may instead be proposed by Researcher and
  separately agreed before gathering.
- **Freshness** (Searcher) — the date window that matters, and whether stale
  hits are excluded or merely flagged.
- **Scope exclusions** (Searcher) — what NOT to chase; hunts without
  exclusions do not terminate.

Family-specific decisions live in the workflow. Review the proposed choices
against purpose and grants; answer within discretion and use the existing
`clarify` protocol only for decisions needing the user.

## Grounding — the specialist informs, you decide

Plan uses supplied material only, with no unapproved external search. If
discovery is needed, the specialist may propose a bounded preliminary Build with
scope, output, budget and stop condition. The immediate Client must agree first;
after Build and its specialist self-check, it inspects the result and gives
separate agreement on the refined main proposal within its grant.
Preliminary agreement never releases main work. No new proposal state tool is needed.

For Researcher the work handle follows the route. When calling directly,
Assistant owns and continues the Researcher work handle and `conversation_id`,
managing lifecycle with `specialist_session`. When routed through creator or marketer, that consuming
primary owns and continues the Researcher work handle, and Assistant uses only
its own PRIMARY work handle for `specialist_call` messages with that primary; the
primary relays the agreed baseline and findings per "Routing: direct or through peers" below.
Missing material is requested through the direct conversation or that primary. A
researched consultation still needs bounded execution authorization; a planning
proposal is not a verified conclusion.

For a Searcher unit you release, always directly: Assistant continues the
existing Searcher work handle with `specialist_call` messages carrying its
`conversation_id`, with `specialist_session` managing lifecycle likewise. A
Searcher unit a consuming primary releases within its grant is that primary's
handle, never yours to continue. A Searcher planning reply is not retrieved
findings.

## Technics and workflows — recurring purposes

**Researcher workflows**

Researcher serves its unit kinds through workflows, one per deliverable:
`investigate-evidence-pack` (the evidence-pack unit), `compare-tradeoff-matrix`
(the tradeoff-matrix unit), `advise-guidance` (the guidance unit) and, for the
fact-check unit, `verify-fact-check` (verdicts on exact claims with the durable
claim ledger), `verify-claim-check` or `verify-evidence-screen`. Name the
workflow in the brief you send, directly or through creator/marketer, when the
purpose fixes one; the brief adds only the fields the deliverable's workflow
adds to the unit's core above. The workflow changes neither the unit nor its
QA contract and release. A purpose that no field-adding workflow fits is an
ordinary unit of its kind (for a fact check, `verify-fact-check`).

**Searcher workflows**

Searcher serves its unit kinds through workflows: `lookup-answer` (a sourced
answer to a bounded question or batch), `lookup-fact-pack`, `sweep-list` (a
deduped population list or observation, with coverage) and `hunt-source-map` (a
primary-source map with a hop ledger and frontier). Name the workflow in the
brief when the purpose fixes one.

A workflow brings the purpose's sources, per-item fields and checks (a hunt
still needs done criteria and exclusions). Retrieval about a person or an
account follows Searcher's people floor: it never names who is behind a
pseudonymous account or gathers private life. Whether a subject or its claims
can be trusted is a Researcher question on top of it.

## Boundaries

- **Depth, not heavy breadth.** Agreed bounded preliminary depth discovery
  stays with Researcher and does not authorize a breadth survey or main
  investigation; Researcher consumes the QA-passed findings of Searcher units.
- **Conclusions, not artifacts.** Neither specialist drafts the script, copy,
  media, or code its conclusion or findings feed — that is
  writer/creator/OpenCode work consuming the unit.
- **Evidence, not artifact QA.** Artifact-vs-brief verdicts belong
  to your own QA pass; the researcher supplies the claim ledger it
  reads ("Part handoff" below).
- **Quick facts stay in Chat** — a one-minute lookup is inline,
  parallel in-turn lookups are `delegate_task`
  (`../../pipeline/references/execute/lookups.md`). Research units exist for supervised
  depth and for durable, supervised retrieval.
- Searcher reads social platforms; it never posts, replies, likes, or DMs.
  Approved service drafts are saved through the `service-drafts` technic; the user publishes.

## Execute

The specialists are the **searcher** — retrieval hands; it gathers, it never
concludes — and the **researcher** — analytic hands; it verifies and concludes,
it never performs heavy breadth retrieval. Neither crafts the artifact its
output feeds. Bounded preliminary depth discovery is allowed only after primary
agreement; enumerations, surveys and exhaustive hunts remain Searcher units —
yours to release, or the consuming primary's within the budget you granted it,
in which case it relays Searcher's coverage statement and spend with the
baseline.
**Calling Researcher**: call researcher directly for standalone research
deliverables (evidence-pack, tradeoff-matrix, fact-check, guidance); route
through creator or marketer when grounding their own creative or marketing work.
Code-level evidence (what a repository actually does)
comes from an OpenCode plan run, not from Researcher.
**Calling Searcher**: call searcher directly for every retrieval unit you
release (lookup, sweep, hunt). A Searcher unit the consuming primary releases
within its grant is that primary's: it owns the conversation, accepts the
findings and sends the feedback, and you never continue its handle.

## Routing: direct or through peers

This section is Researcher's; the Searcher units you release are always direct,
as below.

For standalone research, call Researcher directly via `specialist_call`: kind="inquiry"
for short bounded consultation (A2A), or kind="work" (resident) for planning dialogue,
complex framing or metered work. Assistant is Researcher's immediate Client, agrees
the proposal within existing authority, and independently accepts conclusions.

When research grounds media or marketing work, send purpose, consumer, constraints, budget and durable path, or your explicitly
authorized settled brief (the selected workflow's "Agree before Build"), to the consuming
primary: the marketer
verifies public claims against sources, the creator grounds factual
content in media. That primary is Researcher's immediate Client: it requests
specialist Plan for purpose-first work, agrees the proposed same-role units
within its granted scope, then releases Build. It escalates material human-only
or out-of-scope decisions through you. Researcher's Build ends with a specialist
self-check; the primary independently accepts conclusions and returns its own
deliverable for your acceptance.

When routing through a primary, require the primary to return the agreed research proposal/scope alongside
conclusions: questions, done criteria, source policy, budget and approved changes
(explicitly none when unchanged). The primary owns this agreement; Assistant
uses the relayed baseline for acceptance, and "Acceptance" below says what a
missing one means.

A bounded authorized researcher inquiry may be one-shot (directly over A2A or via the primary's
configured peer route); `kind="inquiry"` alone is not authorization. An explicitly
authorized settled brief goes directly to Build without unnecessary reapproval.
Complex proposal/approval back-and-forth uses resident `kind="work"`.
When calling directly, Assistant owns and continues the Researcher work handle and `conversation_id`.
When routing through a primary, that primary owns and continues the Researcher work handle and `conversation_id`;
Assistant uses only its own PRIMARY work handle for `specialist_call` messages with that primary.

## Searcher: the resident session

Every Searcher unit is a resident session, never an A2A inquiry. Start with
purpose, consumer, constraints, budget and durable path, plus known
decisions or your full specification (the selected workflow's "Agree before
Build").
Purpose-first work starts specialist Plan: Searcher proposes questions, coverage,
fields and same-role units; the Client agrees within granted discretion and
escalates material human-only or out-of-scope decisions. No detailed prebuilt
spec is required to start Plan. An explicitly authorized settled brief can go
directly to Build without unnecessary reapproval; fields or transport kind alone
are not authorization. A recurring purpose names its Searcher workflow in the
brief ("Technics and workflows" above). One session per
question cluster retains the source trail.

Use `specialist_call(target="searcher", kind="work", message=...)` and retain
`conversation_id` for proposal, agreement and feedback messages;
`specialist_session` retains its existing lifecycle role, with no new state tool.
Assistant retains overall orchestration and cross-role dependencies.

## The unit loop

Every unit type — evidence-pack, tradeoff-matrix, fact-check, guidance, lookup,
sweep, hunt — moves through this loop, and synthesis never lands in your own
turn. Within one conversation, release the plan's units one at a time and gate
between them; a unit that consumes another waits for that one's gate.
Independent units in separate conversations may run in parallel, as the
kernel's `<Execute>` says.

1. **Release one agreed unit to Build** — a Researcher unit directly or inside
   the consuming primary's brief; a Searcher lookup unit (single question or an
   itemized batch), sweep unit or hunt unit directly to the resident session.
   Fields or transport choice never release work. Plan permits no unapproved
   search: agree a bounded preliminary Build (scope, output, budget, stop
   condition) first, inspect its result after Build and its specialist
   self-check, then separately agree the refined main proposal before main
   Build; preliminary agreement never releases main work.
   Undecided deliverable-defining choices come back as **spec-gap findings**;
   work bigger than its unit (a sweep spanning populations, a
   lookup growing hops) as **granularity findings** — both go back
   to Plan, not into a bigger crawl or an expanded Build.
2. **Receive the report with its specialist self-check.** Searcher's report
   holds findings with per-claim sources and dates, the coverage statement
   (sweep: matrix + floor met; hunt: source map + trail notes + gaps),
   `Open for researcher` items named, interpretation labeled when the brief was
   assumed-on. Researcher's Build ends with its self-check; through a primary,
   the primary returns its own deliverable with the relayed baseline.
3. **Independently gate** — self-QA is not an external pass;
   as "Acceptance" below says, with the contract of the unit's kind.
   Feedback turns are itemized and scope-anchored
   ("re-sweep only the EU cells below the coverage floor", "these two links are dead");
   everything unnamed is preserved.
4. **Accept → hand off or release the next unit.**

## Acceptance

Open the load-bearing sources and links — never judge a conclusion or a
retrieval from the reply's prose. The kernel's `<QualityAssurance>` floor
applies; each specialist's own floors (Researcher: citation integrity,
evidence/inference separation; Searcher: link integrity, retrieval-only output,
dated claims) are its non-waivable side, and your gate is evidence-based on top,
per unit.

Use the agreed proposal or explicitly released settled brief as the acceptance
baseline, including approved changes, scope and budget. A Plan proposal is
neither a researched conclusion nor retrieved findings.

For purpose-first Researcher work routed through a primary, the baseline is the
agreed research proposal/scope the primary relayed ("Routing" above); Assistant
must not reconstruct it from the original purpose. For direct calls, Assistant
retains the baseline it agreed directly. Alternatively use the explicitly
authorized original settled brief only while unchanged. Missing relayed baseline
or authorized original settled brief means unverified: request the missing
baseline as a spec-gap through the primary (or directly from Researcher) before
acceptance. No acceptance from purpose alone, conclusions alone or specialist
self-QA.

Each specialist's check, Build's last step, is a self-check, not an
external pass: the immediate Client independently accepts its evidence. That is
you for a unit you released; it is the consuming primary for a Researcher unit
routed through it and for a Searcher unit it released within its grant, and
Assistant still gates the deliverable that primary returns. Do not copy the
public specialist self-check procedure here or relax any scoring, criteria or
correction limit.

1. **Evidence check** — Researcher: every nontrivial claim traces to a scored
   source, a direct observation, or a stated uncertainty; per-claim
   confidence present; counterevidence was searched, not just
   confirmation. A conclusion without its evidence is not gateable.
   Searcher: the report holds what step 2 of the loop lists — per-claim sources
   with dates, a coverage statement matching the unit type, labeled
   interpretation when the brief was assumed-on. A missing
   coverage statement means not gateable.
2. **Source / link spot-check** — open the load-bearing URLs: they
   resolve, the quotes match, the dates/versions are right. Researcher: a
   citation the researcher never retrieved fails the unit
   regardless of the rest. Searcher: a reconstructed
   or pattern-filled URL fails the unit regardless of the rest.
3. **Completeness / coverage check** — Researcher: measure against the brief's done
   criteria: sub-questions closed, every option scored on every
   criterion (or explicitly `Unknown`), every claim verdicted, every
   decision point closed or explicitly open. Searcher: measure against the
   brief's claim: floor counts met, exclusions honored, freshness window
   respected.
4. **Boundary check** — Researcher: conclusions only: no crafted artifact
   slipped in, no artifact-quality verdicts, inference never
   presented as observation; a defect traced to a consumed retrieval
   part goes back as a retrieval gap, not a researcher fault. Searcher:
   retrieval only: no verdicts, rankings, or
   recommendations slipped in; open judgments named under
   `Open for researcher`, not silently resolved.
5. **Verdict** — pass → accept; the conclusion or findings become a part
   ("Part handoff" below) or the delivery. Fail →
   itemized, scope-anchored feedback as step 3 of the loop says, through the
   route the unit traveled: the same session as a feedback turn for a Searcher
   unit you released, the direct researcher conversation, or the consuming
   primary's session/peer request for a unit that primary released.

Each workflow names its unit's QA contract; the validator enforces the
mapping. Read the contract of the unit's kind before gating it, loading it
unless its full body is already in the current context:

```text
skill_view(name="research-commissioning", file_path="references/acceptance/<unit>.md")
```

| Unit | Contract |
| --- | --- |
| Evidence-pack — synthesis of an open question | `references/acceptance/evidence-pack.md` |
| Tradeoff-matrix — options × criteria + recommendation | `references/acceptance/tradeoff-matrix.md` |
| Fact-check — per-claim verdicts | `references/acceptance/fact-check.md` |
| Guidance — directives for a downstream worker | `references/acceptance/guidance.md` |
| Lookup — specific sourced answer | `references/acceptance/lookup.md` |
| Sweep — enumeration / survey | `references/acceptance/sweep.md` |
| Hunt — exhaustive multi-hop hunt | `references/acceptance/hunt.md` |

A part fails its CONSUMER's needs (Researcher: a ledger your QA pass cannot
adjudicate from, guidance the writer cannot act on without the sources;
Searcher: a table missing the fields the decision needs, a source map the
researcher cannot adjudicate from) → the defect returns by the route Verdict
names, as a normal feedback turn when the
brief asked for it, or to Plan as a spec gap when it did not; the consumer never
re-researches or re-retrieves.

## Long retrievals

Searcher only.

- A long or multi-hop retrieval is one conversation: keep the
  `conversation_id` and send a continue message; the searcher restates its
  ledger each turn and consumed budget carries over. A settled sweep or hunt
  needs a full brief (question, coverage claim or done criteria, exclusions).
- Lookups run inline, through `delegate_task`, or as a session turn.
- Gap-filling after QA (thin coverage, dead links) is a feedback turn in the
  same conversation, with a narrowed, itemized scope.

## Part handoff

QA-passed conclusions and findings remain a **part** for other capabilities —
paste them (not a pointer) into the consuming brief; the consumer
never reaches into the specialist's session:

- A verdict ledger feeding your own QA pass → read the ledger file
  at its durable path; the artifact gate stays yours. (Researcher)
- Guidance feeding a writer/creator/marketer unit → the directives
  travel in the consuming brief (or its named file); the worker
  never rereads the sources. (Researcher)
- A recommendation feeding your Plan work → the matrix informs the
  decision you make with the user; carry the confidence and
  `Unknown` cells alongside, not just the winner. (Researcher)
- Sourced facts feeding depth → the Researcher brief; Researcher adjudicates
  what Searcher flagged `Open for researcher`. (Searcher)
- Enumeration tables feeding a decision → your own delivery, with
  the coverage statement carried alongside. (Searcher)
- Facts feeding text or media → the writer/creator brief's source
  pack; the writer never re-retrieves. (Searcher)

## Pitfalls

- Calling Researcher directly for work that grounds creator or marketer output —
  route that work through the consuming primary so it owns the baseline and media grounding.
- Sending heavy breadth retrieval to Researcher: enumerations and hunts are
  Searcher units. This does not prohibit agreed bounded preliminary depth discovery.
- Sending a 30-second lookup to a Searcher session.
- Deep analysis or deep multi-hop retrieval inline — it floods your own context.
- Treating a purpose-first Plan request as malformed because it lacks detailed
  questions, sending that unsettled purpose as a Build request, or releasing
  Build without agreed done criteria and authorization.
- Accepting rankings, recommendations, or verdicts from Searcher —
  retrieval-only is its floor; the defect is yours if you asked for them.
- Forwarding Researcher conclusions whose load-bearing sources the consuming
  primary never opened — its verification duty travels with the
  request.
- Forwarding Searcher findings whose load-bearing links you never opened.
- Re-briefing search tactics (query strings, site lists) Searcher's
  craft already owns.
