---
name: advise-pixel-animation
description: >-
  Advise pixel-animation: a grid-exact pixel loop or one-shot on a fixed
  palette, with nothing generated, for directions and changes on
  video-creator's pixel-animation leaf.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, pixel-animation]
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

# video-creator: pixel-animation

Creator's workflow for one subject: what video-creator's pixel-animation leaf can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `create-pixel-animation` — a grid-exact pixel animation: sprite or cel cycles, character loops, logo or scene loops, environmental effects and integer-step parallax, delivered as an RGB-lossless master MP4, a yuv420p compatibility MP4 and an optional GIF; nothing generated.

## Range

- Any native `grid` `WxH`; a fixed palette (from a `source` native PNG or a create-pixel-art delivery, or drawn from a `subject`); `effective_fps` (unique frames per second, default 10) held equally in the container; a seamless `loop` (default) or a one-shot; integer `scale` (default 8) and optional `gif`.
- Measured, not promised: grid and scale, palette, cadence and loop seam are checked numerically on the encoded files, so it suits sprites, avatars, logo and scene loops, rain, snow, embers and stepped parallax.
- Named techniques from the shared motion vocabulary (`skill_view(name="motion-vocabulary", file_path="references/core.md")`) apply where they can be stepped on the grid (squash and stretch, anticipation, a camera push as integer shifts); smooth easing, blur, rotation and sub-pixel moves do not exist here.
- It does not suit photographic or painterly motion: a model-made clip with a pixel look is `generate-clip` and guarantees no grid.

## Where directions go

- `motion` fixes what moves and what stays fixed; `grid`, `frames`, `effective_fps`, `duration` and `loop` fix the timing; `source` or `subject` carries the content; `scale`, `gif` and `note` fine-tune.

## Boundaries

- A still to animate comes from [pixel-art](../pixel-art/SKILL.md) first, or from the user.
- Model-generated motion: [clip](../clip/SKILL.md).

## Examples

No stored example; propose the leaf's representative sample unit: a small loop of a few cels on a 32x32 grid.
