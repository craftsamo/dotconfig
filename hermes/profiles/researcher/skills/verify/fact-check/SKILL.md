---
name: verify-fact-check
description: >-
  Verify: claim-level verdicts (`supported`, `refuted`, `partly true` or
  `unverifiable`, with confidence) on exact claims, cited sources or current
  specifications, each traced to its origin, corroboration and counterevidence,
  with the complete claim ledger at the durable path when downstream QA
  consumes the verdicts. Plan fixes the claims byte-for-byte and the source
  requirements for agreement; Build runs on that agreement or an explicitly
  authorized settled brief. Not an open investigation, option comparison,
  consumer directives or an artifact-quality gate.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: research
    tags: [research, verify, fact-check, claims, verdicts, claim-ledger]
---

<ReadBeforeWork>

When executing this workflow as Researcher, on every inbound caller, resume or
completion turn and before a midturn workflow, stage or scope change, require
the full `researcher-pipeline` kernel and this workflow in the current context,
and in Build the technic of each chain or venue whose evidence the work relies
on; a past load, preload or summary is not a body. Direct entry requires
`skill_view(name="researcher-pipeline")` before any stage; its `<Plan>` or
`<Build>` section is the stage this workflow specializes. Load this workflow
with `skill_view(name="verify-fact-check")`.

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

# Verify: fact check

Researcher's workflow for one deliverable: claim-level verdicts on exact
claims. It holds the verify rules for every stage. The kernel's Plan and Build
procedures apply; this workflow holds the fact check's inputs and rules for
each stage.
Apply the section for the current stage only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not
research craft.

Use for specific external claims, cited sources or current specifications.
The output is claim-level verdicts, never a survey or an artifact-quality gate.
Corroboration and counterevidence matter more than breadth.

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

What a fact check adds to the kernel's common inputs. Required
inputs are marked.

- `claims` (required): the exact claims, from supplied text or an artifact
  inspected only for its factual claims and context, each preserved
  byte-for-byte; compound sentences get individually checkable subclaims with
  a mapping. An unavailable or moving list is a spec gap.
- `source requirements`: the sources the claims are checked against.
- `recency/context`, `source coverage`, `exclusions`.
- `budget` (required): the finite budget (time, calls or other caller cap).
- `consumer` and `output`: when downstream QA consumes the results, the durable
  path and requested filename (default `claim-ledger.md`) for the complete
  verdict ledger. A missing durable destination is a blocking input for that
  required delivery.

## Plan

1. Identify the claims from supplied text or an artifact inspected only for
   its factual claims and context. Preserve each source claim byte-for-byte in
   a verbatim code span/block, including punctuation and Unicode. Do not normalize
   apostrophes, quotes, dashes, spacing, numbers or capitalization.
2. Propose individually checkable subclaims for compound sentences, retaining
   the exact original plus a separate neutral investigation restatement and
   mapping. Agree the fixed claims list and source requirements before Build;
   an unavailable or moving list is a spec gap, not license to check a vibe.
3. Define recency/context, source coverage, exclusions, budget and closure:
   every input claim receives a confidence-rated `supported`, `refuted`,
   `partly true` or `unverifiable` verdict, evidence, counterevidence and gaps.
   Research stops at a stable verdict, not an exhaustive topic survey.
4. Name the consumer and output. If downstream QA consumes the results, settle
   the durable path and requested filename (default `claim-ledger.md`) for the
   complete verdict ledger, not just a one-line conclusion. Missing durable
   destination is a blocking input for that required delivery, never a guessed path.

Bring the proposal into the kernel's Plan template and agreement reply. State
explicitly that extracting claims from text/image/video/audio does not
authorize judging craft, rendering, mechanical specifications, completeness or
fit to the brief. If the claims list sprouts a topic survey, report the
granularity issue and propose a separate investigate unit for agreement.
No external verification occurs in Plan without an approved preliminary Build.

Keep this workflow for the unit; another kind of question is another agreed
unit with its own workflow, never a silent switch.

## Build

Apply the kernel's Build Method to the agreed fixed claims and source
requirements. A moving list or topic-survey expansion returns to Plan; it
never silently changes the release.

1. Decompose compound sentences into individually checkable claims using the
   agreed mapping. Preserve each source claim byte-for-byte as a verbatim code
   span/block, including punctuation and Unicode; add a separate neutral
   investigation restatement. Never normalize apostrophes, quotes, dashes,
   spacing, numbers or capitalization. Preserve the original even when split.
