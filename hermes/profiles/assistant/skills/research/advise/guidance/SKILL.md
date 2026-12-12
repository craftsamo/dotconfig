---
name: advise-guidance
description: "Advise guidance: evidence-backed MUST/SHOULD directives and open choices a downstream worker can act on, commissioned from Researcher and accepted against the guidance contract. Not the artifact the directives feed."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["advise", "guidance", "research"]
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

# Advise: guidance

Evidence-backed direction — MUST/SHOULD directives and open choices a
downstream worker can act on. Researcher serves it through its
`advise-guidance` workflow, which the brief names when the purpose fixes it:
Researcher unit `guidance` · QA `guidance`. Every guidance job also requires
the `research-commissioning` technic: load
`skill_view(name="research-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/research-commissioning/SKILL.md`). It
holds what every research job shares; this workflow holds what guidance adds,
in Plan and in Execute.

Evidence-backed direction for a downstream worker: design
principles, constraints, dos/don'ts, selection rules — derived from
sources and prior results, not the crafted artifact itself. The
researcher owns converting evidence into checkable directives; you supply the
consumer and purpose, and its Plan proposes decision points for Client agreement.

Researcher unit `guidance` · QA `guidance` · units: one consumer's
decision surface per unit; guidance shapes
work you are about to release, so it stays in the loop.

## Agree before Build

These are proposal choices, not required inputs for a purpose-first Plan.
The caller may author them fully; otherwise Researcher proposes them directly or through
the consuming primary. Follow the technic's agreement and preliminary Build
gates (`../../../technic/research-commissioning/SKILL.md` "Proposal and
agreement core" and "Grounding — the specialist informs, you decide"); retain
same-role unit boundaries.

- **The consumer** — who acts on this (writer, creator, marketer,
  OpenCode, the user) and what they will produce; an unnamed
  consumer changes what to research and is a spec-gap finding.
- **The decision points** — which choices the guidance must close
  ("hook length, thumbnail composition, and posting cadence" — not
  "how to do YouTube well").
- **The evidence base** — the QA-passed parts, parent results, and
  source classes the directives must derive from; examples to mine
  are named, not discovered.
- **Directive form** — MUST (evidence-strong constraints) / SHOULD
  (recommendations with reasoning) / open choices left to the
  consumer; say when the consumer may deviate.
- **Done criteria** — a stranger could act on the directives
  without reading the sources; every named decision point is
  closed or explicitly left open.
- **Durable path** — guidance feeding a later release lands in a
  file the consuming brief can carry; the reply names it.

## Defaults

- Directives are checkable parameters, not adjectives — "hook
  within 2s", never "start strong".
- Every MUST/SHOULD traces to scored evidence or a named parent
  result; taste without a trace is dropped or labeled opinion.
- Open choices are explicit, with options where useful — silence is
  not a decision.

## Red flags

- The brief wants the artifact too ("guidelines, and draft the
  first script") — split: guidance here, the draft is a separately
  commissioned unit through Writer's script workflow, consuming it.
- Decision points undecided: specialist Plan proposes them from consumer and
  purpose. Releasing Build while they remain open is a spec-gap finding.
- The evidence base is "whatever you find": heavy breadth is a Searcher
  dependency. Bounded preliminary depth discovery needs primary agreement and
  a separate main proposal; guidance derives from the agreed evidence base.
- Guidance meant to overrule a QA contract or a worker's floors —
  contracts and floors are not researchable opinions.
