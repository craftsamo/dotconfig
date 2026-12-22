---
name: advise-guidance
description: >-
  Advise: guidance a named consumer can act on without rereading sources, as
  MUST constraints and SHOULD recommendations each traced to scored evidence,
  with the choices left to the consumer, the evidence base and the
  uncertainty. Plan names the consumer and the decision points the guidance
  must close for agreement; Build runs on that agreement or a request the entry
  rules send straight to Build. Not the consumer's artifact, an open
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

# Advise: guidance

Researcher's workflow for one deliverable: guidance a named consumer can act on. It
holds the advise rules for every stage. The kernel's Plan and Build procedures apply;
this workflow holds the guidance's inputs and rules for each stage. Apply the section
for the current stage only. The `<ReadBeforeWork>` block above holds loading and
recovery rules, not research craft.

Use for principles, constraints, dos/don'ts and selection rules someone will act on.
The result is guidance derived from sources and/or earlier results, directives the
agreed consumer can act on without rereading sources; it is not production of the
artifact they will make.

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

What guidance adds to the kernel's common inputs. Required inputs are marked.

- `consumer`: who the guidance is for and what they will produce with it, proposed
  from the purpose. A missing consumer is a spec gap when it changes what to
  research; otherwise a labeled harmless assumption.
- `decision points`: the decisions the guidance must close, proposed from the
  purpose rather than from a prebuilt list.
