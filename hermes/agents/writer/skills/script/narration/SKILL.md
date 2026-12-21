---
name: script-narration
description: >-
  Narration script: plain words for a listener, usually read aloud by a speech
  consumer, with no scene table; holds the inputs and rules for writing,
  editing or analyzing one, with the kernel's procedure for the operation. Not
  a screenplay, storyboard, comic script or slide script.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, script, narration]
---

<ReadBeforeWork>

When executing the narration script rules as Writer, require the full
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

# Narration

Writer's workflow for one deliverable: a narration script. The kernel's Write,
Edit and Analyze procedures apply; this workflow holds the narration's inputs
and rules for each operation. Apply the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not
narration craft.

Every narration script job also requires the `script-production` technic: load
`skill_view(name="script-production")` unless its full body is in the current
context. If `skill_view` returns unchanged without the earlier body, recover
it with `read_file` on
`${HERMES_SKILL_DIR}/../../technic/script-production/SKILL.md`, following
`next_offset`. It holds what every script kind shares, including who asked and
what goes back; this workflow holds what the narration adds.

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

Your check of a narration, on top of the kernel's `<QualityAssurance>` and the
technic's checks: must-pass evidence and named defects, no numeric rating.

- Usable craft: spoken order establishes referents before depending on them and
  preserves essential qualifications without dense nesting.
- Defect to repair: "choose this" depends on an unseen selector, or a
  simplification drops a critical condition. Quote the line and the lost
  condition.

## Write

Write for the intended listener using the supplied content and pronunciation
requirements. Plain narration can be a continuous spoken text; do not add a
scene table, stage directions or a CTA merely because it is a script.

For a consumer reading the whole file aloud, deliver words only: no title,
speaker label, fence or bracketed pause note. Keep pronunciation/delivery
instructions in separate production notes unless the producer explicitly
defines a supported non-spoken field. Do not invent SSML or voice IDs.

If several speakers or sections require separate files, agree on those units
and map exact text to each output. Use the actual consumer's limits; do not
silently split a long narration into extra synthesis jobs. A timing target may
guide writing but needs real performance evidence before claiming duration fit.

QA: spoken payload contains only intended words and matches the approved text;
notes are not input to speech. A text that passes your check is not listening,
synthesis, pronunciation verification, voice likeness or an exact timing
guarantee.

### Craft Decisions

If a pronoun needs a picture to identify its object, name that object before
using the pronoun. Order words by what the listener knows at that moment.
If nested qualifications delay the instruction, separate eligibility from
action while retaining every condition, exception and degree of certainty.
Keep a useful orientation or deliberate pause; brevity is not a preamble ban.
Put meaningful sound/silence intentions in notes, not in a words-only file.

### Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: a fictional library tutorial for adult members; the blue
return box is for books borrowed at this branch only. Its lid must be open
before insertion. The approved action is to put eligible books in that box.
Voice is calm and direct; no image, audio or duration evidence is supplied.
Creative-fiction allowance: wording within this scenario, not new policies.
Draft, exact spoken payload:
```text
The blue return box is for books borrowed at this branch only.
When its lid is open, put those books in the box.
```
Rationale: naming the box establishes the referent for "its"; the branch
restriction remains attached to the books rather than becoming a general rule.
Retain: "at this branch only" is necessary repetition of scope, not clutter.
Counterexample: "Put them here" depends on an unseen gesture; "Return any
book" invents eligibility. Neither is a useful shortcut for this listener.
QA: quote the named object and both conditions against the supplied material;
compare the exact payload with the speech input and keep any notes separate.
This example has no notes to export. Duration and read-aloud performance are
unverified; textual referent tracing is craft evidence, not a listening test.

