---
name: advise-sfx
description: >-
  Advise sfx: one short sound effect from eight local waveform kernels or from
  a described sound of 0.5–21.5 s, and edits or analysis of existing SFX, for
  directions and changes on audio-creator's sfx leaves.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, sfx]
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

# audio-creator: sfx

Creator's workflow for one subject: what audio-creator's sfx leaves can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `create-sfx` — one short SFX synthesized deterministically from a closed set of eight local waveform kernels; no model, no network.
- `generate-sfx` — one SFX from a prompt, by the local Stable Audio 3 Medium engine (default) or an explicitly chosen fal ElevenLabs SFX v2 engine.
- `edit-sfx` — trims, pitch-shifts, reverses, pads, fades, normalizes or converts one existing SFX into a new master.
- `analyze-sfx` — findings on an existing SFX: native format, loudness, clipping, silence.

## Range

- Kernels (`kind`): click, beep, chime, whoosh, riser, pop, ui-tick, noise-burst; 0.01–22 s, pitch 40–8000 Hz. A real-world sound is never approximated by a kernel.
- Generated: any described sound (a door creak, a crowd cheer, an engine start) in 0.5–21.5 s, given verbatim as the prompt. Local takes a seed and rejects `loop` and `prompt_influence`; the fal engine allows both and takes no seed.
- Edits: pitch in semitones, reverse, padding, fades, peak target, mp3/ogg conversion.
- Not expressible: music, speech, loop-to-length stretching, multi-source concatenation, a proof of a seamless loop.

## Where directions go

- Kernel: `kind`, `seconds`, `pitch`, `seed`; one file per kind under `references/kind/` of `create-sfx`, e.g. `skill_view(name="create-sfx", file_path="references/kind/whoosh.md")`.
- Generated: the `sound` text and `seconds`, `engine`, `loop`, `prompt_influence`; no option vocabulary. `what_for` and `note` carry the rest.

## Boundaries

- Instrumental music: [music](../music/SKILL.md). Spoken words: [speech](../speech/SKILL.md). Several sounds placed in time: [mix](../mix/SKILL.md).
- Sound under picture, such as UI beats: [tour](../tour/SKILL.md), [promotion](../promotion/SKILL.md).

## Examples

No stored example; propose the leaf's representative sample unit: one short SFX (a kernel for a UI tone, or a described sound), a few seconds long.
