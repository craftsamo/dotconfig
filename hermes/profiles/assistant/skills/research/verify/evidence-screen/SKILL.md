---
name: verify-evidence-screen
description: "Verify evidence-screen: place each listed item in one of the client's statuses from evidence already saved, with per-criterion evidence; commissioned from Researcher and accepted against the fact-check contract."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["verify", "evidence-screen", "research"]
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

# Verify: evidence screen

Each listed item placed in one of the client's statuses from evidence already
saved, with per-criterion evidence. Researcher serves it through its
`verify-evidence-screen` workflow, which the brief names when the purpose fixes
it: Researcher unit `fact-check` · QA `fact-check`. Every evidence screen job
also requires the `research-commissioning` technic: load
`skill_view(name="research-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/research-commissioning/SKILL.md`). It
holds what every research job shares; this workflow holds what an evidence
screen adds, in Plan and in Execute.

Verification: a fixed list of external claims, cited sources, or
current specifications, each returned with a verdict (supported /
refuted / partly true / unverifiable), sources, and counterevidence.
The researcher owns origin tracing, corroboration, and verdict
craft; its Plan proposes exact claims and source requirements for Client
agreement against your purpose and supplied material.

Researcher unit `fact-check` · QA `fact-check` · units: one fixed
claims list per unit, released directly or inside the consuming primary's brief
once every decision below is agreed for Build
(`../../../technic/research-commissioning/SKILL.md` "Routing: direct or through peers").

## Agree before Build

These are proposal choices, not required inputs for a purpose-first Plan.
The caller may author them fully; otherwise Researcher proposes them directly or through
the consuming primary. Follow the technic's agreement and preliminary Build
gates (`../../../technic/research-commissioning/SKILL.md` "Proposal and
agreement core" and "Grounding — the specialist informs, you decide"); retain
same-role unit boundaries.

- **The claims list** — fixed and itemized. Each claim verbatim
  when it comes from a text or artifact; "check this article" is
  not a list. Either author it here or let specialist Plan extract exact claims
  from the supplied artifact for agreement. External extraction needs a bounded
  preliminary Build agreement, then separate agreement on the main claims list.
- **Source requirements** — what settles a verdict: a primary
  source directly, or ≥2 independent A/B sources; per-claim when
  stakes differ ("the pricing claims need the vendor page as of
  this month").
- **Freshness** — the as-of date verdicts must hold for;
  specifications and prices drift.
- **Consumer** — who reads the verdicts: your QA pass consuming a
  ledger, the user, or a downstream worker; a QA consumer makes the
  ledger file mandatory.
- **Durable path + ledger filename** — where the complete verdict
  ledger lands (default `claim-ledger.md`) when a consumer needs
  it; the reply carries the verdicts.
- **Scope** — verdicts on the listed claims only; topic context
  beyond them is a separate evidence-pack unit.

## Defaults

- Claims are preserved byte-for-byte with a separate neutral
  restatement; compound claims are split and the split is noted.
- Verdict strength tracks corroboration — a single B-source yes is
  "probably true", not "supported".
- `unverifiable` states what was searched and where the answer
  might live — never a bare shrug.

## Red flags

- The claims list moves during Build ("also check whatever else looks off"):
  return a spec-gap finding to Plan for agreement, never silently add verdicts.
  A session may start Plan without a fixed list.
- The unit wants artifact-quality judgment ("is the video's claim
  section well made?") — artifact-vs-brief verdicts are your own
  QA's; the researcher only transcribes and verifies the claims.
- Verification hiding a survey ("check whether competitors do
  this") — release a sweep unit for the population; verdicts apply to the
  QA-passed findings.
- No source requirements — "verify" without what counts as settled
  produces confident-sounding guesses.

## Add to the unit's core

| Workflow | Unit | Add to the unit's core |
| --- | --- | --- |
| `verify-evidence-screen` — place each listed item in one of the client's statuses from evidence already saved, with per-criterion evidence | fact-check | the ordered item list; the evidence directory; the rubric; the closed status list; the output path and schema; the ledger path |

What a screened item is used for, and which line a writer finally keeps, stay
decisions of the consuming primary and the user.
