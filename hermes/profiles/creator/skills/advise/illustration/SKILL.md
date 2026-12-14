---
name: advise-illustration
description: >-
  Advise illustration: model-generated text-free stills in a named or described
  look at an exact size and format, for directions and changes on
  image-creator's illustration leaf.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, illustration]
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

# image-creator: illustration

Creator's workflow for one subject: what image-creator's illustration leaf can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `generate-illustration` — a model-generated, text-free still in a named or described look, delivered as variants at an exact size and format with a contact sheet and one recommended variant. Metered: default 4 variants + 1 corrective.

## Range

- Uses: cover, hero, editorial or article illustration, thumbnail art, background, document or social art.
- The look is free text: a named art style or a medium. Subject is a scene or motif; `avoid` names what must not appear; `size` is WxH or an aspect (default 1536x1024) and `format` png, webp or jpg.
- An optional reference image carries shape, palette or mood, never a copy; it needs the user's upload consent.
- It does not suit exact text in the picture (a card: [card](../card/SKILL.md)), icons, emoji, mascots, kits or photo reimaginings ([icon](../icon/SKILL.md), [emoji](../emoji/SKILL.md), [mascot](../mascot/SKILL.md), [kit](../kit/SKILL.md), [reimagine](../reimagine/SKILL.md)); the model cannot guarantee a grid or a palette.

## Where directions go

- `what_for`, `subject` and `style` fix the result; `size`, `format` and `avoid` fine-tune; `variants` and the budget set the spend; `note` takes the rest.

## Boundaries

- No readable words, logos or numbers in the pixels; lettering is added on a card.
- A base image for pixel art comes from this leaf first ([pixel-art](../pixel-art/SKILL.md)).

## Examples

No stored example; propose the leaf's representative sample unit: one variant batch of the default size.
