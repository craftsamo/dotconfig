---
name: advise-guidance
description: >-
  Advise: guidance a named consumer can act on without rereading sources, as
  MUST constraints and SHOULD recommendations each traced to scored evidence,
  with the choices left to the consumer, the evidence base and the
  uncertainty. Plan names the consumer and the decision points the guidance
  must close for agreement; Build runs on that agreement or an explicitly
  authorized settled brief. Not the consumer's artifact, an open
  investigation, option comparison or claim verdicts.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: research
    tags: [research, advise, guidance, directives, constraints]
---

<ReadBeforeWork>

When executing this workflow as Researcher, on every inbound caller, resume or
completion turn and before a midturn workflow, stage or scope change, require
the full `researcher-pipeline` kernel and this workflow in the current context,
and in Build the technic of each chain or venue whose evidence the work relies
on; a past load, preload or summary is not a body. Direct entry requires
`skill_view(name="researcher-pipeline")` before any stage; its `<Plan>` or
`<Build>` section is the stage this workflow specializes. Load this workflow
with `skill_view(name="advise-guidance")`.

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

# Advise: guidance

Researcher's workflow for one deliverable: guidance a named consumer can act
on. It holds the advise rules for every stage. The kernel's Plan and Build
procedures apply; this workflow holds the guidance's inputs and rules for each
stage.
Apply the section for the current stage only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not
research craft.

Use for principles, constraints, dos/don'ts and selection rules someone will
act on. The result is guidance derived from sources and/or parent-task results,
directives the agreed consumer can act on without rereading sources; it is not
production of the artifact they will make.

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

What guidance adds to the kernel's common inputs. Required
inputs are marked.

- `consumer`: who the guidance is for, proposed from the client's purpose. A
  missing consumer is a spec gap when it changes what to research; otherwise a
  labeled harmless assumption.
- `decision points`: the decisions the guidance must close, proposed from the
  purpose rather than from a prebuilt list.
- `evidence base`: the supplied evidence, prior task IDs/results and examples
  (source inputs, not authorization for wider inquiry), with the targeted
  evidence fills and recency needs proposed for this consumer.
- `done criteria`: each decision point closes with a traced, checkable
  directive or is explicitly left open; MUST constraints, SHOULD
  recommendations and consumer-owned open choices are separate output
  categories.
- `scope/exclusions`.
- `budget` (required): the finite budget (time, calls or other caller cap),
  set to the depth this consumer needs.
- `delivery`: the durable outputs if requested and the review material.

## Plan

1. Name the consumer and the decision points the guidance must close. Propose
   them from the client's purpose rather than demanding a prebuilt list. A missing
   consumer is a spec gap when it changes what to research; otherwise label the
   harmless assumption for agreement.
2. Identify the supplied evidence base, prior task IDs/results and examples.
   These are source inputs, not authorization for wider inquiry. Propose targeted
   evidence fills, recency needs and the depth/budget needed for this consumer.
3. Agree done criteria: each decision point closes with a traced, checkable
   directive or is explicitly left open. Plan MUST constraints, SHOULD
   recommendations and consumer-owned open choices as separate output categories;
   do not predeclare unsupported preferences as constraints.
4. State scope/exclusions, durable outputs if requested and review material.
   Lead with the two or three decisions that would most change the consumer's
   behavior, not an exhaustive list of dos/don'ts.

Bring the proposal into the kernel's Plan template and agreement reply. If
asked for both guidance and the artifact, propose the guidance within this
role and report the production mismatch to caller. Scripts/storyboards/copy,
media and code remain other roles' production, not assignments made here.
Use supplied material in Plan; get agreement before any external evidence fill.

Keep this workflow for the unit; another kind of question is another agreed
unit with its own workflow, never a silent switch.

## Build

1. Restate the agreed consumer and decision points. Missing consumer information
   that changes research returns to Plan; harmless assumptions stay labeled.
2. Gather using the kernel's Build Method. Prior results/parent task IDs
   supplied by the brief are source inputs, not fresh authorization. Add only
   agreed targeted fills; cite examples like any other source and score their
   trust.
3. Convert findings into directives, each traced to evidence. Separate MUST
   (constraints strongly supported by evidence), SHOULD (recommendations with
   reasoning) and open choices deliberately retained by the consumer.
4. Make each directive checkable: concrete parameters over adjectives, such as
   "hook within 2s" rather than "start strong", only when that parameter is
   actually evidenced and appropriate to the agreed context. Do not invent a
   universal rule from an example or present taste as a finding.
5. Lead with the two or three decisions that most change consumer behavior,
   not exhaustive dos/don'ts. Close each agreed point with a traced directive
   or explicitly leave it open; never decide a consumer-owned choice silently.

### Output template

```markdown
## For
<consumer + what they will do with this, one line>
## Constraints (MUST)
- <directive> - <evidence [Reliability; Credibility]>
## Recommendations (SHOULD)
- <directive> - <evidence + reasoning; confidence high/med/low>
## Open choices
- <left to consumer, with options where useful>
## Evidence base
- <URL/id or parent task id> - <contribution>; Reliability <A-F>; Credibility <1-6>
## Uncertainty
- <weakly supported directives, gaps, what would firm them up>
```

If asked to craft the artifact too, deliver only agreed guidance and report
the mismatch; scripts/storyboards/copy, media and code stay outside this role.
Write requested artifacts to the durable path, name them in the reply and check
the directives and evidence base against Verification below. Unsupported taste
and uncheckable adjectives are not evidence-backed guidance.

### Verification

Check the actual directives against the agreed consumer, decision points and
evidence base. Do not judge or produce the downstream artifact.

- Consumer and intended use are named; every agreed decision point closes with
  a traced directive or is explicitly open, not silently decided or omitted.
- Every MUST/SHOULD traces to scored evidence or a parent result. MUST reflects
  a strongly supported constraint; SHOULD has evidence, reasoning and confidence.
  Taste is not presented as a finding, nor an example generalized without support.
- For, Constraints (MUST), Recommendations (SHOULD), Open choices, Evidence base
  and Uncertainty are present. The evidence base names URLs/IDs or parent task
  IDs, contributions and reliability/credibility; examples are cited as sources.
- A stranger could act on the directives without rereading sources: parameters
  are concrete and checkable, not adjectives such as "make it punchy". Claimed
  parameters are grounded, not invented merely to make a directive testable.
- The two or three behavior-changing decisions lead rather than being buried
  in exhaustive dos/don'ts. Consumer-owned open choices remain explicit.
- Weak support, gaps and what would firm them up remain visible; prior results
  were not treated as new authorization. Requested durable files are named.
- The result is guidance, not scripts/storyboards/copy, media or code, and not
  a quality verdict about such an artifact.

Return checked/unmet/unknown conditions, not a numeric self-score. An in-scope
trace or wording correction stays in Build within remaining budget; a new
consumer decision, evidence-base expansion or additional unit requires
this workflow's Plan and agreement. The caller still
owns final acceptance and production choices.

### Handoff

Build ends, in the same turn, with the self-check against this workflow's
Verification, and the reply carries what it found unmet or unknown; the
kernel's Build section says how the findings are delivered. Keep this workflow
for the unit; another kind of question is another agreed unit with its own
workflow, never a silent switch.
