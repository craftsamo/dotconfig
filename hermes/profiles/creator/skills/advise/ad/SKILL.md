---
name: advise-ad
description: >-
  Advise ad: a short authored ad of 6–30 s with one verbatim message and a final
  CTA, and a read of an existing ad, for directions and changes on
  video-creator's ad leaves.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, ad]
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

# video-creator: ad

Creator's workflow for one subject: what video-creator's ad leaves can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `create-ad` — a short authored ad (HyperFrames project, proof frames, MP4) from a product, audience, one message and CTA, with supplied assets and optional audio.
- `analyze-ad` — reads one local short ad (up to 60 s) as a creative reference or reviews its message, evidence, typography, pacing and call to action; a timestamped breakdown, no new ad.

## Range

- 6–30 s (default 15); aspects 9:16 (default), 16:9, 1:1, 4:5, each authored on its own canvas; 24–60 fps (default 30).
- One headline message that appears verbatim, and a final CTA held on screen; claims stay within what the client supplies.
- Looks come in three layers: `theme` (world), `style` (presentation), `direction` (how message, claim and CTA stage and pace); each takes a described value as well as a listed one. An optional `graphics: three-webgl2` layer adds Three.js/GLSL depth.
- Product and logo come from supplied assets, never invented; a text- or graphics-only ad is possible. Picture shots drawn by a video model can be added as muted clips, but never stand in for the real product.
- `purpose: study` is a short diagnostic piece of 1–10 s on one visual or motion question; not final media.
- Audio is supplied (finished WAV or cue list) or a finished Mix master; the leaf does no speech synthesis.
- The proposal and preview are separate stages before the final render.

## Where directions go

- Authored video: the producer writes the storyboard. The direction travels in `note` (plus `theme`, `style`, `direction`, `theme_detail`) with named techniques from the shared motion vocabulary: `skill_view(name="motion-vocabulary", file_path="references/core.md")`; depth work: video-creator's `references/three-graphics.md`.
- Option vocabulary: one file per option under `references/themes/`, `references/styles/`, `references/direction/` of `create-ad`, e.g. `skill_view(name="create-ad", file_path="references/direction/claim-led.md")`.

## Boundaries

- Introducing a brand, world or qualities without one action: [promotion](../promotion/SKILL.md). UI task walkthrough: [tour](../tour/SKILL.md). Learning goal: [explainer-video](../explainer-video/SKILL.md).
- Shots drawn by a model: [clip](../clip/SKILL.md). Soundtrack: [mix](../mix/SKILL.md).

## Examples

No stored example; propose the leaf's representative sample unit: a short study (1–10 s) of one visual question, or a draft of one ratio from the content plan.
