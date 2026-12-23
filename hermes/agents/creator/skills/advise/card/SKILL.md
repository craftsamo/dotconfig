---
name: advise-card
description: >-
  Advise card: exact-copy font-rendered cards for named destinations and tiled
  panoramas, in thirteen named styles, for directions and changes on
  image-creator's card leaves.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, card]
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

# image-creator: card

Creator's workflow for one subject: what image-creator's card leaves can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `create-card` — exact-copy card from approved text and local assets, font-rendered with HTML/CSS (named templates or an authored layout); PNG master, tiles, previews.
- `generate-card` — the same card over a generated text-free backdrop, with exact font-rendered copy; several variants.
- `edit-card` — adapts an existing finished raster card to a destination (cover/contain/pad/focus), optionally adding an exact-text band.
- `analyze-card` — measurements and findings on a card, tile set or panorama against a destination; no new media.

## Range

- Destinations: og, x-post, x-article, x-header, x-pair, x-carousel, instagram, instagram-square, story, youtube-thumb, hero, slide-title, note.
- Tiled panoramas of 3 or 4 tiles (x-carousel), with per-tile headings; x-pair is two candidate crops.
- Looks: thirteen named styles, or a described style taken literally. `create-card` can also author a static layout (`layout_html`), so centering, own typography and extra copy blocks are expressible.
- Copy is always typeset text, never generated lettering. Generated art is only the text-free backdrop (`generate-card`); a supplied background goes to `create-card`.
- Not expressible: generated art with baked-in text, emoji, infographics, slide decks, kanban cards.

## Where directions go

- `style` carries the look; one file per option under `references/styles/` of `generate-card`, e.g. `skill_view(name="generate-card", file_path="references/styles/glass.md")`. `create-card` has its own `references/styles/` and `references/destination/` (one file per destination).
- `destination` picks the canvas; `palette`, `font`, `motif`, `background`, `layout_html` shape the rest. `art` and `reference` steer the generated backdrop. `note` takes anything else.

## Boundaries

- Art without text, or an illustration alone, is not a card: see [reimagine](../reimagine/SKILL.md) or [mascot](../mascot/SKILL.md).
- A finished raster that only needs resizing is `edit-card`; a card with a source spec is re-rendered by `create-card`.
- A slide title can be a card; a whole deck is not served.
- Moving pictures with the same copy: [promotion](../promotion/SKILL.md).

## Examples

No stored example; propose the leaf's representative sample unit: a single card for one destination (OG or x-post), in one named style.
