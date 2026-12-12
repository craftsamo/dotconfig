---
name: investigate-evidence-pack
description: >-
  Investigate: an evidence pack for an open question or a synthesis serving a
  decision, led by its conclusion, with scored sources, key observations,
  corroboration, uncertainty and implications for the caller, and per-claim
  confidence. Plan proposes the question, sub-questions, done criteria and
  budget for agreement; Build runs on that agreement or an explicitly
  authorized settled brief. Not option comparison, claim verdicts or consumer
  directives.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: research
    tags: [research, investigate, evidence-pack, synthesis, sources]
---

<ReadBeforeWork>

When executing this workflow as Researcher, on every inbound caller, resume or
completion turn and before a midturn workflow, stage or scope change, require
the full `researcher-pipeline` kernel and this workflow in the current context,
and in Build the technic of each chain or venue whose evidence the work relies
on; a past load, preload or summary is not a body. Direct entry requires
`skill_view(name="researcher-pipeline")` before any stage; its `<Plan>` or
`<Build>` section is the stage this workflow specializes. Load this workflow
with `skill_view(name="investigate-evidence-pack")`.

Plan uses supplied material only, so no gathering reference is needed there.
Gathering in Build beyond a few direct lookups requires
`skill_view(name="researcher-pipeline", file_path="references/gather.md")`:
[Gather](../../pipeline/references/gather.md). Reading strategy does not
authorize searches.
If `skill_view` returns unchanged without the earlier body, or a body is
missing or cannot be supplied, use `read_file` on
`${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for the kernel,
`${HERMES_SKILL_DIR}/SKILL.md` for this workflow's own instructions,
`${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md` for a technic and, in
Build, `${HERMES_SKILL_DIR}/../../pipeline/references/gather.md` for Gather.
Follow `next_offset` through actual truncation; if recovery fails, stop the
affected action. Never evade dedup with alternate paths or artificial ranges.
Raw skill_dir is this workflow's directory. Selection/resume is not a new
grant, budget reset or permission to replay work.
A Client reading this workflow for briefing does not execute this procedure or
inherit Researcher's role.

</ReadBeforeWork>

# Investigate: evidence pack

Researcher's workflow for one deliverable: an evidence pack for an open
question. It holds the investigate rules for every stage. The kernel's Plan and
Build procedures apply; this workflow holds the pack's inputs and rules for
each stage.
Apply the section for the current stage only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not
research craft.

Use for an open question or synthesis serving a decision, not enumeration,
named-option comparison, fixed-claim verdicts or consumer directives alone.
The deliverable is an evidence pack: conclusion-led synthesis with scored sources.

In Build, before relying on evidence from one of these chains or venues, also
require its technic: EVM `evm-evidence`, Solana `solana-evidence`, and for
Hyperliquid's venue `hyperliquid-evidence`. Load each with
`skill_view(name="<name>")` unless its full body is in the current context. If
`skill_view` returns unchanged without the earlier body, recover it with
`read_file` on `${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md`, following
`next_offset`. It holds how to read that chain's or venue's evidence; this
workflow holds what its deliverable adds. Plan uses supplied material only and
reads no technic.

## Inputs

What an evidence pack adds to the kernel's common inputs. Required
inputs are marked.

- `question` (required): the settled question and its decision context,
  proposed from the purpose. If no question is discernible it is a spec gap
  with candidate framings, not a guessed framing.
- `sub-questions`: what is needed to answer the question, and the supplied
  source base.
- `done criteria`: each sub-question closed by evidence or left explicitly open
  with what would close it.
- `source requirements`: recency and source requirements, depth and
  exclusions, set to the decision's stakes.
- `budget` (required): the finite budget (time, calls or other caller cap).
- `delivery`: the report shape, any durable artifact path and retained Review
  requirement.

## Plan

1. Translate the purpose into a proposed settled question and decision context.
   Name the sub-questions needed to answer it and the supplied source base.
   If no question is discernible, report the spec gap with candidate framings;
   do not research a guessed framing.
2. Propose done criteria: each sub-question will be closed by evidence or left
   explicitly open with what would close it. Set recency/source requirements,
   depth, exclusions, report shape and runtime budget to the decision's stakes.
3. If one question contains several distinct decisions, identify the granularity
   issue and propose ordered own-role units with boundaries for agreement.
   Do not silently absorb them into an unlimited landscape survey. Heavy breadth
   becomes a bounded retrieval dependency request to caller.
4. Name the output categories: Summary, Sources, Key Observations, Corroboration,
   Uncertainty and Implications for Caller, with per-claim confidence. Identify
   any durable artifact path and retained Review requirement.

Bring the proposal into the kernel's Plan template and agreement reply.
Harmless assumptions may be labeled, but missing deliverable-defining choices
need agreement. Use supplied material only; an external scoping search needs
its own approved preliminary Build. Do not take the caller's final domain
decision unless explicitly asked.

Keep this workflow for the unit; another kind of question is another agreed
unit with its own workflow, never a silent switch.

## Build

Execute one agreed question with decision context and done criteria using
the kernel's Build Method and source/citation floors. An ordered plan may
contain more than one pack; finish and retain each separately within its scope.
Missing framing returns to Plan, not a guessed question or broader survey.

1. Synthesize: lead with the conclusion, then its evidence.
2. Judge: state confidence (high / med / low) per claim, list open gaps and
   implications for caller. Do not make the caller's final domain decision
   unless explicitly asked. Separate inferred implications from observations.
3. Close each agreed sub-question or state its openness and what would close
   it. An inaccessible/stale source or unresolved conflict is not confirmation.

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
## Implications for Caller
- <how the evidence bears on the decision without taking it over>
```

Shorten sections for compact output, but retain all categories and distinguish
inference from observation. Write requested artifacts to the durable path and
name them in the reply. Check the actual report and evidence against Verification
below; a polished summary alone is not evidence that the question's done criteria were met.

### Verification

Inspect the actual pack against its agreed question, sub-questions and done
criteria. This checks Researcher's result, not caller final acceptance.

- All categories survive, even in compact output: Summary, Sources, Key
  Observations, Corroboration, Uncertainty and Implications for Caller.
- The conclusion leads and evidence follows; the summary has 2-5
  decision-relevant findings, with confidence high/med/low per claim.
- Every sub-question is closed with evidence or explicitly open with what would
  close it. Scope/granularity findings were reported, not absorbed into a survey.
- Source metadata records URL/id, author/publisher, publication/observation and
  retrieval time where relevant, both scores, supports and does-not-prove limits.
- Observations trace to sources; corroboration distinguishes independent support,
  single-source and contradiction. Inference is labeled, inaccessible/stale
  sources and unresolved conflicts remain uncertainty, and counterevidence was
  considered rather than hidden behind a confident synthesis.
- Implications inform the caller's decision without taking it over unless
  explicitly requested. Requested artifacts are at named durable paths.

Report unmet and unknown conditions in the reply's Uncertainty. Missing evidence
is unknown, never a new self-score. A narrow omitted-category or evidence
correction stays in Build only within agreed scope and remaining budget; a new
question/depth expansion needs this workflow's Plan
and client agreement.

### Handoff

Build ends, in the same turn, with the self-check against this workflow's
Verification, and the reply carries what it found unmet or unknown; the
kernel's Build section says how the findings are delivered. Keep this workflow
for the unit; another kind of question is another agreed unit with its own
workflow, never a silent switch.
