---
name: commission-diagram
description: "Commission diagram: an architecture, flow, sequence or concept diagram as HTML with inline SVG and PNG renders, by image-creator's diagram leaf."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["commission", "diagram", "creative"]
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

# Commission — image-creator: diagram

Read
[commissioning](../../../technic/creative-commissioning/SKILL.md) first: every
creative job requires the `creative-commissioning` technic, loaded with
`skill_view(name="creative-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/creative-commissioning/SKILL.md`). It holds
what every creative job shares; this workflow holds what a diagram adds: its
commissioning for the technic's Execute (Leaves, Choosing and filling,
Transport, Round-trip and approvals). It carries no Client guide: the technic's
Plan says what applies without one.

## Leaves

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| an architecture, flow, sequence or concept diagram as HTML with inline SVG + PNG renders | `create-diagram` | free, deterministic, exact labels |

## Choosing and filling

Settle with the user:

- **Purpose and audience** → `what_for`.
- **Kind** → `kind`: architecture, flow, sequence or concept.
- **The complete content** → `content`: every node, group, edge and label,
  verbatim. A missing label is supplied by the user or written by you
  yourself (the section "When no Writer workflow serves the deliverable" of
  `writer-commissioning`), never invented.
- Optional `size` (default 1600x900), `theme` (light or dark) and a
  `reference` diagram to follow.

A diagram whose labels are dense data is still this leaf. An illustrated
scene without exact labels is not: that is `generate-*` work.

## Transport

Free and bounded: `kind="inquiry"` for a small diagram — use the generic
`inquiry` row in [commissioning](../../../technic/creative-commissioning/SKILL.md)'s transport table. Use
`kind="work"` when a reference must be studied or several revisions are
expected.

## Round-trip and approvals

No proposal round. A revision is `intent: revise <path of the previous
delivery>` with the changed content only; the hands reread the previous
`labels.json` and HTML.