2. Per claim, hunt the origin (who first said it and in what context), then
   independent corroboration, then counterevidence. Prefer primary sources
   over coverage. Repetition across outlets sharing one origin counts once.
3. Assign `supported` / `refuted` / `partly true` / `unverifiable` with confidence
   and both trust axes. Let credibility do the work: a single B-source yes is
   "probably true", not "supported". Check literal content and intended reading
   when the literal reading would be a strawman; say which was evaluated.
4. Stop when stable: two independent A/B sources agreeing, or a primary source
   directly settling it, ends the hunt. Do not imply two-source credibility 1
   when only one primary source directly settles the matter. Within the budget,
   seek counterevidence per claim, not only once for the whole topic.

### Artifact-supplied claims

Inspect final text, image, video or audio only to transcribe exact factual
claims and their context, then verify against external sources. Do not
paraphrase so loosely that the checked proposition differs from the artifact.
If exact extraction cannot be established, report the transcription uncertainty;
never pretend an inferred transcript is byte-for-byte evidence. Return
claim-level verdicts for caller QA, not judgments of craft, rendering,
mechanical specification, completeness or fit to brief.

### Durable QA ledger

When downstream quality assurance consumes the verdicts, write the complete
Output template to the brief's requested file (default `claim-ledger.md`) at
the durable path before finishing. Include every original claim, verdict,
confidence, URL/id, reliability/credibility score, counterevidence and open gap.
Name the file in the reply; a one-line summary never replaces this full record.
If the destination is missing, request it rather than invent a durable path.

### Output template

```markdown
## Verdicts
1. Original (verbatim): `<exact source claim>`
   - Restatement: <neutral investigation restatement; subclaim mapping if compound>
   - Verdict: **<verdict>** (confidence high/med/low)
   - Evidence: <key sources, what each shows> [Reliability; Credibility]
   - Counterevidence: <what contradicts, or "none found" and search scope>
   - Context: <origin, caveats, omissions that change the reading>
## Sources
- <URL/id> - <author/publisher>, <date>; Reliability <A-F>; Credibility <1-6>
## Notes
- <compound claims and how split; unverifiable claims, why, what was searched and where evidence might live>
```

"Unverifiable" must state what was searched and where evidence might live.
Report any need for a follow-up investigate unit to caller instead of expanding
into a survey. Check the ledger and report against Verification below.

### Verification

Reconcile the fixed input claims, their exact source text and the actual report
and ledger. This is claim-evidence self-check, not artifact-quality acceptance.

- Every input claim has an original, neutral restatement, verdict, confidence,
  cited evidence, counterevidence and relevant context; no inconvenient or
  unverifiable claim was dropped.
- Originals match source claims byte-for-byte, including punctuation, Unicode,
  apostrophes, quotes, dashes, spacing, numbers and capitalization. Compound
  claims retain their whole original and an explicit subclaim mapping. A
  paraphrase or uncertain artifact transcription is not claimed as an exact copy.
- Verdicts use `supported` / `refuted` / `partly true` / `unverifiable` and track
  credibility. A single B-source affirmation is not promoted to supported.
  Two independent A/B sources or a directly settling primary support a stable
  verdict; one primary does not masquerade as two independent confirmations.
- Load-bearing origins are traced; shared-origin echoes are not counted twice.
  Counterevidence was searched per claim, not merely per topic. Literal and
  contextual readings are distinguished when a literal reading is a strawman.
- "None found" is bounded by the search performed; "unverifiable" states what
  was searched, why evidence is missing and where it might live. All sources
  carry URL/id, publisher/date and reliability/credibility scores.
- Downstream-QA-bound work wrote the complete Output ledger at the requested
  durable path, default filename `claim-ledger.md`, and named it in the report.
  Inspect that file, not a one-line summary: all claims, verdicts, confidence,
  sources, scores, counterevidence and open gaps must be there.
- Artifact inspection stayed limited to exact claims and context; no craft,
  rendering, mechanical, completeness or artifact-vs-brief verdict was produced.

Report missing ledger/evidence as unmet or unknown, not caller acceptance or a
self-score. An exact-copy repair or in-scope evidence correction stays in
Build within remaining budget. Changed claims, a topic survey or expanded
source hunt needs this workflow's Plan and agreement;
preserve originals and prior budget.

### Handoff

Build ends, in the same turn, with the self-check against this workflow's
Verification, and the reply carries what it found unmet or unknown; the
kernel's Build section says how the findings are delivered. Keep this workflow
for the unit; another kind of question is another agreed unit with its own
workflow, never a silent switch.
