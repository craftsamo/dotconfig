---
name: script-screenplay
description: >-
  Screenplay: scenes with IDs, speakers, actor-readable action and exact
  dialogue for performers or a producer; holds the inputs and rules for
  writing, editing or analyzing one, with the kernel's procedure for the
  operation. Not narration, a storyboard, a comic script or a slide script.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, script, screenplay]
---

<ReadBeforeWork>

When executing the screenplay script rules as Writer, require the full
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

# Screenplay

Writer's workflow for one deliverable: a screenplay script. The kernel's Write,
Edit and Analyze procedures apply; this workflow holds the screenplay's inputs
and rules for each operation. Apply the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not
screenplay craft.

Every screenplay script job also requires the `script-production` technic: load
`skill_view(name="script-production")` unless its full body is in the current
context. If `skill_view` returns unchanged without the earlier body, recover
it with `read_file` on
`${HERMES_SKILL_DIR}/../../technic/script-production/SKILL.md`, following
`next_offset`. It holds what every script kind shares, including who asked and
what goes back; this workflow holds what the screenplay adds.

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

Your check of a screenplay, on top of the kernel's `<QualityAssurance>` and the
technic's checks: must-pass evidence and named defects, no numeric rating.

- Usable craft: observable action and permitted dialogue express the agreed
  scene and the supplied character voice.
- Defect to repair: exposition changes a protected motive, or an unobservable
  narrator comment replaces a needed filmable action. Quote the line and the
  action it displaces.

## Write

Use the supplied scene format, cast, setting and story scope. Identify scenes
and speakers consistently; separate action and delivery instructions from exact
dialogue. Fictional invention must stay within the approved character/world
freedom and must not become invented quotes or experiences of real people.

Connect entrances, actions, knowledge and consequences across scenes without
imposing a fixed act count or ending. Keep actor-readable directions distinct
from the lines intended to be spoken. Do not select voices or perform the work.

QA: scene IDs/order, speaker attribution and story continuity are clear; required
lines and constraints survive. Page counts or reading estimates do not certify
performed duration, emotional effect, staging feasibility or a finished film.

### Craft Decisions

Translate an approved intent into observable action or a choice in dialogue;
do not replace it with unfilmable commentary about what the audience must feel.
When subtext matters, let a supplied gesture and the line differ in what they
reveal. Do not invent a hidden motive, identity or biography to create depth.
Use distinct SUPPLIED voice: vocabulary and grammar, not invented accents.
If a line only tells another character facts both already know, consider the
approved action that carries that information instead; keep screenplay form.

### Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: scene SC10, INT. HALL - DAY; Ada wants Ben to stay but will
not ask directly. Ada holds the door open; Ben pauses at it. Ada speaks in
short questions, Ben in full, polite sentences. Both know he is leaving.
Creative-fiction allowance: dialogue for this intent and these actions only.
Draft in the supplied screenplay form:
```text
SC10 - INT. HALL - DAY
Ada holds the door open. Ben pauses at it.
ADA
Already?
BEN
Yes, I should go.
```
Rationale: Ada's question pressures the departure without stating her supplied
intent as exposition. Ben's complete sentence preserves the voice contrast.
Retain: the held door and pause carry subtext; do not replace them with an
explanation that Ada feels abandoned. No childhood or relationship is supplied.
Counterexample: "As you know, you are leaving" is exposition-as-dialogue here.
QA: compare action and speech with supplied intent/cast/voice, not real events.
Acting, emotional effect and duration remain unverified without performance.

