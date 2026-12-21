---
name: script-comic
description: >-
  Comic script: pages and panels with addressable IDs, action for an artist
  and exact lettering in separate fields; holds the inputs and rules for
  writing, editing or analyzing one, with the kernel's procedure for the
  operation. Not narration, a storyboard, a screenplay or a slide script, and
  not artwork.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, script, comic]
---

<ReadBeforeWork>

When executing the comic script rules as Writer, require the full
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

# Comic

Writer's workflow for one deliverable: a comic script. The kernel's Write, Edit
and Analyze procedures apply; this workflow holds the comic's inputs and rules
for each operation. Apply the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not comic
craft.

Every comic script job also requires the `script-production` technic: load
`skill_view(name="script-production")` unless its full body is in the current
context. If `skill_view` returns unchanged without the earlier body, recover
it with `read_file` on
`${HERMES_SKILL_DIR}/../../technic/script-production/SKILL.md`, following
`next_offset`. It holds what every script kind shares, including who asked and
what goes back; this workflow holds what the comic adds.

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

Your check of a comic script, on top of the kernel's `<QualityAssurance>` and
the technic's checks: must-pass evidence and named defects, no numeric rating.

- Usable craft: supplied panels, speakers, visible beats and words have
  complementary roles, and stable IDs remain usable.
- Defect to repair: an essential story beat disappears between panels, or
  dialogue is assigned to the wrong speaker. Quote the panel IDs and fields.

## Write

Use the released page/panel structure, cast and required lettering fields.
Each panel needs an addressable ID and the information its artist actually
needs: action and speakers, with exact dialogue/captions in separate fields.
Describe observable action rather than relying on prose that cannot be staged.

Keep character knowledge, props and spatial/story continuity consistent across
panels. Express only the approved story freedom; a knowledge comic's factual
claims still need sources. Do not force a fixed panel count, arc or final CTA.

Honor supplied balloon/lettering limits. Without rendered panels, text length
and descriptions do not prove balloon fit, visual readability or a successful
image-generation result. Do not generate character art or choose a renderer.

QA: IDs/order, speaker attribution and verbatim lettering match the brief;
action can be understood without confusing directions with printed text.
Actual visual fit and production results remain separately verifiable.

### Craft Decisions

Give each supplied panel an actionable visible beat: who does what with which
object. If several successive actions cannot share the requested panel, flag
the structural conflict instead of silently adding panels or shrinking text.
Let the visual field carry position/action and dialogue carry the speaker's
response; repeat visual information only when essential to comprehension.
If accessibility requires a descriptive plan, map essential visuals there;
do not make every character narrate every visible detail to the audience.

### Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: approved panels P10 then P20, with action/speaker/dialogue
fields. Mina, terse, needs a key; Jo, courteous, hands Mina the key in P10.
Mina unlocks the door in P20. Approved lines: Jo offers the key politely;
Mina acknowledges it briefly. No other cast, props or facts are supplied.
Creative-fiction allowance: dialogue for these beats, not a new motive or event.
Draft in the supplied fields:
```text
P10 | Action: Jo hands Mina the key. | Speaker: Jo | Dialogue: Here you are.
P20 | Action: Mina unlocks the door. | Speaker: Mina | Dialogue: Thanks.
```
Rationale: the handoff motivates the next panel's unlock; each speaker has an
identifiable role without explaining the drawn action in full a second time.
Retain: Mina's brief acknowledgment fits the supplied voice; it needs no speech
about gratitude. The key must remain explicit in P10's action for the artist.
Counterexample: "Jo hands over hope" does not specify the drawable handoff;
inventing a lost-key backstory to explain it would exceed this fiction grant.
QA: trace P10's key to P20, quote each speaker's field and check panel order
against the supplied structure. Lettering fit remains unverified without art;
textual beat inspectability is not a rendered-panel or audience-response test.

LOCAL adaptation; upstream has no specialized comic guide. Selectively use
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope,
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing, and
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for supplied voice and selective changes.
The visible-beat/lettering distinction is LOCAL comic craft, not a renderer rule.
These sources do not impose fixed counts or personal anecdotes.
Japanese review follows the `writing-tools:japanese-writing` workflow.

## Edit

Apply changes to the named page/panel IDs and fields. Preserve speaker identity,
lettering and action not included in the request. If removing a panel, retain
its retired ID in the structural record; do not compact or reuse panel IDs.

Re-read neighboring panels for continuity and references to removed material.
Keep artist directions separate from exact lettering. A shortening request
does not authorize a new joke, factual claim or character motivation.

QA: compare changed and untouched panels, protected text, attribution and
required limits. Rendered balloon fit and existing art compatibility remain
unverified without the corresponding evidence; this edit produces no new art.

