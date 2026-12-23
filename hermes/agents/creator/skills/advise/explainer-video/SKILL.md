---
name: advise-explainer-video
description: >-
  Advise explainer-video: a topic explained toward a learning goal in up to
  180 s, with no character or a presenter, and findings on an existing one, for
  directions and changes on video-creator's explainer-video leaves.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, explainer-video]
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

# video-creator: explainer-video

Creator's workflow for one subject: what video-creator's explainer-video leaves can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `create-explainer-video` — an explanation of a topic toward a learning goal from approved words and supplied media, with no character, a bust presenter or a full-body presenter; a proposal comes first.
- `analyze-explainer-video` — findings on an existing explainer video up to 600 s: on-screen text, caption-versus-picture, overlaps, phone-size text, figure and portrait drawing defects, and a verbatim claim list; no new video, no likeness or fact verdicts.

## Range

- Duration up to 180 s; 16:9 (1280x720) or 9:16 (720x1280); HyperFrames at 24–60 fps, or Motion Canvas at 30 fps.
- The engine is chosen explicitly in the proposal: HyperFrames suits HTML, UI or media compositions; Motion Canvas suits reactive diagrams, algorithms and Canvas-based explanation.
- `framing` (none, bust, full), `performance` (still, puppet, animated) and `lip_sync` (off, cues, baked) are separate choices. A bust presenter can use lip-sync cues; no leaf produces mouth cues on its own, and a talking model is not generated.
- Worlds (`theme`): studio, classroom, workbench, abstract-space. Media (`style`): flat-vector, paper-cut, mixed-media, picture-book, cartoon, chalkboard, blueprint, isometric, one-line. Described values are valid.
- Character art and narration (finished WAV or Mix bundle) come from elsewhere; a missing required asset stays pending.
- Not expressible: UI tours, ads, music videos, generated media, rig creation.

## Where directions go

- Authored video: the producer writes the storyboard. The direction travels in `note` (plus `theme`, `style`, `framing`, `performance`) with named techniques from the shared motion vocabulary: `skill_view(name="motion-vocabulary", file_path="references/core.md")`; depth work: video-creator's `references/three-graphics.md`.
- Option vocabulary: one file per option under `references/themes/`, `references/styles/`, `references/direction/` of `create-explainer-video`, e.g. `skill_view(name="create-explainer-video", file_path="references/styles/chalkboard.md")`; `references/character.md` and `references/motion-canvas.md` cover presenter and engine.

## Boundaries

- UI task walkthrough: [tour](../tour/SKILL.md). Persuasion toward an action: [ad](../ad/SKILL.md). Characters acting a narrative: [story](../story/SKILL.md). Brand or product presentation: [promotion](../promotion/SKILL.md).
- Character art: [mascot](../mascot/SKILL.md). Narration: [speech](../speech/SKILL.md).
- Reviewing an existing video: `analyze-explainer-video` sees only the picture and captions; its speech is [speech](../speech/SKILL.md)'s `analyze-speech` and its thumbnail [card](../card/SKILL.md)'s `analyze-card`.

## Examples

No stored example; propose the leaf's representative sample unit: a short storyboard-approved draft of one topic, with a preview before the full render.
