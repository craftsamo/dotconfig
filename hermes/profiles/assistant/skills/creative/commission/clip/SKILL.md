---
name: commission-clip
description: "Commission clip: a short moving moment, or changes and findings on an existing segment, by video-creator's clip leaves."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["commission", "clip", "creative"]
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

# Commission — video-creator: clip

Clip - a moving moment. Read
[commissioning](../../../technic/creative-commissioning/SKILL.md) first: every
creative job requires the `creative-commissioning` technic, loaded with
`skill_view(name="creative-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/creative-commissioning/SKILL.md`). It holds
what every creative job shares; this workflow holds what a clip adds: its Client
guide for the technic's Plan (Use, Client decisions, References, Acceptance) and
its commissioning for the technic's Execute (Leaves, Choosing and filling,
Transport, Round-trip and approvals).

## Use

A short moving event or changes/findings on an existing segment. A music-led
world belongs to [commission-music-video](../music-video/SKILL.md), a task demonstration to
[commission-tour](../tour/SKILL.md), and persuasion to [commission-ad](../ad/SKILL.md). A file extension does
not decide the outcome or production method.

## Client decisions

Establish what should happen, what the viewer should notice and whether the
clip is the final piece or an input to later assembly. For existing footage,
preserve the chosen source and intended range; ask only when the segment is
ambiguous. Clarify whether sound and continuous motion are required rather
than assuming them from the word video. Separate source-upload and remote
analysis permissions, and let the hands establish feasible scope.

## References

When motion is unclear, use [reference research](../../../technic/creative-commissioning/references/reference-research.md) to
identify the desired event or movement. Record whether an example was viewed
as moving footage or only sampled frames; stills do not establish timing.

## Acceptance

Does the returned evidence show the intended event without losing protected
content? Is the result usable in its stated role? Preserve uncertainty about
continuous motion, looping and sound rather than deriving them from metadata
or a few attractive frames.

## Leaves

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| one short silent generated shot, from text or a starting still, in a named/described style | `generate-clip` | metered, 1-15 seconds, 720p request, default 2 variants + 1 corrective; input-upload and remote-analysis consent are distinct |
| trim/fit/mute/re-encode one existing segment as MP4/WebM/GIF | `edit-clip` | free of generation, at most 60 seconds; contain by default; GIF repeat is playback metadata, not seamless motion |
| technical and visual findings on one short clip, no new video | `analyze-clip` | at most 60 seconds; local samples or one consented remote full-clip analysis; timestamps and explicit unverified checks |

Unsupported fields or a failed production are findings for the user, never a silent switch to another method.

## Choosing and filling

### Budget

A metered leaf takes a `budget:` line; absent, the leaf's default applies —
for clip: 2 variant attempts + 1 corrective total, including failed
video_generate invocations.

### A photo that leaves the machine

For clip, load the form rather than borrowing image defaults. Ask for the
subject/use, one motion/camera direction and a style; aspect defaults to
16:9 and duration to 5 seconds. A native still to animate is `source`,
appearance guidance is `reference` (one image). Both require
`upload_inputs: yes` before generation. `remote_analysis: yes|no` is a
separate decision for generated or supplied video: yes uploads the clip
to the configured analysis provider; no leaves temporal/audio QA
unverified. Ask in the same question round, not after production. The
handoff must carry that consent or explicitly request remote
analysis; never infer consent from a bare local file path. No TTS happens
inside VideoCreator; tour narration uses completed audio-creator inputs,
joining finished clips under a finished soundtrack is [create-master](../master/SKILL.md),
and other narration/assembly is not served: `no skill fits`.

For edits, destination (landscape/portrait/square/exact size) and fit
(contain/cover) are separate. Default contain avoids losing edges. GIF
loses audio and `loop` only controls GIF playback; do not promise a
seamless animation or silently discard sound. A topic/audience explainer
now has a served route ([create-explainer-video](../explainer-video/SKILL.md));
requested work still outside every served contract (multi-shot montage,
ComfyUI, pixel-grid animation, or explicit Manim work) is not served:
`no skill fits`, decided up front rather than forced into clip and falling
back after failure. An unsupported requested renderer is a capability
finding; never substitute another renderer or workflow.

## Transport

`generate-clip` is metered and runs in a resident session: use the generic
`generate` row (`kind="work"`) in [commissioning](../../../technic/creative-commissioning/SKILL.md)'s transport
table. `analyze-clip` is free and bounded one-reply: use the generic
`inquiry` row there instead.

## Round-trip and approvals

For analyze-clip, `deliver` may be omitted: its report and scratch evidence
are the result, not a new movie. A free video analysis may approach the
reply window; use `kind="work"` when the estimate exceeds it rather
than repeating a request that may still be running.

For generate-clip, relay `upload_inputs`/`remote_analysis` exactly as
approved and unchanged: the leaf itself asks a question before any
upload when `source`/`reference` is supplied without `upload_inputs: yes`,
and treats a bare local file path as no consent for `remote_analysis`.
Transport is not an additional grant — do not infer consent yourself to
speed up the handoff.
