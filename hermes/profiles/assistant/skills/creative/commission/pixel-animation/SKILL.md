---
name: commission-pixel-animation
description: "Commission pixel-animation: a grid-exact pixel animation as a lossless master MP4 plus a compatibility MP4 and optional GIF, by video-creator's pixel-animation leaf."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["commission", "pixel-animation", "creative"]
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

# Commission — video-creator: pixel-animation

Read
[commissioning](../../../technic/creative-commissioning/SKILL.md) first: every
creative job requires the `creative-commissioning` technic, loaded with
`skill_view(name="creative-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/creative-commissioning/SKILL.md`). It holds
what every creative job shares; this workflow holds what a pixel animation adds: its
commissioning for the technic's Execute (Leaves, Choosing and filling,
Transport, Round-trip and approvals). It carries no Client guide: the technic's
Plan says what applies without one.

## Leaves

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| a grid-exact pixel animation (cel cycle, character loop, logo or scene loop, effect, integer-step parallax) as a lossless master MP4 plus a compatibility MP4 and optional GIF | `create-pixel-animation` | free, deterministic, fixed palette, numerically verified cadence and loop seam |

## Choosing and filling

Grid-exact pixel motion is this leaf. A model-made clip with a pixel look is
not: that is `generate-clip` with the `pixel` style, which guarantees neither
grid, palette nor cadence.

Settle with the user:

- **Purpose** → `what_for`.
- **Grid** → `grid`, the native size (e.g. 32x32).
- **Motion statement** → `motion`: what moves, what stays fixed (the
  protected regions) and why.
- **Cadence** → `effective_fps` (unique frames per second, default 10) and,
  if known, `frames` per cycle or `duration`.
- **Loop** → `loop`: a seamless cycle (default) or a one-shot.
- **Outputs** → `scale` (integer, default 8) and `gif` (default no); the
  lossless master and the compatibility MP4 are always delivered.
- **Content** → `source` (a native pixel PNG or a create-pixel-art
  delivery) or `subject` (poses and features) when there is none.

A still made first is its own [pixel-art](../pixel-art/SKILL.md) unit; its delivery
(the native PNG or the delivery directory with `palette.json`) becomes
`source` of this unit, so the palette carries over.

## Transport

`kind="work"`: cels, encoding and verification are several files and
commands.

## Round-trip and approvals

No proposal round. A revision is `intent: revise <path of the previous
delivery>` with the change only; the hands keep the previous cels and palette.
