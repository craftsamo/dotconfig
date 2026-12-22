---
name: advise-tour
description: >-
  Advise tour: a bounded UI task walkthrough of up to 60 s from recreated,
  supplied or captured screens, for directions and changes on video-creator's
  tour leaf.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, tour]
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

# video-creator: tour

Creator's workflow for one subject: what video-creator's tour leaf can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `create-tour` — a bounded UI task walkthrough (HyperFrames project, proof frames, MP4): recreated UI, supplied footage, or an isolated capture of a sanitized Web demo.

## Range

- At most 60 s (default 20) including intro and outro; 1280x720 landscape or 720x1280 portrait; 24–60 fps.
- `screen_mode`: recreate (default), supplied, capture. `fidelity`: faithful (default, preserves the product UI) or simplified.
- Presentation: `frame` (macos, browser, ios, android, none), `style` (flat, glass, outline), `background` (light, dark) with an optional backdrop image; none of it reskins the product UI.
- Intro and outro are on by default (examples: title-reveal, ui-overview, result-first; result-hold, overview-close, next-action); free text is first-class.
- Narration is a finished audio-creator delivery or Mix master; the leaf does no speech synthesis. An optional `graphics: three-webgl2` layer adds depth.
- Capturing a URL or app needs separate consent for the target and its scope. Native macOS capture and login recording are unavailable.
- Not expressible: marketing films, browser automation, image generation.

## Where directions go

- Authored video: the producer writes the storyboard. The direction travels in `note` (plus `flow`, `style`, `intro`, `outro`) with named techniques from the shared motion vocabulary: `skill_view(name="motion-vocabulary", file_path="references/core.md")`; depth work: video-creator's `references/three-graphics.md`.
- Option vocabulary: one file per option under `references/styles/`, `references/intro/`, `references/outro/`, `references/screen-mode/` of `create-tour`, e.g. `skill_view(name="create-tour", file_path="references/intro/title-reveal.md")`.

## Boundaries

- Brand or launch motion: [promotion](../promotion/SKILL.md). A claim and CTA toward an action: [ad](../ad/SKILL.md). A topic with a learning goal: [explainer-video](../explainer-video/SKILL.md).
- Trimming supplied footage as it is: [clip](../clip/SKILL.md).

## Examples

No stored example; propose the leaf's representative sample unit: a short storyboard-approved draft of one task, with preview frames before the full render.
