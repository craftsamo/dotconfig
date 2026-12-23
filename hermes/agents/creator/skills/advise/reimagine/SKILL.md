---
name: advise-reimagine
description: >-
  Advise reimagine: the person's photo re-rendered in a named or described style,
  keeping the subject and, by default, its pose and composition, for directions
  and changes on image-creator's reimagine leaf.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, reimagine]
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

# image-creator: reimagine

Creator's workflow for one subject: what image-creator's reimagine leaf can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `generate-reimagine` — the person's photo (person, pet, object, scene) re-rendered by an image model in a named or described style, with the same subject, pose and composition; two candidates per style, with a comparison sheet.

## Range

- One or several styles per photo in one request; output at the photo's own size, or a chosen `size`, `aspect` (keep, square, portrait, landscape) and `format` (png, webp, jpg).
- Styles: 3d-character, comic-book, chibi, 70s-street, 80s-anime, risograph, sumi-ink, watercolor, origami, stained-glass, crayon, or a described one.
- `keep: identity+pose+composition` (default) restyles the same picture; `keep: identity` keeps only the subject so the style's world may replace scene, clothes and camera. `background` can name a replacement.
- Always starts from the photo as edit input; it does not invent a subject. The photo leaves the machine, so any photo (not only a person's) needs the user's consent.

## Where directions go

- `style` carries the look (a comma list for several); one file per option under `references/styles/` of `generate-reimagine`, e.g. `skill_view(name="generate-reimagine", file_path="references/styles/watercolor.md")`.
- `keep`, `background`, `aspect`, `size`, `format` and `note` carry the rest.

## Boundaries

- No photo, a new character: [mascot](../mascot/SKILL.md). A set of expressions of a character: [emoji](../emoji/SKILL.md).
- Text on the image: [card](../card/SKILL.md). Motion from the photo: [clip](../clip/SKILL.md) with the photo as its starting still.
- Deterministic edits of a finished image (cutout, crop, recolour) belong to the edit leaves of [icon](../icon/SKILL.md), [emoji](../emoji/SKILL.md) or [mascot](../mascot/SKILL.md).

## Examples

No stored example; propose the leaf's representative sample unit: one photo in one or two named styles, two candidates each, shown on a comparison sheet.
