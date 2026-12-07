---
name: qa-research
description: "QA research: gate retrieval and depth units. Open sources and links, check evidence, coverage and boundary by unit; never infer coverage or accept unsupported reasoning."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["quality-assurance", "research"]
---

<ReadBeforeWork>

Re-evaluate the entry when the request, mode or domain changes, including within a turn.
Reuse full-body instructions only while present in the current context, not a past load or summary.
When the kernel body is missing, load:

```text
skill_view(name="assistant-pipeline")
```

These dependencies also apply to direct entry. Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../SKILL.md`.
Recover this entry and its own references from ${HERMES_SKILL_DIR} likewise.
Follow next_offset until the whole required document is available; do not invent alternate paths or ranges to evade dedup.
If the required instructions remain missing, stop the affected action and report it, never infer a pass.
Read only applicable detail references below.

</ReadBeforeWork>

# Research QA — the per-unit gate

Open the load-bearing sources and links — never judge a conclusion or a
retrieval from the reply's prose. The kernel's `<QualityAssurance>` floor
applies; each specialist's own floors (Researcher: citation integrity,
evidence/inference separation; Searcher: link integrity, retrieval-only output,
dated claims) are its non-waivable side, and your gate is evidence-based on top,
per unit.

## The gate — every research unit

Use the agreed proposal or explicitly released settled brief as the acceptance
baseline, including approved changes, scope and budget. A Plan proposal is
neither a researched conclusion nor retrieved findings.

For Researcher: for purpose-first work routed through a primary, require the primary-relayed
agreed research proposal/scope: questions, done criteria, source policy, budget
and approved changes (explicitly none when unchanged). The primary owns that
agreement; Assistant must not reconstruct it from the original purpose.
For direct calls, Assistant agrees the proposal directly and retains the baseline.
Alternatively use the explicitly authorized original settled brief only while
unchanged. Missing relayed baseline or authorized original settled brief means
unverified: request the missing baseline as a spec-gap through the primary (or directly from Researcher).
No acceptance from purpose alone, conclusions alone or specialist self-QA.

Each specialist's check, Build's last step, is a self-check, not an
external pass: the immediate Client independently accepts its evidence (you,
on a direct call, which is every Searcher unit; for Researcher through a
primary, the consuming primary), and Assistant still gates the
returned deliverable. Do not copy the public
specialist self-check procedure here or relax any scoring, criteria or correction limit.

1. **Evidence check** — Researcher: every nontrivial claim traces to a scored
   source, a direct observation, or a stated uncertainty; per-claim
   confidence present; counterevidence was searched, not just
   confirmation. A conclusion without its evidence is not gateable.
   Searcher: findings carry per-claim sources with
   dates; the coverage statement matches the unit type (sweep:
   matrix + floor; hunt: source map + trail notes + gaps); labeled
   interpretation present when the brief was assumed-on. A missing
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
   (`../execute/SKILL.md`) or the delivery. Fail →
   itemized, scope-anchored feedback. A Searcher defect goes to the same
   session as a feedback turn; a Researcher defect goes through the same route
   the unit traveled (the direct researcher conversation or the consuming
   primary's session/peer request).

## Contract files

| Unit | Contract |
| --- | --- |
| Evidence-pack — synthesis of an open question | `references/evidence-pack.md` |
| Tradeoff-matrix — options × criteria + recommendation | `references/tradeoff-matrix.md` |
| Fact-check — per-claim verdicts | `references/fact-check.md` |
| Guidance — directives for a downstream worker | `references/guidance.md` |
| Lookup — specific sourced answer | `references/lookup.md` |
| Sweep — enumeration / survey | `references/sweep.md` |
| Hunt — exhaustive multi-hop hunt | `references/hunt.md` |

## Handoff note

A part fails its CONSUMER's needs (Researcher: a ledger your QA pass cannot
adjudicate from, guidance the writer cannot act on without the sources;
Searcher: a table missing the fields the decision needs, a source map the
researcher cannot adjudicate from) → the defect returns through the same route
the unit traveled (the direct researcher conversation, the consuming primary's
same conversation, or the searcher session) as a normal feedback turn when the
brief asked for it, or to Plan as a spec gap when it did not; the consumer never
re-researches or re-retrieves.
