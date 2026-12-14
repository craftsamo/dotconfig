---
name: advise-diagram
description: >-
  Advise diagram: architecture, flow, sequence and concept diagrams drawn
  deterministically from exact labels as HTML with SVG and PNG, for directions
  and changes on image-creator's diagram leaf.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, diagram]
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

# image-creator: diagram

Creator's workflow for one subject: what image-creator's diagram leaf can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `create-diagram` — an architecture, flow, sequence or concept diagram drawn deterministically from the nodes, edges and exact labels in the form, delivered as one self-contained HTML file with inline SVG plus 1x and 2x PNG renders; nothing generated.

## Range

- Kinds: architecture, flow, sequence, concept, or a described one; light or dark theme; any size (default 1600x900).
- Every label is reproduced verbatim and checked against the SVG text, so it suits dense, exact content.
- It does not suit an illustrated scene, a photographic look or free-form art with no exact labels.

## Where directions go

- `kind` and `theme` choose the drawing conventions and palette; `content` carries the nodes, groups, edges and labels; `size` and `reference` (layout or feel to follow) fine-tune; `note` takes the rest.

## Boundaries

- Missing labels are not invented: they come from the user, or the client writes them itself, first.
- A wide image carrying a message: [card](../card/SKILL.md). A small mark: [icon](../icon/SKILL.md).

## Examples

No stored example; propose the leaf's representative sample unit: one small diagram.
