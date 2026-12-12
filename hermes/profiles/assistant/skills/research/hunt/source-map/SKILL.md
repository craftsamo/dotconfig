---
name: hunt-source-map
description: "Hunt source-map: a primary-source map with a hop ledger and frontier for an obscure topic, a contested claim or a provenance chase, commissioned from Searcher against the hunt contract. Maps sources, never decides."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["hunt", "source-map", "research"]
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

# Hunt: source map

A primary-source map with a hop ledger and frontier. Searcher serves it through
its `hunt-source-map` workflow, which the brief names when the purpose fixes
it: Searcher unit `hunt` · QA `hunt`. Every hunt source map job also requires
the `research-commissioning` technic: load
`skill_view(name="research-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/research-commissioning/SKILL.md`). It
holds what every research job shares; this workflow holds what a hunt source
map adds, in Plan and in Execute.

An exhaustive multi-hop source hunt: an obscure topic, the primary
sources behind a contested claim, a provenance chase ("who said it
first, where"). The searcher owns the frontier/ledger mechanics and
hop strategy; its Plan proposes what the hunt must establish and its stop
conditions for Client agreement against your purpose and budget.

Searcher unit `hunt` · QA `hunt` · units: one hunt per unit, run as one
resident conversation the Client continues until the stop condition or the
budget.

## Agree before Build

These are proposal choices, not required inputs for a purpose-first Plan.
The caller may author them fully; otherwise Searcher proposes them for Client
agreement. Follow the technic's agreement and preliminary Build gates
(`../../../technic/research-commissioning/SKILL.md` "Proposal and agreement
core" and "Grounding — the specialist informs, you decide"); retain same-role
unit boundaries.

- **The question** — what the source map must establish, one line;
  "everything about X" is not a hunt, it is an unbounded graph.
- **Done criteria** — the observable stop: the primary source
  located, the claim traced to its origin, every named sub-area
  covered to saturation.
- **Scope exclusions** — hops NOT to take (languages, date ranges,
  derivative coverage, adjacent topics); a hunt without exclusions
  does not terminate.
- **Primary-source requirement** — whether secondary coverage
  satisfies the question or only primary/original sources count;
  the source map marks each hit either way.
- **Budget** — a turn or time budget for the session unit; exhausting
  the budget with gaps named is a valid outcome, grinding past it is not.

## Defaults

- Saturation is the stop: frontiers that stop yielding new leads
  close; the result is a source map + trail notes + named gaps, and
  honest gaps beat padded coverage.
- Contested claims return the conflicting sources side by side,
  each dated and marked primary/secondary — adjudication is the
  researcher's, and the hunt brief should say who consumes the map.
- A hunt is a session: a turn that ends before saturation hands back its
  ledger and gaps, and you continue in the same conversation.

## Red flags

- Done criteria missing: specialist Plan proposes a bounded stop condition;
  Build release without agreement is a spec-gap finding.
- The hunt is really a verdict ("find out whether X is true") —
  release a fact-check unit on what the hunt finds; the hunt maps
  sources, it does not decide.
- Analysis smuggled into the map ("and summarize the debate") —
  release an evidence-pack unit consuming the map as a part.
- A hunt released to fill a sweep's thin coverage — that is a
  narrowed gap-fill sweep, not an escalation to hunt.
