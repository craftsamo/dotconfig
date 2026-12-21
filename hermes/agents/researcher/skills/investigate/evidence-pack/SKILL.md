---
name: investigate-evidence-pack
description: >-
  Investigate: an evidence pack for an open question or a synthesis serving a
  decision, led by its conclusion, with scored sources, key observations,
  corroboration, uncertainty and implications for the decision, and per-claim
  confidence. Plan proposes the question, sub-questions, done criteria and
  budget for agreement; Build runs on that agreement or a request the entry
  rules send straight to Build. Not option comparison, claim verdicts or
  consumer directives.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: research
    tags: [research, investigate, evidence-pack, synthesis, sources]
---

<ReadBeforeWork>

When executing this workflow as Researcher, on each turn and before a workflow,
stage or scope-changing action, require the full `researcher-pipeline` kernel and
this workflow in the current context, and in Build the technic of each chain or
venue whose evidence the work relies on; reuse full-body instructions only while
present in the current context, never a past load, preload or summary. Before work,
including direct entry, load the kernel if its full body is missing:

```text
skill_view(name="researcher-pipeline")
```

The kernel's `<Plan>` or `<Build>` section is the stage this workflow specializes.
Loading instructions does not restart the job, reset budget, or widen the scope.

Plan uses supplied material only, so no gathering reference is needed there.
Gathering in Build beyond a few direct lookups requires
`skill_view(name="researcher-pipeline", file_path="references/gather.md")`:
[Gather](../../pipeline/references/gather.md). Reading strategy does not authorize
searches.

If `skill_view` returns unchanged without the earlier body, or a body is missing or
cannot be supplied, use `read_file` on `${HERMES_SKILL_DIR}/../../pipeline/SKILL.md`
for the kernel, `${HERMES_SKILL_DIR}/SKILL.md` for this workflow's own instructions,
`${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md` for a technic and, in Build,
`${HERMES_SKILL_DIR}/../../pipeline/references/gather.md` for Gather. Follow
`next_offset` through actual truncation; if recovery fails, stop the affected
action. Never evade dedup with alternate paths or artificial ranges.

</ReadBeforeWork>

# Investigate: evidence pack

Researcher's workflow for one deliverable: an evidence pack for an open question. It
holds the investigate rules for every stage. The kernel's Plan and Build procedures
apply; this workflow holds the pack's inputs and rules for each stage. Apply the
section for the current stage only. The `<ReadBeforeWork>` block above holds loading
and recovery rules, not research craft.

Use for an open question or synthesis serving a decision, not enumeration,
named-option comparison, fixed-claim verdicts or consumer directives alone. The
deliverable is an evidence pack: conclusion-led synthesis with scored sources.

In Build, before relying on evidence from one of these chains or venues (where the
chain reads are enabled for you), also require its technic: EVM `evm-evidence`,
Solana `solana-evidence`, and for Hyperliquid's venue `hyperliquid-evidence`. Load
each with `skill_view(name="<name>")` unless its full body is in the current context.
If `skill_view` returns unchanged without the earlier body, recover it with
`read_file` on `${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md`, following
`next_offset`. It holds how to read that chain's or venue's evidence; this workflow
holds what its deliverable adds. Plan uses supplied material only and reads no
technic.

## Inputs

What an evidence pack adds to the kernel's common inputs. Required inputs are
marked.

- `question` (required): the settled question, proposed from the purpose. If no
  question is discernible it is a spec gap with candidate framings, not a guessed
  framing.
- `purpose / decision context`: the decision the conclusion serves and who acts on
  it (the person, or the asking agent); it sizes the effort and settles what "enough
  evidence" means.
- `sub-questions`: what is needed to answer the question.
- `supplied material and retrieval`: the supplied source base and prior results,
  and any breadth retrieval to ask of Searcher (the workflow, fields, floor and cap,
  per the kernel's route).
- `done criteria`: each sub-question closed by evidence or left explicitly open with
  what would close it.
- `source policy`: recency, the reliability floor for load-bearing claims, required
  source classes (primary docs, filings, papers), depth and exclusions, set to the
  decision's stakes.
- `budget` (required): the finite budget (time, calls or the agreed cap).
- `delivery`: the report shape, the job's folder (or the folder the request names if
  it qualifies), any other artifact, and any interim review the person asked for.

## Plan

1. Translate the purpose into a proposed settled question and decision context. Name
   the sub-questions needed to answer it and the supplied source base. If no
   question is discernible, report the spec gap with candidate framings; do not
   research a guessed framing.
2. Propose done criteria: each sub-question will be closed by evidence or left
   explicitly open with what would close it. Set the source policy (recency,
   reliability floor, source classes), depth, exclusions, report shape and budget to
   the decision's stakes.
