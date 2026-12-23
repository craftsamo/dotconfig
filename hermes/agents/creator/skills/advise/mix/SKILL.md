---
name: advise-mix
description: >-
  Advise mix: finished speech, sfx and music sources placed on one timeline
  with gain, fades and ducking into a master, and revision or analysis of a
  mix, for directions and changes on audio-creator's mix leaves.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, mix]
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

# audio-creator: mix

Creator's workflow for one subject: what audio-creator's mix leaves can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `create-mix` — already-finished speech, sfx and music sources combined into one placed, gain-automated master on a shared timeline; a proposal comes first.
- `edit-mix` — revises one existing mix bundle (placement, gain, fades, added or removed cues, duration or loudness target) from a plain-language change request.
- `analyze-mix` — format, loudness, clipping and true-peak findings on any finished mix, plus the recorded cue placement when its own bundle is supplied.

## Range

- 1–16 finished sources, up to 32 cues, up to 600 s; one 48 kHz master, with optional word timing, captions and SRT.
- Placement, gain, fades and envelope automation are authored from stated intent (what leads, what layers underneath, ducking and pacing), or supplied exactly and kept verbatim.
- Loudness target is an explicit authored choice.
- Not expressible: new sound synthesis, looping a source to length, EQ, reverb, stem separation from a master, video assembly.
- Needs the component sounds to exist first: [speech](../speech/SKILL.md), [sfx](../sfx/SKILL.md), [music](../music/SKILL.md).

## Where directions go

- `what_for`, `direction` (how cues relate), `duration`, `must_keep`, `timing`, `arrangement`, `note`; for a revision, `changes`.
- Vocabulary for exact arrangements: `skill_view(name="create-mix", file_path="references/arrangement.md")`; there are no option files.

## Boundaries

- Sounds not yet made go to their own leaves first. A defect inside one source is fixed by editing that source, not here.
- Joining picture and soundtrack: [master](../master/SKILL.md). Soundtracks for authored video: [ad](../ad/SKILL.md), [tour](../tour/SKILL.md), [story](../story/SKILL.md).

## Examples

No stored example; propose the leaf's representative sample unit: the numbered proposal and a short mix of two or three finished sources with one cue layering.
