---
name: script-storyboard
description: >-
  Storyboard text: shots or units with stable IDs, visual intent, transitions
  and exact narration, dialogue or on-screen text, for a video producer; holds
  the inputs and rules for writing, editing or analyzing one, with the
  kernel's procedure for the operation. Not drawn frames, narration alone, a
  screenplay, a comic script or a slide script.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, script, storyboard]
---

<ReadBeforeWork>

When executing the storyboard script rules as Writer, require the full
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

# Storyboard

Writer's workflow for one deliverable: a storyboard script. The kernel's Write,
Edit and Analyze procedures apply; this workflow holds the storyboard's inputs
and rules for each operation. Apply the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not
storyboard craft.

Every storyboard script job also requires the `script-production` technic: load
`skill_view(name="script-production")` unless its full body is in the current
context. If `skill_view` returns unchanged without the earlier body, recover
it with `read_file` on
`${HERMES_SKILL_DIR}/../../technic/script-production/SKILL.md`, following
`next_offset`. It holds what every script kind shares, including who asked and
what goes back; this workflow holds what the storyboard adds.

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

Your check of a storyboard, on top of the kernel's `<QualityAssurance>` and the
technic's checks: must-pass evidence and named defects, no numeric rating.

- Usable craft: each supplied unit's visual, words and transition convey the
  intended progression and map to the producer's fields.
- Defect to repair: a transition contradicts the preceding state, or unapproved
  units or IDs replace the supplied sequence. Quote the unit IDs involved.
- The consumer representation is the actual one: do not assume every media tool
  consumes a multi-unit storyboard.

## Write

Describe the requested shots/units with stable IDs and the producer's fields.
Separate visible action/framing, transition intentions and timing targets from
exact narration, dialogue and on-screen text. A supplied visual reference guides
only the agreed aspects; an unseen image cannot be described as inspected.

Track movement, objects and speaker/scene relationships across the sequence.
Do not force a shot count, cuts or camera moves where the request is continuous.
Mark timing as a target unless real evidence establishes it.

QA: unit order and required transitions are coherent, exact text is isolated,
and source/production requirements are explicit. A text storyboard is not drawn
frames, rendered footage or proof that a particular generation tool accepts a
multi-shot plan. Return unsupported production requirements to whoever asked,
said plainly.

### Craft Decisions

Map each stable unit ID to intended visual content, exact spoken content (or
explicit silence) and the reason the next unit follows. A transition should
preserve an object, reveal a consequence or make an approved change legible.
If crucial information is visual-only, place it in approved speech or the
required descriptive plan; identify meaningful sound and its source there too.
Use only supplied fields. Accessibility planning does not invent a renderer
contract or authorize caption files, recording or a new description track.

### Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: a fictional demo uses S10 then S20, each with visual,
narration and transition fields. S10 shows a hand pressing a switch; S20 shows
the lamp that switch turns on. No other action or sound is specified. A neutral
narrator must convey that relationship without requiring the viewer to see it.
Creative-fiction allowance: wording for the supplied demo, no new device claims.
Draft in the supplied fields:
```text
S10 | Visual: A hand presses the switch. | Narration: This switch turns on the lamp.
S10 | Transition: Follow the switch's effect to the lamp in S20.
S20 | Visual: The lamp lights. | Narration: The lamp is now on. | Transition: End.
```
Rationale: S10 names the object and its function; S20 confirms the visible
result. The transition has a causal reason without specifying a cut or effect.
Retain: the repeated "lamp" prevents an unclear referent after the visual change.
Counterexample: narration "Now this happens" with the same visuals leaves the
essential result inaccessible; a decorative zoom does not repair that omission.
QA: trace switch/action/result across S10 and S20 and quote their speech fields;
compare all fields to the supplied plan. No sound was supplied, so none is added.
Duration, transition execution and accessibility of produced media remain
unverified; inspectable script relationships are not production measurements.

