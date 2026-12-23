---
name: advise-story
description: >-
  Advise story: an authored character story of 10–120 s acted by an approved
  cast across scenes in 2.5D animation, for directions and changes on
  video-creator's story leaf.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, story]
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

# video-creator: story

Creator's workflow for one subject: what video-creator's story leaf can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `create-story` — an authored character story video: recurring characters from their approved art act out a short narrative across scenes, staged as 2.5D animation in HTML/CSS/SVG/GSAP; storyboard and cast come first.

## Range

- 10–120 s (default 60); aspects 9:16 (default), 16:9, 1:1, 4:5; 24–60 fps (default 30).
- The cast is approved art that already exists (a mascot anchor and its poses, or supplied character images); characters are never generated per scene. Speaking is staged with poses, expressions and timing; no lip sync.
- Dialogue comes from an approved script, sound from a finished WAV or Mix master; pending lines or inputs stay pending.
- Rendering (`style`): picture-book, cartoon, anime-2d, painted-anime (painted backdrops behind a cel cast; supplied painted plates give the richest result), stark-graphic (two or three flat colours, geometric planes, colour cards), paper-cut, sumi-ink, watercolor, crayon, silhouette, or a described one that suits the cast art. The style renders the world only; for an anime story the cast itself must already be anime-style art, such as a mascot `anime-2d` anchor and poses. `world` carries setting, era, places, mood; supplied backgrounds, props and footage inserts can be added.
- Not expressible: learning explainers, product or place presentations, generated MVs or clips, new character design, speech or music synthesis.

## Where directions go

- Authored video: the producer writes the storyboard. The direction travels in `note` (plus `premise`, `world`, `style`, `what_for`) with named techniques from the shared motion vocabulary: `skill_view(name="motion-vocabulary", file_path="references/core.md")`.
- Option vocabulary: one file per option under `references/styles/` of `create-story`, e.g. `skill_view(name="create-story", file_path="references/styles/watercolor.md")`.

## Boundaries

- Teaching a topic: [explainer-video](../explainer-video/SKILL.md). Presenting a product or place: [promotion](../promotion/SKILL.md). A generated MV: [music-video](../music-video/SKILL.md). A generated shot: [clip](../clip/SKILL.md).
- Cast art and missing poses: [mascot](../mascot/SKILL.md). Voices and soundtrack: [speech](../speech/SKILL.md), [mix](../mix/SKILL.md).

## Examples

No stored example; propose the leaf's representative sample unit: a short storyboard-approved draft of one scene of the story on the existing cast.
