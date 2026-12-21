---
name: script-slides
description: >-
  Slide script: on-screen wording, spoken narration and notes bound to each
  slide or page ID, for a presenter or a speech consumer; holds the inputs and
  rules for writing, editing or analyzing one, with the kernel's procedure for
  the operation. Not a written slide outline with no speech contract, which is
  a document, nor narration alone, a storyboard, a screenplay or a comic
  script.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, script, slides]
---

<ReadBeforeWork>

When executing the slide script rules as Writer, require the full
`writer-pipeline` kernel, this workflow and the `script-production` technic in
the current context. Load a missing kernel with
`skill_view(name="writer-pipeline")`; a past load or summary is not its body.
Re-evaluate the operation, subject and selected workflow on each turn and
before a scope-changing action. Reuse bodies still present; reading does not
restart a released unit, expand a grant or replace protected text.
If `skill_view` returns unchanged without the earlier body, use `read_file` on
`${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for the kernel,
`${HERMES_SKILL_DIR}/../../technic/script-production/SKILL.md` for the
technic, or the canonical document under this workflow for its own
instructions. Follow `next_offset` to complete a truncated read; never evade
dedup with alternate paths or artificial ranges. If a required body remains
unavailable, stop the affected action and report it.

</ReadBeforeWork>

# Slides

Writer's workflow for one deliverable: a slide script. The kernel's Write, Edit
and Analyze procedures apply; this workflow holds the slide script's inputs and
rules for each operation. Apply the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not slide
script craft.

Every slide script job also requires the `script-production` technic: load
`skill_view(name="script-production")` unless its full body is in the current
context. If `skill_view` returns unchanged without the earlier body, recover
it with `read_file` on
`${HERMES_SKILL_DIR}/../../technic/script-production/SKILL.md`, following
`next_offset`. It holds what every script kind shares, including who asked and
what goes back; this workflow holds what the slide script adds.

## Inputs

What a script adds to the kernel's common inputs, per operation. A field marked
required must be supplied; the others apply when they matter. The format is
this workflow.

**Write**

- `audience` (required): end reader, viewer or listener and relevant prior
  knowledge.
- `purpose` (required): what the piece should convey or enact; no compulsory
  hook or CTA.
- `producer_format`: actual consumer, required fields, units and file
  representation; clarify missing requirements that determine usability.
- `source_story`: approved story, outline, scene inputs or existing material;
  identify fiction versus factual narration.
- `speakers`: known speaker identities and writing voices; not a voice-engine
  grant or an invented registered voice ID.
- `duration`: requested duration or timing range, target versus hard
  requirement, and any existing timing evidence.
- `unit_limits`: released page, panel or scene counts or per-unit text limits
  with units; not universal defaults.

**Edit**

- `target_units`: units or fields to change; preserve everything not named.
- `producer_format`: the consumer's actual field, ID and file contract,
  including any approved format changes.
- `speakers`: known speaker roster and explicitly requested voice or identity
  changes.
- `duration`: requested timing target or hard bound and existing evidence;
  editing text is not retiming media.
- `unit_limits`: actual requested counts or per-unit limits with units.

**Analyze**

- `producer_format`: actual expected fields, unit IDs, order and file
  representation when assessing usability.
- `unit_limits`: known per-unit count or text constraints with units; not
  inferred from genre.
- `timing_evidence`: supplied timing evidence and the exact script version it
  covers, if relevant.

## Own checks

Your check of a slide script, on top of the kernel's `<QualityAssurance>` and
the technic's checks: must-pass evidence and named defects, no numeric rating.

- Usable craft: the spoken explanation supplies the essential relationship in a
  chart or slide without merely reading every label.
- Defect to repair: the meaning depends solely on "as you can see here", or the
  words contradict the visible message. Quote the spoken field and the slide ID.

## Write

Bind each unit to the actual slide/page ID. Separate on-screen wording from
speaker narration and staging notes; the presenter need not read the visible
text word for word. A written slide outline with no production speech contract
is a document, not this format.

Preserve factual claims, chart definitions and any supplied slide order. Spoken
bridges must not imply unseen evidence or add a recommendation the brief never
approved. No fixed number of points per slide or universal speaking-rate rule.

QA: narration and on-screen text agree, page mappings are unambiguous and notes
cannot leak into rendered/spoken text. This is not an implemented deck; layout,
live timing and presentation performance require evidence from the producer.

### Craft Decisions

Use the visible message to orient the audience and speech to explain its
meaning, evidence or qualification. Do not mechanically read every label/number.
If "as you can see" carries the only chart relationship, name the compared
measure, direction and relevant scope orally so the listener can follow it.
Keep needed caveats in audience-facing words, not solely in presenter notes.
Choose a spoken bridge only when the supplied next slide warrants it; no
forced slide count, conclusion-first order or time-per-slide prescription.

### Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: slide SL10 is a fictional branch survey. Visible message:
"Shorter waits in the sample"; chart shows median wait, April 8 minutes and
May 5 minutes at East branch only. The brief says the cause is unknown.
A neutral presenter must explain the relationship; no next slide is supplied.
Creative-fiction allowance: presentation wording, not extra data or causes.
Draft, mapped to SL10:
```text
Visible: Shorter waits in the sample
Spoken: In this East branch sample, the median wait fell from eight minutes
in April to five in May. The survey does not establish why.
Notes: Chart values and month labels stay with the supplied slide.
```
Rationale: speech supplies the meaningful comparison and its evidential limit;
it does not read all chart furniture or imply a service-wide improvement.
Retain: the short visible message works with the spoken scope; do not expand
it into the whole paragraph merely to eliminate all division of roles.
Counterexample: "This proves the new system works" invents a system and cause.
QA: compare SL10's spoken measure/months/values/scope with the supplied chart
and quote the cause caveat. Notes are not speech; raw exports must match only
the spoken words. Duration and rendered readability remain unverified.

LOCAL adaptation; upstream has no specialized slide-script guide. Selectively use
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope,
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing, and
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for supplied voice and selective changes.
[W3C media guidance](https://www.w3.org/WAI/media/av/av-content/) supports integrating essential chart information in speech.
No personal anecdote or caption production is imported.
Japanese review follows the `writing-tools:japanese-writing` workflow.

## Edit

Edit the named page IDs and narration/display fields. Keep existing page IDs
and notes that are outside scope. An approved reorder needs updated references
to pages without silently re-identifying the consumer's slide assets.

Keep on-screen claims and narration consistent, including numbers and caveats.
Do not hide a removed qualification in a note the audience will never hear or
see. Update required speech exports when the corresponding narration changes.

QA: compare visible/spoken fields and mappings with the original and supplied
slides. Notes remain non-verbatim. The edit does not rebuild the deck, update
audio, or establish that a previous presentation duration remains valid.

### Craft Decisions

Within the named narration field, replace a visual-only referent with the
supplied chart relationship if listeners otherwise cannot follow the point.
Name measure, comparison and scope without reading every label/number; keep
the key caveat audible rather than hiding it in a production note.
Leave effective visible messages and bridges intact. A no-op is valid when
speech already complements the slide; do not impose fixed counts or timing.

### Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: fictional SL10, "Shorter waits in the sample"; chart shows
median wait at East branch only, April 8 minutes and May 5 minutes. Cause is
unknown. Only neutral narration may change to explain the chart without sight.
Visible text, ID, chart and notes are protected; no next slide is supplied.
Creative-fiction allowance: phrasing these sample data, not new findings.
Original narration: "As you can see, it fell. We do not know why."
Revised SL10 spoken payload:
```text
In this East branch sample, the median wait fell from eight minutes in April
to five in May. We do not know why.
```
Rationale: naming measure, values and months replaces the gesture-dependent
"it" while the source's cause caveat stays audible and unchanged.
Retain: the visible message orients the audience; do not rewrite protected text.
If speech already names the relationship, keep it rather than reciting it again.
Counterexample: removing "sample" or asserting a cause broadens the evidence;
adding a transition to a nonexistent next slide invents presentation structure.
QA: compare SL10 old/new speech against chart definitions and the cause caveat;
confirm visible fields, notes and IDs unchanged and required raw exports equal
the revised speech. Duration and rendered readability remain unverified;
wording edits do not refresh old audio or prove live presentation fit.

LOCAL adaptation; upstream has no specialized slide-script-edit guide. Use
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for selective changes and supplied voice,
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope, and
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing.
[W3C media guidance](https://www.w3.org/WAI/media/av/av-content/) supports integrating essential chart information in speech.
No personal anecdote or caption production is imported.
Japanese review follows the `writing-tools:japanese-writing` workflow.

## Analyze

Read the mapped page IDs and separate visible text, spoken narration and notes.
Explain alignment, repetition or transitions using the actual fields. If slides
are unavailable, limit observations about their visible appearance rather than
pretending the script proves the rendered layout.

Check factual qualifications across visible/spoken text where evidence permits.
Page count or an intended speaking rate does not establish actual talk duration.
Compare both versions when requested without editing the deck or the script.

QA: findings identify the relevant page/field, distinguish observation from
interpretation and answer the question. The report needs no new slides, speaker
notes or narration payload and is not approval to render or present.

### Craft Decisions

Inspect the division between visible message, spoken explanation and notes.
If a chart relationship exists only in the visual field, name the information
missing from speech and its consequence for a listener without the slide.
Do not demand every label/number aloud: identify the meaningful comparison,
scope and caveat needed for this purpose. A presentation may use deliberate
repetition; assess its function rather than enforcing a fixed slide/time count.
Give findings without replacement narration or changes to the mapped slide IDs.

### Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: fictional SL10, "Shorter waits in the sample", charts East branch
median wait: April 8 minutes, May 5 minutes. Cause unknown. A neutral presenter must
explain the relationship without sight. Only script/chart data, no rendered deck.
Creative-fiction allowance: these sample data, not a real survey or new causes.
Supplied draft:
```text
SL10 | Visible: Shorter waits in the sample
SL10 | Spoken: As you can see, it fell. We do not know why.
SL10 | Notes: Chart shows East branch only, April 8 minutes, May 5 minutes.
```
Finding: SL10's "it fell" does not name the measure or comparison in speech.
Evidence: branch/month/value information exists only in chart material and
notes. Consequence: a listener without the chart cannot identify what changed.
Rationale: this is missing spoken explanation, not a request to read all labels.
Retain: "We do not know why" accurately preserves the unknown cause; the
visible message is not defective simply because it is shorter than narration.
Counterexample: if earlier supplied speech establishes the same comparison,
brief reference may suffice. Do not infer such context from an unseen slide.
QA: quote SL10's fields against the audience requirement; source and IDs unchanged.
Duration/rendered readability are unverified, not failed. No new notes or payload.

LOCAL adaptation; upstream has no specialized slide-script-analysis guide. Use
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for selective judgment and supplied voice,
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope, and
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing.
[W3C media guidance](https://www.w3.org/WAI/media/av/av-content/) supports making essential chart information audible.
No personal anecdote or caption production is imported.
Japanese review follows the `writing-tools:japanese-writing` workflow.
