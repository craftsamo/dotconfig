---
name: advise-master
description: >-
  Advise master: joining approved silent video segments under a finished
  soundtrack with optional captions, deterministic and non-creative, for
  directions and changes on video-creator's master leaf.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, master]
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

# video-creator: master

Creator's workflow for one subject: what video-creator's master leaf can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `create-master` — one finished delivery master from already-approved parts: silent video segments joined in order, a finished soundtrack laid under them, optional burned-in captions plus an SRT sidecar.

## Range

- Join: `cut` (default) or `dissolve` of 0.1–2 s (default 0.5); segments share size and fps. A dissolve shortens the picture at each join, so the soundtrack must match the joined length.
- Soundtrack: a finished WAV of the exact total length or an audio-creator Mix bundle; absent means silent.
- Captions: an SRT or Mix captions, burned in at the bottom (default) or top, or attached as SRT only.
- It is deterministic and local and decides nothing creative: it does not trim, reframe, retime or recolour a part.
- Not expressible: overlays, logos or graphics on footage, keeping each segment's own sound, mixing or ducking, new motion or footage.

## Where directions go

- Nothing creative is carried: the form fields are `segments` (order), `transition`, `transition_seconds`, `audio` or `mix_bundle`, `captions`, `burn_captions`, `caption_position`, `note`.
- There is no option vocabulary and no storyboard; creative direction belongs to the parts: [clip](../clip/SKILL.md), [music-video](../music-video/SKILL.md), [promotion](../promotion/SKILL.md), [music](../music/SKILL.md), [mix](../mix/SKILL.md).

## Boundaries

- Changing one clip's length, ratio or sound: `edit-clip` in [clip](../clip/SKILL.md). Mixing audio: [mix](../mix/SKILL.md).
- Motion graphics over footage: [promotion](../promotion/SKILL.md).

## Examples

No stored example; propose the leaf's representative sample unit: a join of two or three approved segments with one transition under a finished soundtrack, shown with join frames.
