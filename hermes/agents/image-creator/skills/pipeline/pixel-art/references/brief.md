# Pixel-art brief

Read it in the intake step of `create-pixel-art`: it turns the person's brief into the
leaf's filled form and says what only the person decides. Never show the form to the
person. The kernel's `<Intake>` and `<Approvals>` apply; this holds what a pixel-art
still adds.

## What to settle

A grid-exact still is this leaf. A model-drawn "pixel" look is not: that is the `pixel`
style of `generate-icon`, `generate-emoji`, `generate-mascot` or `generate-kit`, and it
guarantees neither grid nor palette. Settle, and infer from what the person already
said before asking:

- **Purpose** → `what_for`.
- **Grid** → `grid`, the native size (e.g. 32x32). A thin logo or diagonal needs the
  grid size settled before production.
- **Palette** → `palette`: a named one (pico8, gameboy, nes), a colour cap, or none.
- **Transparency** → `background`: transparent (default) or a colour.
- **Reduce from a source or draw** → `mode`: `reduce` needs a `source`; `draw` needs a
  `subject` (silhouette, pose, features).
- Optional `preview_scale` (default 16) and `note`.

## Choosing and filling

`create-pixel-art` is free and deterministic: a native PNG master plus an
integer-scale preview on a fixed palette. It spends no image call and needs no budget
or upload consent. A generated base image is its own earlier unit (a `generate-*`
leaf, with that leaf's budget and consent); its delivery becomes the `source` of a
`reduce` unit. A batch is several units with the same
`palette: from:<path of the first delivery's palette.json>`.

## Round-trip and approvals

- There is no proposal round. Fill the form, produce, check, and deliver the still for
  the person's acceptance.
- A revision is `intent: revise <path of the previous delivery>` with the change only;
  keep the previous `palette.json`.
- A teammate's request for a pixel still is free local work: run it in that turn and
  save the result into the folder the request names.
