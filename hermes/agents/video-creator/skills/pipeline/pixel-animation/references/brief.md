# Pixel-animation brief

Read it in the intake step of `create-pixel-animation`: it turns the person's brief
into the leaf's filled form and says what only the person decides. Never show the
form to the person. The kernel's `<Intake>` and `<Approvals>` apply; this holds what a
pixel animation adds.

## What to settle

Grid-exact pixel motion is this leaf. A model-made clip with a pixel look is not:
that is `generate-clip` with the `pixel` style, which guarantees neither grid,
palette nor cadence. Settle, and infer from what the person already said before
asking:

- **Purpose** → `what_for`.
- **Grid** → `grid`, the native size (e.g. 32x32).
- **Motion statement** → `motion`: what moves, what stays fixed (the protected
  regions) and why.
- **Cadence** → `effective_fps` (unique frames per second, default 10) and, if known,
  `frames` per cycle or `duration`.
- **Loop** → `loop`: a seamless cycle (default) or a one-shot.
- **Outputs** → `scale` (integer, default 8) and `gif` (default no); the lossless
  master and the compatibility MP4 are always delivered.
- **Content** → `source` (a native pixel PNG or a `create-pixel-art` delivery) or
  `subject` (poses and features) when there is none. A character is resolved as the
  kernel's `<Intake>` says.

## Choosing and filling

`create-pixel-animation` is free and deterministic: cels drawn on the grid, a
lossless master and a compatibility copy, a fixed palette, a numerically verified
cadence and loop seam. It spends no generation call and needs no budget or upload
consent. A still made first is its own unit, Image Creator's `create-pixel-art` (a
free local leaf, so it needs no spend answer; ask for it as the kernel's
`<AskingAnother>` says): its delivery (the native PNG or the delivery directory with
`palette.json`) becomes `source` of this unit, so the palette carries over. Encoding
and verification are several commands: follow the kernel's `<LongWork>`.

## Round-trip and approvals

- There is no proposal round. Fill the form, produce, check, and deliver the
  animation for the person's acceptance.
- A revision is `intent: revise <path of the previous delivery>` with the change only;
  keep the previous cels and palette.
- A teammate's request for a pixel animation is free local work: render it in that
  turn and save the result into the folder the request names, or follow the kernel's
  `<Teammates>` for a build that may outlast the turn.
