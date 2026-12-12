---
name: compare-tradeoff-matrix
description: >-
  Compare: a tradeoff matrix for one decision among a closed set of options on
  fixed criteria, with sourced cells (or `Unknown`), sourced deal-breakers and
  a confidence-rated recommendation, fast enough for the agreed planning loop.
  Plan agrees the roster, criteria, weights and done criteria; Build runs on
  that agreement or an explicitly authorized settled brief. Not an open
  investigation, claim verdicts or consumer directives.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: research
    tags: [research, compare, tradeoff-matrix, options, recommendation]
---

<ReadBeforeWork>

When executing this workflow as Researcher, on every inbound caller, resume or
completion turn and before a midturn workflow, stage or scope change, require
the full `researcher-pipeline` kernel and this workflow in the current context,
and in Build the technic of each chain or venue whose evidence the work relies
on; a past load, preload or summary is not a body. Direct entry requires
`skill_view(name="researcher-pipeline")` before any stage; its `<Plan>` or
`<Build>` section is the stage this workflow specializes. Load this workflow
with `skill_view(name="compare-tradeoff-matrix")`.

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

# Compare: tradeoff matrix

Researcher's workflow for one deliverable: a tradeoff matrix for one decision.
It holds the compare rules for every stage. The kernel's Plan and Build
procedures apply; this workflow holds the matrix's inputs and rules for each
stage.
Apply the section for the current stage only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not
research craft.

Use for one decision supported by a closed option set and fixed criteria. The
deliverable is a tradeoff matrix: closed options by fixed criteria, sourced
cells and a confidence-rated recommendation, fast enough for the agreed
planning loop.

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

What a tradeoff matrix adds to the kernel's common inputs. Required
inputs are marked.

- `decision`: the decision and its context.
- `options` (required): the closed roster, derived from supplied material. An
  ambiguous or growing roster is a spec-gap/granularity finding.
- `criteria` (required): the fixed axes, set before evidence, with weights when
  the caller implies priorities (labeled proposed weights for agreement).
- `depth`: the depth per option, bounded by stakes and runtime budget.
- `exclusions`.
- `budget` (required): the time box and the finite budget.
- `delivery`: the output and the done criteria, and the durable path where one
  is supplied.

## Plan

This can support a live caller planning consultation without making
Researcher's own Plan stage an external research operation.

1. Restate the decision and context. Derive a proposed option roster from
   supplied material. An ambiguous or growing roster is a spec-gap/granularity
   finding, never permission to guess or gather unlimited candidates.
2. Fix criteria before evidence: propose the axes from the decision context and
   the 2-3 relevant omissions, such as operations burden, reversibility and
   maturity. Include weights when the caller implies priorities and label those
   proposed weights for agreement. Every option must face the same axes.
3. Bound depth per option by stakes and runtime budget. A live Plan consultation
   compresses useful decision support into its budget, not an exhaustive survey.
   Propose balanced effort; unresolved cells will be `Unknown` with what would
   resolve them, never plausible filler.
4. Agree the closed roster, fixed criteria/weights, exclusions, time box, output
   and done criteria: every cell sourced or `Unknown`, deal-breakers reported,
   and a confidence-rated recommendation (possibly a conditional split).

Bring the proposal into the kernel's Plan template and agreement reply. Label
nonblocking assumptions instead of stalling, but do not silently fix a
deliverable-defining option set. If discovering options needs external sources,
obtain agreement on a bounded preliminary Build first, then revise and agree
the matrix Plan. New criteria or options during execution need renewed scope
agreement, not a more flattering axis for one option.

Keep this workflow for the unit; another kind of question is another agreed
unit with its own workflow, never a silent switch.

## Build

1. Restate the agreed decision, option set and criteria, including agreed
   weights. Do not add criteria or grow the roster while gathering; return
   those changes to Plan for agreement. Label harmless assumptions.
2. Gather using the kernel's Build Method, scoped to filling the matrix:
   primary docs and credible experience reports per option. Keep depth per
   option bounded by stakes and runtime budget, not exhaustive research for a
   live consultation.
3. Score every cell with evidence or mark it `Unknown`; note sourced
   per-option deal-breakers. Compare all options on the same axes, not their individual
   marketing strengths. Balance effort instead of deep-reading one and skimming
   the rest. Never pad a weak cell with plausible-sounding filler.
4. Recommend one option or a conditional split ("A unless X"), with reasoning
   and confidence. Missing evidence remains `Unknown` with a resolution note,
   not a guessed score or an excuse to omit a recommendation's limitations.

### Output template

```markdown
## Decision
<what is being decided, for what context, one line>
## Matrix
| Criterion (weight) | Option A | Option B | ... |
| --- | --- | --- | --- |
| <criterion> | <finding [source ref]> | <finding or Unknown> | ... |
## Deal-breakers
- <option>: <disqualifying finding, if any, with source>
## Recommendation
<option or conditional split> - <reasoning, 2-4 lines; confidence high/med/low>
## Sources
- <URL/id> - <author/publisher>, <date>; Reliability <A-F>; Credibility <1-6>
## Assumptions & unknowns
- <labeled assumptions; Unknown cells and what would resolve them>
```

Do not return only a matrix with no recommendation: the caller asked for
decision support. If evidence cannot distinguish options, explain that as the
conditional recommendation rather than invent a winner. Write requested
artifacts to the durable path, name them and check the full matrix against Verification below.

### Verification

Compare the delivered matrix with the agreed decision, closed option roster,
fixed criteria and weights. This is evidence self-check, not choosing for the
caller or grading the downstream artifact.

- Every option is evaluated on every criterion or explicitly `Unknown`; every
  filled cell traces to a scored source and does not outrun what it proves.
- Options share the same axes and agreed weights, not individually favorable
  marketing criteria. Effort was bounded and balanced, not exhaustive for one
  option and superficial for others.
- Decision/context, Matrix, Deal-breakers, Recommendation, Sources and
  Assumptions & unknowns are present. Deal-breakers are sourced, not preferences.
- A recommendation is present with reasoning and confidence high/med/low; a
  conditional split is legitimate. When evidence cannot distinguish options,
  the recommendation says so instead of inventing a winner.
- Assumptions are labeled; weak cells are not padded with plausible filler.
  Unknown cells state what would resolve them. Source metadata and both trust
  axes are present; counterevidence and recommendation limits remain visible.
- No option/criterion was silently added, dropped or changed; requested durable
  outputs are named and retain the complete matrix.

Put unmet or unknown conditions in Assumptions & unknowns; no new numeric quality rubric. Correct
an in-scope cell or missing explanation in Build only within remaining budget.
A growing roster, new criteria or extra investigation beyond budget returns to
this workflow's Plan for agreement, preserving the
original result and consumed budget.

### Handoff

Build ends, in the same turn, with the self-check against this workflow's
Verification, and the reply carries what it found unmet or unknown; the
kernel's Build section says how the findings are delivered. Keep this workflow
for the unit; another kind of question is another agreed unit with its own
workflow, never a silent switch.
