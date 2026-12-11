---
name: execute-research
description: "Execute research: release retrieval and depth units, supervise Searcher sessions and Researcher Build directly or through the consuming primary. Accept findings and conclusions independently."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["execute", "research"]
---

<ReadBeforeWork>

Re-evaluate the entry when the request, mode or domain changes, including within a turn.
Reuse full-body instructions only while present in the current context, not a past load or summary.
When the kernel body is missing, load:

```text
skill_view(name="assistant-pipeline")
```

These dependencies also apply to direct entry. Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../pipeline/SKILL.md`.
Recover this entry and its own references from ${HERMES_SKILL_DIR} likewise.
Follow next_offset until the whole required document is available; do not invent alternate paths or ranges to evade dedup.
If the required instructions remain missing, stop the affected action and report it, never infer a pass.
Read only applicable detail references below.

</ReadBeforeWork>

# Research — execute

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
authorized settled brief (`../plan/references`), to the consuming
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
decisions or your full specification (`../plan/references`).
Purpose-first work starts specialist Plan: Searcher proposes questions, coverage,
fields and same-role units; the Client agrees within granted discretion and
escalates material human-only or out-of-scope decisions. No detailed prebuilt
spec is required to start Plan. An explicitly authorized settled brief can go
directly to Build without unnecessary reapproval; fields or transport kind alone
are not authorization. A recurring purpose names its Searcher workflow in the
brief (`../plan/SKILL.md` "Technics and workflows"). One session per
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

Read the contract of the unit's kind before gating it:

| Unit | Contract |
| --- | --- |
| Evidence-pack — synthesis of an open question | `references/evidence-pack.md` |
| Tradeoff-matrix — options × criteria + recommendation | `references/tradeoff-matrix.md` |
| Fact-check — per-claim verdicts | `references/fact-check.md` |
| Guidance — directives for a downstream worker | `references/guidance.md` |
| Lookup — specific sourced answer | `references/lookup.md` |
| Sweep — enumeration / survey | `references/sweep.md` |
| Hunt — exhaustive multi-hop hunt | `references/hunt.md` |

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