LOCAL adaptation; upstream has no specialized storyboard guide. Selectively use
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope,
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing, and
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for supplied voice and selective changes.
[W3C media guidance](https://www.w3.org/WAI/media/av/) supports early description and meaningful-audio planning.
No source adds personal anecdotes or production grants.
Japanese review follows the `writing-tools:japanese-writing` workflow.

## Edit

Identify the exact shots/fields the edit covers. Preserve stable IDs and the
approved spatial/action relationships outside that scope. Do not turn a
continuous passage into a cut sequence just to simplify the text.

Keep dialogue, narration and display text separate from framing, transition
and timing notes. A shot removed from the plan leaves a retired-ID record;
dependent references must be resolved without silent renumbering.

QA: the revised sequence is coherent and its exports match the master. Changed
text/direction does not update footage, transition timing or existing proof
frames; flag those downstream checks instead of claiming the video corrected.

### Craft Decisions

Check the edited unit's intended visual, speech and transition cause against
its stable ID and neighbors. Fix only the authorized field, not the shot design.
If a shortened line strands crucial information in visuals, restore it within
authorized speech or flag a change to the required descriptive plan for approval.
Keep meaningful sound/source and speaker identity in their approved roles.
A no-op is valid when the mapping already works; do not invent transitions,
renderer fields or caption files to make the plan appear production-complete.

### Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: fictional S10 shows a hand pressing a switch; S20 shows its
lamp lighting. Narrator voice is neutral. S10's transition follows the switch's
effect to S20; S20 ends the sequence. Only S20 narration may change to name the
result for listeners without the image. All visual/transition fields are protected.
Creative-fiction allowance: these demo words, not additional device behavior.
Original S20 narration: "Now this happens."
Revised field:
```text
S20 | Narration: The lamp is now on.
```
Rationale: "lamp" and "on" make the result available in speech without adding
a camera move or rewriting S10. Existing causal transition and IDs remain intact.
Retain: the supplied transition already explains why S20 follows S10; leave it.
If the result is already conveyed in approved description, keep suitable silence
rather than forcing speech into every unit solely for symmetry.
Counterexample: "The lamp is safer now" adds an unsupported benefit, not clarity.
QA: compare the changed speech to S20's visual and S10's cause; quote retained
IDs and transition fields. Required exports follow only the revised exact words.
Duration, transition execution and production accessibility remain unverified;
textual mapping evidence does not update footage or an existing audio track.

LOCAL adaptation; upstream has no specialized storyboard-edit guide. Use
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for selective changes and supplied voice,
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope, and
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing.
[W3C media guidance](https://www.w3.org/WAI/media/av/) supports planning essential visual and meaningful-audio information.
No personal anecdotes or production grants are imported.
Japanese review follows the `writing-tools:japanese-writing` workflow.

## Analyze

Anchor sequence, action and transition observations to actual shot IDs and
fields. Separate stated timing and camera intentions from evidence that a
rendered sequence performs them. Read supplied reference material only for the
aspects the question actually asks about.

Compare exact-text boundaries and producer fields when assessing usability.
No tool is assumed to accept a multi-shot script merely because it can generate
one clip. Missing footage cannot be replaced with an imagined viewing verdict.

QA: conclusions reflect the inspected text and known production contract.
An analysis is not a new storyboard, rendered frames or permission to edit
the source sequence, create media or certify continuity in an unseen video.

### Craft Decisions

Trace each stable ID's intended visual, spoken information and transition
cause. If a result lacks its setup, quote the adjacent fields and explain the
missing relationship rather than inventing a new shot to connect them.
Check crucial visual information against required speech/descriptive-plan
coverage, including meaningful sound sources and speaker identity when present.
Give findings without replacement units; accessibility planning is not a
renderer contract, caption-file task or proof of actual transition execution.

### Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: fictional S10 shows a hand pressing a switch; S20 shows the
lamp it turns on. Neutral narration must convey the result without sight.
The supplied transition follows that switch's effect to S20, then ends. No
sound, descriptive plan or footage is supplied. Review essential information.
Creative-fiction allowance: this demo's actions, not new device capabilities.
Supplied draft:
```text
S10 | Visual: A hand presses the switch. | Narration: This switch turns on the lamp.
S10 | Transition: Follow the switch's effect to the lamp in S20.
S20 | Visual: The lamp lights. | Narration: Now this happens. | Transition: End.
```
Finding: S20's "Now this happens" leaves the actual result in the visual field.
Evidence: S10 explains the switch's function but S20 never names the observed
state in speech. Consequence: a listener can infer, but cannot confirm, success.
Rationale: causal sequence and nonvisual result coverage are separate textual criteria.
Retain: S10's transition identifies why S20 follows; no new camera move is needed.
Counterexample: if an approved descriptive plan conveys S20's result, silence
can be appropriate; speech in every unit is not a universal requirement.
QA: cite both IDs/fields and the audience requirement; source stays unchanged.
Duration, actual transition and produced accessibility remain unverified.

LOCAL adaptation; upstream has no specialized storyboard-analysis guide. Use
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for selective judgment and supplied voice,
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope, and
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing.
[W3C media guidance](https://www.w3.org/WAI/media/av/) supports early essential-visual and meaningful-audio planning.
No personal anecdotes or production grants are imported.
Japanese review follows the `writing-tools:japanese-writing` workflow.
