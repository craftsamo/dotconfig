---
name: sweep-list
description: "Sweep list: a deduped population list or quantified observation of public web state with its coverage statement, commissioned from Searcher and accepted against the sweep contract. Never ranked or recommended."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["sweep", "list", "research"]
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

# Sweep: list

A deduped population list or observation, with coverage. Searcher serves it
through its `sweep-list` workflow, which the brief names when the purpose fixes
it: Searcher unit `sweep` · QA `sweep`. Every sweep list job also requires the
`research-commissioning` technic: load
`skill_view(name="research-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/research-commissioning/SKILL.md`). It
holds what every research job shares; this workflow holds what a sweep list
adds, in Plan and in Execute.

An enumeration or survey: "collect / enumerate / survey as many as
possible" — candidates, examples, instances — or a quantified
observation of public web state. The searcher owns the coverage
matrix, dedup, and saturation mechanics; its Plan proposes population, coverage
and fields for Client agreement against your purpose and consumer.

Searcher unit `sweep` · QA `sweep` · units: one enumeration per
unit, run as a resident session.

## Agree before Build

These are proposal choices, not required inputs for a purpose-first Plan.
The caller may author them fully; otherwise Searcher proposes them for Client
agreement. Follow the technic's agreement and preliminary Build gates
(`../../../technic/research-commissioning/SKILL.md` "Proposal and agreement
core" and "Grounding — the specialist informs, you decide"); retain same-role
unit boundaries.

- **The population** — one line naming what counts as a member and
  what plainly does not; the boundary cases decide the dedup
  identity ("self-hosted CI runners" — managed services in or
  out?).
- **Coverage claim & floor** — the explicit floor count and the
  claim the result must be measurable against ("≥15 candidates" /
  "all providers with a published ja pricing page").
- **Per-item fields** — fixed by the consumer's needs: each item's
  required fields, each with source URL and date ("name, pricing
  URL, free-tier limit, as-of date").
- **Scope exclusions** — regions, dates, license classes,
  already-known items not to re-enumerate.
- **Freshness window** — how old a source may be before the item is
  flagged or excluded.
- **Durable path** — enumeration tables land in a file; the reply
  carries the coverage statement.

## Defaults

- Every item carries source URL + date even when unnamed in the
  per-item fields — undated enumerations cannot be QA'd.
- Stop at floor + saturation: once the floor is met and new cells
  stop producing members, the sweep ends with an honest coverage
  statement — exhaustiveness beyond the claim is a hunt, not a
  bigger sweep.
- Unknown population size → ground with a lookup unit first
  (`../../../technic/research-commissioning/SKILL.md` Grounding) rather than guessing a floor.

## Red flags

- No floor count or measurable claim: specialist Plan proposes coverage from
  purpose; Build release without settled coverage is a spec-gap finding.
- Per-item fields undecided: specialist Plan proposes them from consumer needs;
  agree before Build rather than retrieve a table that must be rebuilt.
- The sweep wants the items ranked, scored, or recommended —
  that is a Researcher unit consuming the sweep as a part: a
  tradeoff-matrix unit for a comparative selection, a fact-check unit
  for a verdict on each item against a rubric.
- A coverage claim spanning several populations ("all CI tools and
  their plugins and their pricing history") — granularity finding;
  one population per unit.