LOCAL adaptation; upstream has no specialized screenplay guide. Selectively use
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope,
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing, and
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for supplied voice and selective changes.
[BBC radio drama](https://www.bbc.co.uk/writers/resources/tips-and-advice/writing-radio-drama) informs distinct voices and avoiding prose disguised as dialogue; visual action is LOCAL.
No conclusion-first opening or personal anecdote is imported.
Japanese review follows the `writing-tools:japanese-writing` workflow.

## Edit

Preserve the approved scene IDs, cast, voice and story constraints while
applying named changes. Separate changed dialogue from changed action so the
consumer can identify the scope; a tone edit does not authorize a new motive.

Check entrances, knowledge, props and consequences around the edited scenes.
Mark removed IDs in the structural record without recycling them. Conflicts
with required lines or continuity go back to whoever asked, said plainly, not
into invented backstory that makes the edit appear to work.

QA: read the full revision against the original, including untouched fields.
The script remains actor/producer-readable, but staging, acting and performed
duration have not been verified or changed by a wording edit.

### Craft Decisions

Preserve screenplay form and distinct SUPPLIED voice rather than smoothing
every character into the same grammar. Do not invent identity, accent or motive.
If action contains unfilmable commentary, replace it only when that field is
editable and the approved fiction supplies the observable action to express it.
If dialogue merely explains what both characters know, consider a scoped cut;
do not erase intentional evasion, hesitation or subtext. A no-op is legitimate.

### Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: SC10, INT. HALL - DAY. Ada wants Ben to stay without asking;
she holds the door open and Ben pauses at it. Ada uses short questions, Ben
full polite sentences. Both know Ben is leaving. Only Ada's dialogue is editable;
the action, scene heading and Ben's "Yes, I should go." are protected.
Creative-fiction allowance: Ada's line within that intent, no new biography.
Original Ada line: "As you know, you are leaving. Are you leaving already?"
Revised scene, retaining the supplied form:
```text
SC10 - INT. HALL - DAY
Ada holds the door open. Ben pauses at it.
ADA
Already?
BEN
Yes, I should go.
```
Rationale: removing shared-knowledge exposition lets the question and held
door carry Ada's supplied intent; Ben's contrasting voice is not standardized.
Retain: the pause and question support subtext; keep existing lines that do too.
Counterexample: "Ada remembers her father's departure" invents unfilmable backstory.
QA: compare the changed line with the intent and quote all untouched fields;
approved fiction is not a fabricated real quote. Acting/duration stay unverified.

LOCAL adaptation; upstream has no specialized screenplay-edit guide. Use
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for selective changes and supplied voice,
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope, and
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing.
[BBC radio drama](https://www.bbc.co.uk/writers/resources/tips-and-advice/writing-radio-drama) informs distinct voices and avoiding prose disguised as dialogue; visual subtext is LOCAL.
No conclusion-first opening or personal anecdote is imported.
Japanese review follows the `writing-tools:japanese-writing` workflow.

## Analyze

Describe scene structure, dialogue, character knowledge or continuity with
scene/field quotations. Distinguish scripted facts within a fictional world
from interpretations of motivation and from claims about real people.

For comparison, read both versions and use the requested criteria; do not
invent an ending or pick a winner when the question asks only for description.
Actor response, audience emotion and production feasibility are not established
by a compelling line in the text.

QA: the report's observations are grounded and its limits explicit. It needs
no new cast, dialogue or scene units, and it does not rewrite the screenplay
or claim a performed duration, casting decision or approved production.

### Craft Decisions

Compare action/dialogue with supplied intent; separate inferred subtext from
confirmed motives. Inspect distinct SUPPLIED voice without inventing biography.
If a character explains facts both speakers already know, quote the exposition
and explain its effect on the exchange, not an imagined audience reaction.
Preserve screenplay form; give findings without replacement lines or identities.
Unfilmable commentary can be a planning note, not sufficient staged action.

### Worked Example (Fictional, MATERIAL-COMPLETE)

Supplied material: SC10, INT. HALL - DAY; Ada wants Ben to stay without asking.
Ada holds the door open; Ben pauses at it. Both know he is leaving. Ada uses
short questions, Ben full polite sentences. Review dialogue against that intent.
Creative-fiction allowance: this scene's dialogue, not real quotes or new motives.
Supplied draft:
```text
SC10 - INT. HALL - DAY
Ada holds the door open. Ben pauses at it.
ADA
As you know, you are leaving. Are you leaving already?
BEN
Yes, I should go.
```
Finding: Ada's "As you know, you are leaving" states shared knowledge.
Evidence: the material says both know this; her following question already
addresses departure. Consequence: exposition delays the exchange's pressure.
Rationale: the finding concerns dialogue function, not Ada's psychology.
Retain: the door and pause support subtext; Ben's polite sentence fits his voice.
Counterexample: repetition can be an accusation if that intent is supplied, not guessed.
QA: quote SC10 and the intent/voice material; leave all source fields unchanged.
Acting, emotion and duration remain unverified; no replacement dialogue is delivered.

LOCAL adaptation; upstream has no specialized screenplay-analysis guide. Use
[revision-guide.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md) for selective judgment and supplied voice,
[writing-constitution.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md) for evidential scope, and
[genre-notes.md](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md) for conditional pacing.
[BBC radio drama](https://www.bbc.co.uk/writers/resources/tips-and-advice/writing-radio-drama) informs distinct voices and avoiding prose disguised as dialogue; visual subtext is LOCAL.
No conclusion-first opening or personal anecdote is imported.
Japanese review follows the `writing-tools:japanese-writing` workflow.
