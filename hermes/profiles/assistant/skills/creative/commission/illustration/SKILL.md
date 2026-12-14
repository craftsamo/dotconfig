---
name: commission-illustration
description: "Commission illustration: a model-generated text-free still (cover, hero, editorial or article art, thumbnail art, background, document or social art), by image-creator's illustration leaf."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["commission", "illustration", "creative"]
---

<ReadBeforeWork>

Re-evaluate the workflow when the request, mode or deliverable changes, including within a turn.
Reuse full-body instructions only while present in the current context, not a past load or summary.
When the kernel body is missing, load:

```text
skill_view(name="assistant-pipeline")
```

These dependencies also apply to direct entry. Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md`.
Recover this workflow and its own references from ${HERMES_SKILL_DIR} likewise.
Follow next_offset until the whole required document is available; do not invent alternate paths or ranges to evade dedup.
If the required instructions remain missing, stop the affected action and report it, never infer a pass.

</ReadBeforeWork>

# Commission — image-creator: illustration

Read
[commissioning](../../../technic/creative-commissioning/SKILL.md) first: every
creative job requires the `creative-commissioning` technic, loaded with
`skill_view(name="creative-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/creative-commissioning/SKILL.md`). It holds
what every creative job shares; this workflow holds what an illustration adds: its
commissioning for the technic's Execute (Leaves, Choosing and filling,
Transport, Round-trip and approvals). It carries no Client guide: the technic's
Plan says what applies without one.

## Leaves

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| a model-generated text-free still (cover, hero, editorial or article illustration, thumbnail art, background, document or social art) in a named or described look | `generate-illustration` | metered |

## Choosing and filling

A text-free still is this leaf. Exact copy in the picture is a card
([card](../card/SKILL.md)); an icon, an emoji, a mascot, a kit and a reimagined photo
have their own leaves ([icon](../icon/SKILL.md), [emoji](../emoji/SKILL.md), [mascot](../mascot/SKILL.md),
[kit](../kit/SKILL.md), [reimagine](../reimagine/SKILL.md)).

Settle with the user:

- **Use and audience** → `what_for`.
- **Subject** → `subject`: what the picture shows, with no words in it.
- **Look** → `style`: a named art style or a medium, in the user's words.
- **Size and format** → `size` (WxH or an aspect; default 1536x1024) and
  `format` (png, webp, jpg).
- Optional `avoid`, `variants` and `note`.

Budget: the default is 4 variants + 1 corrective, and a handoff states it in
a `budget:` line. A larger batch needs the user's grant first.

A `reference` image leaves the machine for the backend: it needs the user's
explicit consent; a local path is not consent.

A base image for `create-pixel-art` is this leaf first; its delivery becomes
the `source` of the pixel unit.

## Transport

`kind="work"` (metered).

## Round-trip and approvals

The variants come back with one recommended; the user picks one. A corrective
is `intent: revise <path of the previous delivery>` with the change only,
within the grant; beyond it, ask for a renewed grant.
