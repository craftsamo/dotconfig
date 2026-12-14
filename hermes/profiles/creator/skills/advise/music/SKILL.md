---
name: advise-music
description: >-
  Advise music: instrumental BGM or short cues of up to 60 s in a named mood,
  style and development, and edits or analysis of existing music, for
  directions and changes on audio-creator's music leaves.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, music]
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

# audio-creator: music

Creator's workflow for one subject: what audio-creator's music leaves can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `create-music` — instrumental BGM or a short melodic cue composed as a deterministic electronic score; no model or network; a proposal comes first.
- `generate-music` — the same kind of piece from a described sound, by local Stable Audio 3 Medium (default) or an explicitly chosen paid fal engine; a proposal comes first.
- `edit-music` — trims, repeats to length with a crossfaded loop seam, fades, gain or loudness normalization of one existing file into a new master.
- `analyze-music` — tempo, beat, key, chord and structural-boundary estimates, plus format and loudness, on any existing music file.

## Range

- Created or generated: 1–60 s, instrumental only. `create-music` uses five waveforms (sine, triangle, pulse, fm-bell, noise); `generate-music` reaches real-world and sampled instruments, approximately.
- Mood (`theme`): warm, playful, dreamy, tense, uplifting. Development (`direction`): steady, gradual-build, contrast, motif-return. Closing (`ending`): resolve, fade, loop. Tempo, key, meter, melody and harmony can be named in words.
- `create-music` styles: minimal-electronic, chiptune, ambient-synth. `generate-music` styles: ambient, electronic, lofi, acoustic, jazz, orchestral.
- `reference_audio` is a local reference only, with `reference_focus` saying what to borrow.
- Edits and analysis accept up to 600 s; edits never resynthesize; analysis gives no genre, mood or instrument verdict.
- Not expressible: songs with lyrics or singing, sound effects, mixing.

## Where directions go

- `theme`, `theme_detail`, `style`, `instrumentation`, `direction`, `tempo`, `ending`, `must_keep`, `note`.
- One file per option under `references/themes/`, `references/styles/`, `references/direction/`, `references/ending/` of `create-music` (and `generate-music`), e.g. `skill_view(name="create-music", file_path="references/direction/gradual-build.md")`.

## Boundaries

- Whole songs with lyrics: not served. Short sounds: [sfx](../sfx/SKILL.md). Spoken words: [speech](../speech/SKILL.md). Placing music with speech and effects: [mix](../mix/SKILL.md).
- Music for a generated piece: [music-video](../music-video/SKILL.md); under joined picture: [master](../master/SKILL.md).

## Examples

No stored example; propose the leaf's representative sample unit: the numbered proposal and one short cue (10–20 s) in one mood and style.