3. If one question contains several distinct decisions, identify the granularity
   issue and propose ordered own-role units with boundaries for agreement. Do not
   silently absorb them into an unlimited landscape survey. Heavy breadth becomes a
   bounded retrieval asked of Searcher per the kernel's route (or named for the asker
   in a teammate's turn).
4. Name the output categories: Summary, Sources, Key Observations, Corroboration,
   Uncertainty and Implications for the decision, with per-claim confidence. Identify
   the job's folder and any interim review the person asked for.

Bring the proposal into the kernel's Plan template and agreement reply. Harmless
assumptions may be labeled, but missing deliverable-defining choices need agreement.
Use supplied material only; an external scoping search needs its own agreed
preliminary Build. Do not take the requester's final decision unless explicitly
asked.

Keep this workflow for the unit; another kind of question is another agreed unit
with its own workflow, never a silent switch.

## Build

Execute one agreed question with decision context and done criteria using the
kernel's Build Method and source/citation floors. An ordered plan may contain more
than one pack; finish and retain each separately within its scope. Missing framing
returns to Plan, not a guessed question or broader survey.

1. Synthesize: lead with the conclusion, then its evidence.
2. Judge: state confidence (high / med / low) per claim, list open gaps and the
   implications for the decision. Do not make the requester's final decision unless
   explicitly asked. Separate inferred implications from observations.
3. Close each agreed sub-question or state its openness and what would close it. An
   inaccessible or stale source or an unresolved conflict is not confirmation.
4. Stop at the completion condition (the done criteria) or the agreed budget; an
   early checkpoint is only for a real runtime limit (kernel, Build).

### Output template

```markdown
## Summary
- <2-5 decision-relevant findings, confidence per claim>
## Sources
- <URL/id> - <author/publisher>, <published/observed>, <retrieved when relevant>
  Supports: <finding>; Does not prove: <limit>; Reliability: <A-F>; Credibility: <1-6>
## Key Observations
- <observation grounded in a cited source>
## Corroboration
- <supported / single-source / contradicted, per claim>
## Uncertainty
- <unknowns, inaccessible/stale sources, unresolved conflicts, what would close them>
## Implications for the decision
- <how the evidence bears on the decision without taking it over>
```

Shorten sections for compact output, but retain all categories and distinguish
inference from observation. Write the report and any requested artifact to the job's
folder when it runs past a phone screen, and name them in the reply. Check the actual
report and evidence against Verification below; a polished summary alone is not
evidence that the question's done criteria were met.

### Verification

Your own check of the actual pack against its agreed question, sub-questions and done
criteria, reading the complete report. This checks Researcher's result; there is no
second acceptance.

- All categories survive, even in compact output: Summary, Sources, Key
  Observations, Corroboration, Uncertainty and Implications for the decision.
- The conclusion leads and evidence follows; the summary has 2-5 decision-relevant
  findings with confidence high/med/low per claim, and every summary finding is backed
  further down: a summary claim with no observation behind it is Unmet.
- Source spot-check the load-bearing claims: the URLs resolve, the quotes match, the
  dates and versions are right, both scores are present, and single-source claims are
  marked single-source. A source you did not open this run is unverified, not a pass.
- Done criteria: every sub-question is closed with evidence or explicitly open in
  Uncertainty with what would close it, and the source policy (freshness, reliability
  floor, required source classes) was honored. Scope and granularity findings were
  reported, not absorbed into a survey.
- Source metadata records URL/id, author/publisher, publication/observation and
  retrieval time where relevant, both scores, supports and does-not-prove limits.
- Separation: observation, corroboration, inference and uncertainty stay distinct.
  An inference upgraded to fact, or smoothed-over uncertainty, is Unmet.
  Inaccessible or stale sources and unresolved conflicts remain uncertainty, and
  counterevidence was considered rather than hidden behind a confident synthesis.
- Boundary: implications inform the decision without taking it over unless
  explicitly requested; no directives (that is the guidance workflow), no artifact, no
  ranking of options the request never named. Requested files are in the job's
  folder and named.

A missing category, an unopened load-bearing source, or a report absent from its
folder is Unmet in your check: obtain the missing piece within the agreed budget or
report it plainly. Do not patch the synthesis or soften uncertainty. Report unmet and
unknown conditions in the reply's Uncertainty; missing evidence is unknown, never a
new self-score. A narrow omitted-category or evidence correction stays in Build only
within agreed scope and remaining budget; a new question or depth expansion needs this
workflow's Plan and agreement.

### Delivery

Build ends, in the same turn, with the check against this Verification, and the reply
carries it as the kernel's `<Delivery>` says: inline when it fits a phone screen,
otherwise a summary, the check's status and the file's path, with the full report and
check in the file. A request that named a folder that qualifies gets the report and
its check saved there too. Keep this workflow for the unit; another kind of question
is another agreed unit with its own workflow, never a silent switch.