### Craft Decisions

Within named fields, clarify the visible beat or speaker without altering the
supplied panel structure. A wording edit cannot add panels to stage extra actions.
If dialogue repeats the whole action, shorten only authorized repetition;
retain essential information in the visual/descriptive plan or required speech.
If shortening would erase character voice or required lettering, retain it or
report the scope conflict. A no-op is preferable to a new joke or motive.

### Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: fictional panels P10 then P20. Jo hands Mina the key in P10;
Mina unlocks the door in P20. Jo is courteous, Mina terse. Only Jo's P10 dialogue
may be shortened; all IDs, actions, speakers and P20's "Thanks." are protected.
Creative-fiction allowance: wording of this handoff, no new props or backstory.
Original P10 dialogue: "Here is the key that I am handing to you."
Revised fields, with unchanged neighboring panel shown for context:
```text
P10 | Action: Jo hands Mina the key. | Speaker: Jo | Dialogue: Here you are.
P20 | Action: Mina unlocks the door. | Speaker: Mina | Dialogue: Thanks.
```
Rationale: P10's action already supplies the visible handoff; the shorter line
keeps Jo's courtesy without making dialogue recite the artist's instructions.
Retain: P20 stays byte-for-byte unchanged. If "key" must be spoken for an
approved accessible adaptation, retain that information instead of trimming it.
Counterexample: replacing the handoff with a thrown key changes action and
relationship, even if it seems more dramatic; that is outside this edit.
QA: compare P10's dialogue and all protected fields; trace the same key into
P20. No panels were added, removed or renumbered. Verify any actual lettering
limit with its method, not by assuming that fewer words guarantee balloon fit.
Textual beat inspectability is checked; rendered art compatibility is unverified.

LOCAL adaptation; upstream has no specialized comic-edit guide. Use
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for selective changes and supplied voice,
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope, and
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing.
Visual beat versus lettering is LOCAL craft, not permission to modify artwork.
No fixed counts or personal anecdotes are imported.
Japanese review follows the `writing-tools:japanese-writing` workflow.

## Analyze

Use panel/page IDs and speaker/field quotations to discuss story structure,
dialogue, attribution or continuity. Evaluate producer requirements only when
the relevant contract is supplied; a bounded dialogue question needs no artwork.

A textual action description is not a rendered panel. Without images, do not
certify balloon fit, pose clarity, visual continuity or exact lettering in art.
Do not infer a panel's missing context from a desired story resolution.

QA: comparisons inspect both scripts; observations and proposed improvements
are distinct. The analysis report does not need its own panels, lettering or
replacement dialogue and never changes the target's IDs or approved story.

### Craft Decisions

Inspect whether each panel names a visible beat, its actor and the speaker of
each line. Distinguish essential visual information from dialogue's response
or subtext; repetition is a finding only when it impairs the requested purpose.
If several actions compete for a supplied panel, quote them and explain the
staging uncertainty, without drawing new panels or changing structure/IDs.
Give findings without replacement dialogue. Descriptive-plan coverage, when
required, is separate from whether the final lettering or pose works visually.

### Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: fictional P10 then P20; Jo hands Mina a key, then Mina
unlocks the door. Jo is courteous and Mina terse. Review only action clarity
and speaker attribution. No artwork or lettering limits are supplied.
Creative-fiction allowance: this handoff story, not real events or new motives.
Supplied draft:
```text
P10 | Action: Hope changes hands. | Speaker: Jo | Dialogue: Here you are.
P20 | Action: Mina unlocks the door. | Speaker: Mina | Dialogue: Thanks.
```
Finding: P10's "Hope changes hands" does not identify a drawable object/actor.
Evidence: the supplied material names Jo, Mina and the key, but P10's action
does not. Consequence: the artist must invent the handoff that enables P20.
Rationale: this is an action-field omission, not proof that Jo's line is weak.
Retain: "Here you are" and "Thanks" fit the supplied voices and attribution;
do not demand that both characters recite all visible information.
Counterexample: a poetic caption can use this phrase if action specifies the handoff.
QA: cite P10's field and compare it with P20 and the material; keep original
IDs, panel structure and words unchanged. No new panels or corrected lines.
Textual beat inspectability is unmet here; actual balloon fit, pose clarity
and production success remain unverified without the corresponding evidence.

LOCAL adaptation; upstream has no specialized comic-analysis guide. Use
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for selective judgment and supplied voice,
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope, and
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing.
Visible beat versus lettering is LOCAL craft, not an assumed image-tool contract.
No fixed counts or personal anecdotes are imported.
Japanese review follows the `writing-tools:japanese-writing` workflow.
