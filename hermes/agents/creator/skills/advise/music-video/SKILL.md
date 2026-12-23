---
name: advise-music-video
description: >-
  Advise music-video: a short model-generated MV of 5–15 s from a lead subject,
  a world and a rendering medium, for directions and changes on video-creator's
  music-video leaf.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, music-video]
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

# video-creator: music-video

Creator's workflow for one subject: what video-creator's music-video leaf can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `generate-music-video` — a short model-generated music video (MV) from a lead subject, a world and a rendering medium; a numbered proposal comes first, then the video.

## Range

- 5–15 s (default 15, or 10 when a reference is used); aspects 16:9 (default), 9:16, 1:1, 4:3, 3:4, 3:2, 2:3.
- Worlds (`theme`): theater, night-city, dream-garden, graphic-space, or a described one; `theme_detail` overrides motifs, palette, material, light.
- Rendering (`style`): anime-3d, anime-2d, painted-anime, stark-graphic (two or three flat colours, geometric planes, colour cards), picture-book, live-action, mixed-media, or a described one.
- Staging (`direction`): performance (default), typographic, montage, opening; mixes allowed. Rhythm (`pace`): relaxed, steady, snappy, intense. Shot boundary (`transition`): continuous, cut, match-cut, whip, dissolve.
- Sound (`music_mode`): generated, supplied, silent. A supplied song is finished separately, with the video as a silent visual master.
- A reference video is only sampled locally for camera, pace, world or type. A character image (`character_reference`) preserves the lead's identity and needs consent for the upload.
- Not expressible: exact lyric, beat or lip sync, seamless loops, full songs; exact lettering needs a text-free base finished elsewhere.

## Where directions go

- One file per option under `references/themes/`, `styles/`, `direction/`, `pace/`, `transition/`, e.g. `skill_view(name="generate-music-video", file_path="references/direction/montage.md")`. `references/spatial-direction.md` covers reference-led spatial camera motion.
- `subject`, `theme`, `style`, `performance`, `direction`, `pace`, `transition`, `must_keep`, `words`, `note` carry the direction.

## Boundaries

- One shot, no music framing: [clip](../clip/SKILL.md). Authored (drawn) motion: [promotion](../promotion/SKILL.md). Characters from approved art acting a narrative: [story](../story/SKILL.md).
- The music itself: [music](../music/SKILL.md). Joining picture and soundtrack: [master](../master/SKILL.md).

## Examples

No stored example; propose the leaf's representative sample unit: the numbered proposal, a short MV draft of one world and one performance.
