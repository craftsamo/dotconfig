---
name: advise-speech
description: >-
  Advise speech: narration or registered character lines of up to 600
  characters in ja or en, and edits or analysis of spoken files, for directions
  and changes on audio-creator's speech leaves.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, speech]
---

<ReadBeforeWork>

When executing this workflow as Creator, on each inbound turn or completion and
before a change of procedure, subject or scope, require the full
`creator-pipeline` kernel and this workflow in the current context; reuse
full-body instructions only while present in the current context, never a past
load, preload or summary. Before work, including direct entry, load the kernel
if its full body is missing:

```text
skill_view(name="creator-pipeline")
```

The kernel's `<Propose>` or `<Revise>` procedure is the procedure this workflow
specializes. Loading instructions does not restart the job or grant anything.

If skill_view returns unchanged while the earlier body is unavailable, use
read_file on `${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for the kernel and
`${HERMES_SKILL_DIR}/SKILL.md` for this workflow. Follow next_offset until the
required body is complete. Do not evade dedup with alternate paths or
artificial ranges. If the body remains missing, stop the affected action and
report it.

</ReadBeforeWork>

# audio-creator: speech

Creator's workflow for one subject: what audio-creator's speech leaves can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `generate-speech` — one approved script (up to 600 characters) spoken as narration or a registered character line; 48 kHz mono WAV, word times, estimated SRT, optional Opus voice message.
- `edit-speech` — concatenates ordered speech tracks, trims boundary silence, adjusts speed, normalizes loudness or converts format; new WAV with updated timing.
- `analyze-speech` — findings on an existing spoken file: format, loudness, clipping, silence, optional script readback; no new asset.

## Range

- Voices: `house` (default) or a registered `<engine>:<id>`; a named voice may take a delivery direction (`style`) or `seed` only when its engine advertises it. Languages: ja, en.
- Output is a spoken take of the exact words; one section per take, longer scripts are split.
- Edits change timing, order, speed and loudness; they do not rewrite words, convert voices or denoise.
- Not expressible: script writing, voice cloning or registration, music, singing, sound effects.

## Where directions go

- `voice` and `language` carry the casting; `style` carries delivery for a qualified voice that advertises it; `note` carries the rest.
- There is no option vocabulary under the leaf; a voice is named by the client or taken from a character's registered voices.

## Boundaries

- Words to be written or rewritten: Writer, not this leaf. Lines placed with music or sound effects on one timeline: [mix](../mix/SKILL.md).
- A sound that is not speech: [sfx](../sfx/SKILL.md). Instrumental music: [music](../music/SKILL.md).
- Speech under picture: [explainer-video](../explainer-video/SKILL.md), [story](../story/SKILL.md), [master](../master/SKILL.md).

## Examples

No stored example; propose the leaf's representative sample unit: a single spoken take of one short approved section in one voice.
