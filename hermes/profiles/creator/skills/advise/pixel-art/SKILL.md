---
name: advise-pixel-art
description: >-
  Advise pixel-art: grid-exact pixel stills reduced from a source image or drawn
  cell by cell on a fixed palette, for directions and changes on
  image-creator's pixel-art leaf.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, pixel-art]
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

# image-creator: pixel-art

Creator's workflow for one subject: what image-creator's pixel-art leaf can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `create-pixel-art` — a grid-exact pixel still, either a source image reduced to a native grid or a described subject drawn cell by cell; fixed palette, no anti-aliasing; delivered as a native-resolution PNG master plus an integer nearest-neighbour preview and `palette.json`; nothing generated.

## Range

- Modes: reduce (needs a source image) or draw (from a described subject); any grid `WxH`; a named palette (pico8, gameboy, nes), a colour cap, or a palette locked from an earlier delivery so a batch stays consistent; transparent or solid background.
- The grid and palette are measured, so it suits sprites, avatars, icons, logo reductions and small scenes.
- It does not suit a photographic look or a painterly "pixel-style" image; a model-drawn pixel look is the `pixel` style of the generate leaves ([icon](../icon/SKILL.md), [emoji](../emoji/SKILL.md), [mascot](../mascot/SKILL.md), [kit](../kit/SKILL.md)) and guarantees no grid. A thin logo or diagonal needs a grid that can carry it.

## Where directions go

- `mode`, `grid` and `palette` fix the result; `source` or `subject` carries the content; `background` and `preview_scale` fine-tune; `note` takes the rest.

## Boundaries

- A base image to reduce comes from a generate leaf first, or from the user.
- Animation is not covered: this is a still.

## Examples

No stored example; propose the leaf's representative sample unit: one small still.