LOCAL adaptation; upstream has no specialized narration guide. Selectively use
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope,
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing, and
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for supplied voice and selective changes.
[W3C media guidance](https://www.w3.org/WAI/media/av/av-content/) supports naming visual referents;
[BBC radio drama](https://www.bbc.co.uk/writers/resources/tips-and-advice/writing-radio-drama) supports meaningful sound/silence, not a universal preamble ban.
These are craft sources, not personal anecdotes.
Japanese review follows the `writing-tools:japanese-writing` workflow.

## Edit

Keep the requested voice, meaning, qualifications and protected words while
changing only the authorized text. A plain speech file remains words only;
do not insert labels, Markdown fences or directions such as a pause annotation.
Put instructions outside the spoken payload in production notes.

Update required raw exports consistently with the master. Do not silently split
or reorder approved sections to fit a consumer limit. A changed line can
invalidate existing audio, subtitle or duration evidence even if it is shorter.

QA: compare the exact old/new words and all requested exports; untouched
sections remain intact. The revision needs approval of this version again, and
production approval stays with the media agent that owns it; do not claim the
old audio/timing now matches the new text.

### Craft Decisions

Within authorized wording, name an object before a pronoun if the listener
would otherwise need a picture. Do not infer a referent absent from the source.
Split nested qualifications only when their attachment becomes clearer; retain
scope, exceptions and uncertainty beside the action they govern.
Keep effective rhythm and useful orientation. A no-op is valid when there is
no listener benefit within scope; shorter does not automatically mean clearer.

### Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: fictional library narration N10; a blue return box accepts
books borrowed at this branch only, and insertion requires its lid to be open.
The calm, direct voice and branch restriction are protected. Only N10's wording
may change; no new sections, policies or media. No timing evidence is supplied.
Creative-fiction allowance: this approved scenario, not factual library advice.
Original N10: "When it is open, put books borrowed at this branch only here."
Revised N10, exact spoken payload:
```text
The blue return box is for books borrowed at this branch only.
When its lid is open, put those books in the box.
```
Rationale: the original opening lacks an audible referent; naming box and lid
resolves it while keeping eligibility separate from the insertion condition.
Retain: "at this branch only" remains exact. If the source already names the
box and lid clearly, retain that wording rather than applying this split again.
Counterexample: "Put any books in the box" drops both protected restrictions.
QA: compare N10 old/new referents and conditions, confirm untouched units and
required exports against the master, and keep production notes out of speech.
Duration and read-aloud performance remain unverified; textual clarity does
not prove the revised words fit old audio or authorize a new synthesis job.

LOCAL adaptation; upstream has no specialized narration-edit guide. Use
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for selective changes and supplied voice,
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope, and
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing.
[W3C media guidance](https://www.w3.org/WAI/media/av/av-content/) supports naming visual referents;
[BBC radio drama](https://www.bbc.co.uk/writers/resources/tips-and-advice/writing-radio-drama) supports meaningful pauses, not blanket preamble removal.
No personal anecdotes are imported.
Japanese review follows the `writing-tools:japanese-writing` workflow.

## Analyze

Quote the words supporting observations about explanation, voice or flow.
For consumer-fit questions, check whether the intended speech file contains
only spoken words and whether supplied notes/exports agree with the master.
Missing files limit only conclusions that need them.

Distinguish the reader's interpretation of text from an actual voice performance.
No listening, pronunciation, synthesis or exact-duration claim follows from
punctuation or character count alone. Existing timing needs a matching version.

QA: observations answer the question and identify the relevant text. The report
needs no replacement narration or raw speech export, and cannot authorize a
take, script rewrite, subtitle update or voice selection.

### Craft Decisions

Trace audible order: does a pronoun have a named object before it, or does
understanding require a picture? Quote the missing/competing referents rather
than guessing the intended object. For nested qualifications, identify which
action each condition constrains and the consequence of ambiguous attachment.
Report effective orientation and pacing as well as defects. Text inspection
does not establish a read-aloud result; give findings without replacement words.

### Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: fictional tutorial N10; a blue return box accepts books
borrowed at this branch only, and insertion requires its lid to be open.
Voice is calm and direct. No image, raw export, notes or timing evidence is
available. Review question: can a listener identify the action and conditions?
Creative-fiction allowance: the tutorial's scenario, not real library policy.
Supplied draft N10:
```text
When it is open, put books borrowed at this branch only here.
```
Finding: N10's "it" and "here" have no named object in the supplied speech.
Evidence: the material identifies the blue return box and its lid; the line
names neither. Consequence: a listener must infer both the destination and
what must be open. The words retain branch eligibility but not a clear action.
Rationale: report this referent gap, not a replacement narration or extra unit.
Retain: "borrowed at this branch only" accurately limits the eligible books;
its length is not itself a defect. Useful orientation should not be cut by rule.
Counterexample: if earlier inspected speech named the box and lid, the pronoun
could work; check that context before reporting the same finding elsewhere.
QA: anchor the finding to N10 and its exact quotes. Export equality is
unverified because no export was supplied; do not treat the report as one.
Duration, pronunciation and read-aloud performance remain unverified; source unchanged.

LOCAL adaptation; upstream has no specialized narration-analysis guide. Use
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for selective judgment and supplied voice,
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope, and
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing.
[W3C media guidance](https://www.w3.org/WAI/media/av/av-content/) supports checking visual-dependent referents.
No personal anecdotes or production checks are imported.
Japanese review follows the `writing-tools:japanese-writing` workflow.
