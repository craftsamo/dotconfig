---
name: advise-promotion
description: >-
  Advise promotion: an authored launch, brand or sizzle piece of 3–60 s drawn in
  HTML/CSS/SVG/GSAP, for directions and changes on video-creator's promotion
  leaf.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: creative
    tags: [creator, advise, promotion]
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

# video-creator: promotion

Creator's workflow for one subject: what video-creator's promotion leaf can
express. The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; this says what it can express.

## Leaves

- `create-promotion` — an authored promotion piece (launch, brand or sizzle video, feature reveal, kinetic type, logo sting, PV or showcase reel of a store, site, product or event) drawn in HTML/CSS/SVG/GSAP; a structure storyboard comes first, then the look is iterated.

## Range

- 3–60 s (default 15); aspects 16:9 (default), 9:16, 1:1, 4:5; 24–60 fps (default 30).
- Built from supplied photos, page stills, footage, logos and fonts, or entirely drawn when none are supplied; exact copy fixed by the client, else proposed in the storyboard. Facts come only from the material or the client.
- `reference` is read locally; `reference_use: inspiration` (default) borrows the feel, `reproduce` keeps the same beats, timing and look. Reproducing a third party's brand needs the client's permitted-use statement.
- Series: `series_of` points at an earlier episode; the next one shares the look and ending and swaps the content.
- Audio is a finished WAV or cue list from audio-creator; silent is a stated choice. No image generation, speech or music inside the leaf.
- Not expressible: UI task tours, claim-and-CTA ads, learning explainers, generated footage.

## Where directions go

- Authored video: the producer writes the storyboard. The direction travels in `note` (plus `style`, `direction`, `what_for`) with named techniques from the shared motion vocabulary: `skill_view(name="motion-vocabulary", file_path="references/core.md")`; depth work: video-creator's `references/three-graphics.md`.
- `style` and `direction` are free text here; `create-promotion` holds no per-option files, only `references/authoring.md`.

## Boundaries

- UI walkthrough: [tour](../tour/SKILL.md). One claim, one action: [ad](../ad/SKILL.md). Learning goal: [explainer-video](../explainer-video/SKILL.md). Recurring characters in a narrative: [story](../story/SKILL.md).
- Footage drawn by a model: [clip](../clip/SKILL.md) or [music-video](../music-video/SKILL.md). Joining finished parts: [master](../master/SKILL.md).

## Examples

No stored example; propose the leaf's representative sample unit: a short storyboard-approved draft (one beat sequence) before the full piece.
