---
name: advise-clip
description: >-
  Advise clip: one short silent single-shot video of up to 15 s in a named
  look, and trims or re-encodes of one segment, for directions and changes on
  video-creator's clip leaves.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, clip]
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

# video-creator: clip

Creator's workflow for one subject: what video-creator's clip leaves can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `generate-clip` — one short, silent, single-shot video generated from a subject and a motion direction, optionally animating a supplied image.
- `edit-clip` — trims, fits, mutes or re-encodes one existing segment (MP4, WebM, GIF) without redrawing it.
- `analyze-clip` — technical and visual findings with timestamps on one existing short video; no new video.

## Range

- Generated: 1–15 s (default 5), silent, 720p request; aspects 16:9 (default), 9:16, 1:1, 4:3, 3:4, 3:2, 2:3. One visible action and one camera instruction, not a multi-scene storyboard.
- Looks: cinematic, flat-animation, anime-2d (TV-style cel on a flat graphic background), anime-3d (toon-shaded 3D character in a dimensional set), painted-anime (cel characters on lush painted backgrounds), chibi (super-deformed), stark-graphic (two or three flat colours, geometric planes, extreme angles), picture-book, crayon, clay, pixel (an aesthetic, not grid-correct sprite animation), or a described one.
- A starting still (`source`) or one appearance image (`reference`) can steer it; either needs consent for the upload.
- Not expressible: narration, montage, exact lip-sync, a deterministic animation of a logo, seamless loops.
- Edit and analyze work on sources of at most 60 s; edit changes length, format, framing and sound, not the picture.

## Where directions go

- `style` carries the look; one file per option under `references/styles/` of `generate-clip`, e.g. `skill_view(name="generate-clip", file_path="references/styles/clay.md")`.
- `what_for` carries subject, setting and use; `motion` carries the action and camera; `aspect`, `duration`, `source`, `reference`, `note` carry the rest.

## Boundaries

- Several shots, a story or a music piece: [music-video](../music-video/SKILL.md) for a generated one, [story](../story/SKILL.md) for approved characters, [promotion](../promotion/SKILL.md) for drawn motion.
- Text, logo or UI on screen is typeset in an authored piece ([ad](../ad/SKILL.md), [promotion](../promotion/SKILL.md)); a generated clip is text-free and can serve as a shot there.
- Joining finished parts under a soundtrack: [master](../master/SKILL.md).

## Examples

No stored example; propose the leaf's representative sample unit: one short single-shot draft (about 5 s) with a poster frame, in one named style.
