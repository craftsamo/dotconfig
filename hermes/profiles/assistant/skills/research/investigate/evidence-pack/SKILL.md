---
name: investigate-evidence-pack
description: "Investigate evidence-pack: one open question answered with verified evidence (deep synthesis, landscape analysis), commissioned from Researcher and accepted against the evidence-pack contract. Not a list, a comparison or a claim check."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["investigate", "evidence-pack", "research"]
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

# Investigate: evidence pack

One open question answered with verified evidence. Researcher serves it through
its `investigate-evidence-pack` workflow, which the brief names when the
purpose fixes it: Researcher unit `evidence-pack` · QA `evidence-pack`. Every
evidence pack job also requires the `research-commissioning` technic: load
`skill_view(name="research-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/research-commissioning/SKILL.md`). It
holds what every research job shares; this workflow holds what an evidence
pack adds, in Plan and in Execute.

Deep synthesis: one open question answered with verified evidence —
landscape analysis, "what do we actually know about X", the default
depth unit. The researcher owns gathering strategy, trust scoring,
corroboration, and counterevidence mechanics; its Plan proposes the question
and closure criteria for Client agreement against your purpose.

Researcher unit `evidence-pack` · QA `evidence-pack` · units: one
question per unit; synthesis whose framing may
move with the user stays resident on purpose.

## Agree before Build

These are proposal choices, not required inputs for a purpose-first Plan.
The caller may author them fully; otherwise Researcher proposes them directly or through
the consuming primary. Follow the technic's agreement and preliminary Build
gates (`../../../technic/research-commissioning/SKILL.md` "Proposal and
agreement core" and "Grounding — the specialist informs, you decide"); retain
same-role unit boundaries.

- **The question** — one line, settled; sub-questions itemized when
  the user has them. "Research X" or "look into X" is not a
  Build question; with purpose and consumer it starts Plan, not draft synthesis.
- **Decision context** — what the caller will decide or do with the
  answer; it sizes depth and settles which sub-questions are
  load-bearing.
- **Done criteria** — which sub-questions must close, and what an
  honest "we don't know" looks like for the rest.
- **Source policy** — freshness window, reliability floor for
  load-bearing claims, required source classes (primary docs,
  papers, filings) when the domain demands them.
- **Effort bound** — stakes-sized: a planning input is hours, not
  an exhaustive survey; say which.
- **Inputs** — QA-passed Searcher parts and prior results pasted into
  the brief; heavy breadth gaps found mid-unit come back as a Searcher dependency
  request. Bounded preliminary depth discovery may be proposed separately, but
  gathering waits for primary agreement and never releases the main question.
- **Durable path** — long reports and source tables land in a file;
  the conclusion and key findings live in the reply.

## Defaults

- Output keeps the categories: Summary / Sources / Observations /
  Corroboration / Uncertainty / Implications — with per-claim
  confidence; the conclusion leads, the evidence follows.
- Single-source claims are marked single-source; counterevidence is
  searched, not just confirmation.
- The researcher informs the caller's decision without taking it
  over — implications, not directives (directives are a guidance
  unit).

## Red flags

- The question wants a list ("all providers that…") — release a
  sweep unit first and feed the QA-passed table in as a part.
- The question wants a winner between named options — a
  tradeoff-matrix unit, not a pack.
- Specific claims to verify are hiding in the brief — split them
  into a fact-check unit; verdicts have their own contract.
- Several questions under one umbrella ("X, and also how it affects
  Y and Z") — granularity finding; one question per unit.
