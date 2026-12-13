---
name: lookup-fact-pack
description: "Lookup fact-pack: first-party facts or verbatim quotes on a settled item list, commissioned from Searcher as an itemized lookup and accepted against the lookup contract. Retrieval only, no verdicts."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["lookup", "fact-pack", "research"]
---

<ReadBeforeWork>

Re-evaluate the workflow when the request, mode or deliverable changes, including within a turn.
Reuse full-body instructions only while present in the current context, not a past load or summary.
When the kernel body is missing, load:

```text
skill_view(name="assistant-pipeline")
```

These dependencies also apply to direct entry. Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md`.
Recover this workflow and its own references from ${HERMES_SKILL_DIR} likewise.
Follow next_offset until the whole required document is available; do not invent alternate paths or ranges to evade dedup.
If the required instructions remain missing, stop the affected action and report it, never infer a pass.

</ReadBeforeWork>

# Lookup: fact pack

First-party facts or verbatim quotes on a settled item list. Searcher serves it
through its `lookup-fact-pack` workflow, which the brief names when the purpose
fixes it: Searcher unit `lookup` · QA `lookup`. Every lookup fact pack job also
requires the `research-commissioning` technic: load
`skill_view(name="research-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/research-commissioning/SKILL.md`). It
holds what every research job shares; this workflow holds what a lookup fact
pack adds, in Plan and in Execute.

A specific sourced answer: a fact, a link or document, "latest on
X", who-said-what. The searcher owns query strategy and source
triage; its Plan proposes the question and answered-means criteria for Client
agreement against your purpose.

Searcher unit `lookup` · QA `lookup` · units: one settled question
per unit; a batch of related questions releases as one unit with an
itemized list. Chat work or a session turn.

## Agree before Build

These are proposal choices, not required inputs for a purpose-first Plan.
The caller may author them fully; otherwise Searcher proposes them for Client
agreement. Follow the technic's agreement and preliminary Build gates
(`../../../technic/research-commissioning/SKILL.md` "Proposal and agreement
core" and "Grounding — the specialist informs, you decide"); retain same-role
unit boundaries.

- **The question** — one line per item; a lookup that cannot be
  stated in one line is not a lookup (route to the `sweep-list` or
  `hunt-source-map` workflow, or fix the question first).
- **Answered means** — the fact with a resolving source, the
  document itself, the dated statement — observable, so the turn
  can end.
- **Freshness** — "latest" needs a window; version- and
  price-shaped answers need the as-of date carried.
- **Source preference** — official/primary first by default; name
  it when only a specific source class settles the question
  (vendor docs, the paper, the author's own statement).
- **Language / region** — when it changes the result (pricing,
  availability, ja/en docs).

## Defaults

- A one-minute single fact is Chat-inline; a handful of parallel
  items for a waiting user is `delegate_task`
  (`../../../pipeline/references/execute/lookups.md`). Release a lookup unit only when the
  answers must be durable, batched, or feed a supervised session.
- An explicitly authorized bounded lookup may proceed with a labeled harmless
  interpretation. Ambiguity changing scope or strategy needs Plan agreement;
  cheap retrieval, filled fields and transport kind are not authorization.
- Conflicting sources come back side by side, dated — deciding
  between them is yours or the researcher's, and that is not a
  defect of the lookup.

## Red flags

- "Research X" with purpose and consumer starts specialist Plan to propose a
  question; without usable purpose ask for it, never search without agreement.
- The lookup actually wants a verdict, ranking, or comparison —
  release a fact-check or tradeoff-matrix unit, however small it looks.
- Answer-by-answer follow-ups growing hops mid-unit — a provenance
  chase is a hunt unit (granularity finding), not lookup N+1.
- A question whose answer you would not accept without analysis —
  the unit is mis-typed, not underperformed.

## Add to the unit's core

| Workflow | Unit | Add to the unit's core |
| --- | --- | --- |
| `lookup-fact-pack` — first-party facts or verbatim quotes on a settled item list | lookup (itemized) | the item list; fields beyond the defaults; what counts as primary; language; cap |