- `evidence base`: the supplied evidence, prior results and examples (source inputs,
  not agreement to a wider inquiry), and any breadth retrieval to ask of Searcher
  (the workflow, fields, floor and cap, per the kernel's route), with the targeted
  evidence fills and recency needs proposed for this consumer.
- `evidence floor`: the source policy (freshness, reliability floor, required source
  classes) a directive must rest on, set to the stakes.
- `directive form`: how checkable the directives must be (parameters, thresholds,
  dos and don'ts) for this consumer.
- `done criteria`: each decision point closes with a traced, checkable directive or
  is explicitly left open; MUST constraints, SHOULD recommendations and
  consumer-owned open choices are separate output categories.
- `scope/exclusions`.
- `budget` (required): the finite budget (time, calls or the agreed cap), set to the
  depth this consumer needs.
- `delivery`: the job's folder (or the folder the request names if it qualifies),
  any other requested file, and any interim review the person asked for.

## Plan

1. Name the consumer and the decision points the guidance must close. Propose them
   from the purpose rather than demanding a prebuilt list. A missing consumer is a
   spec gap when it changes what to research; otherwise label the harmless assumption
   for agreement.
2. Identify the supplied evidence base, earlier results and examples. These are
   source inputs, not agreement to a wider inquiry. Propose targeted evidence fills,
   recency needs, the evidence floor and the depth/budget needed for this consumer.
3. Agree done criteria: each decision point closes with a traced, checkable directive
   or is explicitly left open. Plan MUST constraints, SHOULD recommendations and
   consumer-owned open choices as separate output categories; do not predeclare
   unsupported preferences as constraints.
4. State scope/exclusions, the job's folder and any interim review. Lead with the
   two or three decisions that would most change the consumer's behavior, not an
   exhaustive list of dos/don'ts.

Bring the proposal into the kernel's Plan template and agreement reply. If asked for
both guidance and the artifact, propose the guidance within this role and report the
production mismatch to the person (or the asker). Scripts, storyboards, copy, media
and code remain other agents' production, not assignments made here. Use supplied
material in Plan; get agreement before any external evidence fill.

Keep this workflow for the unit; another kind of question is another agreed unit
with its own workflow, never a silent switch.

## Build

1. Restate the agreed consumer and decision points. Missing consumer information that
   changes research returns to Plan; harmless assumptions stay labeled.
2. Gather using the kernel's Build Method. Earlier results supplied with the request
   are source inputs, not fresh agreement. Add only agreed targeted fills; cite
   examples like any other source and score their trust.
3. Convert findings into directives, each traced to evidence. Separate MUST
   (constraints strongly supported by evidence), SHOULD (recommendations with
   reasoning) and open choices deliberately retained by the consumer.
4. Make each directive checkable: concrete parameters over adjectives, such as "hook
   within 2s" rather than "start strong", only when that parameter is actually
   evidenced and appropriate to the agreed context. Do not invent a universal rule
   from an example or present taste as a finding.
5. Lead with the two or three decisions that most change consumer behavior, not
   exhaustive dos/don'ts. Close each agreed point with a traced directive or
   explicitly leave it open; never decide a consumer-owned choice silently.
6. Stop at the completion condition (every decision point closed or left open) or the
   agreed budget; an early checkpoint is only for a real runtime limit (kernel,
   Build).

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
- <URL/id or earlier result> - <contribution>; Reliability <A-F>; Credibility <1-6>
## Uncertainty
- <weakly supported directives, gaps, what would firm them up>
```

If asked to craft the artifact too, deliver only agreed guidance and report the
mismatch; scripts, storyboards, copy, media and code stay outside this role. Write
the guidance to the job's folder when the consumer reads it whole or it runs past a
phone screen, name it in the reply and check the directives and evidence base against
Verification below. Unsupported taste and uncheckable adjectives are not
evidence-backed guidance.

### Verification

Your own check of the actual directives against the agreed consumer, decision points
and evidence base, reading the complete guidance. Do not judge or produce the
downstream artifact.

- The consumer and intended use are named; every agreed decision point closes with a
  directive or is explicitly listed as an open choice. A silently missing decision
  point is Unmet.
- Traceability: every MUST and SHOULD cites scored evidence or a named earlier
  result; spot-check the load-bearing traces (the URLs resolve, the source supports
  the directive). Taste without a trace is labeled opinion or absent, and an example
  is not generalized without support.
- Checkability: directives are testable parameters, not adjectives; the consumer
  could verify compliance without judgment calls ("make it punchy" is Unmet). Claimed
  parameters are grounded, not invented merely to make a directive testable.
- Fitness: a stranger in the consumer's role could act on the directives without
  rereading the sources. MUSTs are evidence-strong; SHOULDs carry evidence, reasoning
  and confidence; weakly supported directives appear under Uncertainty, not as MUSTs.
- For, Constraints (MUST), Recommendations (SHOULD), Open choices, Evidence base and
  Uncertainty are present. The evidence base names URLs/IDs or earlier results,
  contributions and reliability/credibility; examples are cited as sources.
- The two or three behavior-changing decisions lead rather than being buried in
  exhaustive dos/don'ts. Consumer-owned open choices remain explicit.
- Boundary: guidance only. No drafted artifact (scripts, storyboards, copy, media or
  code), no verdict about such an artifact, no directive that overrules another
  owner's own acceptance rules or quality contract (a conflict is flagged for the
  person, never settled by the guidance), and no evidence base beyond what was agreed
  (a breadth grab goes back as a spec gap). Earlier results were not treated as new
  agreement. Requested files are in the job's folder and named.

An unclosed decision point, an untraced MUST, or guidance missing from its folder is
Unmet in your check: obtain the missing piece within the agreed budget or report it
plainly. Never craft the artifact the guidance is for. Return checked, unmet and
unknown conditions, not a numeric self-score. An in-scope trace or wording correction
stays in Build within remaining budget; a new consumer decision, evidence-base
expansion or additional unit requires this workflow's Plan and agreement. The
requester still owns the production choices.

### Delivery

Build ends, in the same turn, with the check against this Verification, and the reply
carries it as the kernel's `<Delivery>` says: inline when it fits a phone screen,
otherwise a summary, the check's status and the file's path, with the full report and
check in the file. A request that named a folder that qualifies gets the guidance and
its check saved there too. Keep this workflow for the unit; another kind of question
is another agreed unit with its own workflow, never a silent switch.
