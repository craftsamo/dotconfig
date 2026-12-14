---
name: commission-pixel-art
description: "Commission pixel-art: a grid-exact pixel still as a native PNG master plus an integer-scale preview, by image-creator's pixel-art leaf."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["commission", "pixel-art", "creative"]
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

# Commission — image-creator: pixel-art

Read
[commissioning](../../../technic/creative-commissioning/SKILL.md) first: every
creative job requires the `creative-commissioning` technic, loaded with
`skill_view(name="creative-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/creative-commissioning/SKILL.md`). It holds
what every creative job shares; this workflow holds what a pixel-art still adds: its
commissioning for the technic's Execute (Leaves, Choosing and filling,
Transport, Round-trip and approvals). It carries no Client guide: the technic's
Plan says what applies without one.

## Leaves

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| a grid-exact pixel still as a native PNG master plus an integer-scale preview | `create-pixel-art` | free, deterministic, fixed palette |

## Choosing and filling

A grid-exact still is this leaf. A model-drawn "pixel" look is not: that is
the `pixel` style of `generate-icon`, `generate-emoji`, `generate-mascot` or
`generate-kit`, and it guarantees neither grid nor palette.

Settle with the user:

- **Purpose** → `what_for`.
- **Grid** → `grid`, the native size (e.g. 32x32). A thin logo or diagonal
  needs the grid size settled before production.
- **Palette** → `palette`: a named one (pico8, gameboy, nes), a colour cap,
  or none.
- **Transparency** → `background`: transparent (default) or a colour.
- **Reduce from a source or draw** → `mode`: `reduce` needs a `source`;
  `draw` needs a `subject` (silhouette, pose, features).
- Optional `preview_scale` (default 16) and `note`.

A generated base image is its own earlier unit (a `generate-*` leaf); its
delivery becomes `source` of a `reduce` unit. A batch is several units with
the same `palette: from:<path of the first delivery's palette.json>`.

## Transport

Free and bounded: `kind="inquiry"` for one small still — use the generic
`inquiry` row in [commissioning](../../../technic/creative-commissioning/SKILL.md)'s transport table. Use
`kind="work"` for a batch or when several revisions are expected.

## Round-trip and approvals

No proposal round. A revision is `intent: revise <path of the previous
delivery>` with the change only; the hands keep the previous `palette.json`.
