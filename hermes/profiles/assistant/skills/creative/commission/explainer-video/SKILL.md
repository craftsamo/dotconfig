---
name: commission-explainer-video
description: "Commission explainer-video: a topic explained to an audience with a learning goal, or findings on an existing explainer video, by video-creator's explainer-video leaves."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["commission", "explainer-video", "creative"]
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

# Commission — video-creator: explainer-video

Explainer video - make understanding possible. Read
[commissioning](../../../technic/creative-commissioning/SKILL.md) first: every
creative job requires the `creative-commissioning` technic, loaded with
`skill_view(name="creative-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/creative-commissioning/SKILL.md`). It holds
what every creative job shares; this workflow holds what an explainer video adds: its Client
guide for the technic's Plan (Use, Client decisions, References, Acceptance) and
its commissioning for the technic's Execute (Leaves, Choosing and filling,
Transport, Round-trip and approvals).

## Use

An explanation of a topic for an audience with a learning goal. A visible
software task is [commission-tour](../tour/SKILL.md); a musical performance is
[commission-music-video](../music-video/SKILL.md).

Inspecting explainer videos that already exist for defects is findings-only
work, not a new film: Execute runs it with the `video-inspection` technic and
its `explainer` reference. Settle here only which videos, which aspects and who
will read the result; a reply format the requester wrote is applied only
when the user says so.

## Client decisions

Identify what viewers should understand or be able to judge afterwards,
their assumed knowledge and the source material supporting the explanation.
Keep simplifications and contested claims visible. Clarify whether a character
is wanted, existing or new when that is open; absence of a character file
does not mean "no character". Distinguish appearance from intended performance
and speech, without filling a producer form or promising automatic animation.
Note which script, identity, narration and facts already exist and
which need work for Execute, which releases each dependency as its own unit; do not duplicate
their requests or author a missing script yourself: Writer's
`script-narration` workflow writes it.

## References

Use [reference research](../../../technic/creative-commissioning/references/reference-research.md) to compare how examples make
relationships or changes understandable. Do not prescribe a fixed opening,
diagram count, framing or teaching structure from a past production.

## Acceptance

Does the actual explanation meet the agreed learning goal without changing
approved claims or words? Are required character/performance/audio inputs
present, rather than silently downgraded? Keep factual grounding, visual
clarity and technical playback evidence separate; none proves the others.

## Leaves

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| findings on one existing explainer video: on-screen text, caption-versus-picture, overlaps, phone-size text, figure and portrait drawing defects, and its claims verbatim | `analyze-explainer-video` | free, up to 600 seconds, kind="work"; `remote_analysis` defaults to no unless the user consented to uploading this video, and even yes runs only at <=30 MB or <=60 s (otherwise reported as not run); no speech, thumbnail, likeness or fact verdict; findings.md/claims.md land under `deliver` |
| a bounded local-authored explanation of a topic for an audience with a learning_goal | `create-explainer-video` | free, 1..180 seconds, always kind="work"; explicit v1 HyperFrames or v2 Motion Canvas render (never a silent switch; an old v1 Motion Canvas discussion-only proposal needs a fresh v2 proposal and approval), 16:9 (1280x720)/9:16 (720x1280), HyperFrames at 24/25/30/50/60fps (default 30), Motion Canvas 30fps only; framing none/bust/full separate from performance still/puppet/animated and lip_sync off/cues/baked; missing character/script/grounding/audio inputs return as dependency requests, never invented; propose/freeze/snapshot/render mirrors Tour/Ad's proposal-then-approval shape |

create-tour, create-ad and HyperFrames create-explainer-video
support opt-in graphics: three-webgl2 through their local Three graphics
contract, not a separate subject. you select it for actual depth or GLSL
surface requirements and verifies provisioning; no silent flat substitute.
It uses one procedural WebGL2 layer with pinned local Three/CLI/browser and
GSAP time. Addons, async asset loading, WebGPU and Motion Canvas combinations
remain outside that scope. Existing exact proposals and previews still apply.

## Choosing and filling

### Reviewing an existing explainer video

`analyze-explainer-video` sees the picture and the caption file only. The
speech of the same video is audio-creator's `analyze-speech`
([speech](../speech/SKILL.md)) and its thumbnail image-creator's `analyze-card`
([card](../card/SKILL.md)); a whole inspection of one or more videos is run by the
`video-inspection` technic (its `explainer` reference), which sends all
three and keeps the findings in one ledger. Pass the caption file whenever one exists, put known
recurring defects or a portrait drawing check in `focus`, and set `deliver`
to the video's own directory inside the review job.

### Explainer video: scope, framing and dependencies

`create-explainer-video` is for a topic explained to an audience toward a
learning_goal — never a UI task walkthrough ([create-tour](../tour/SKILL.md)), an
advertisement ([create-ad](../ad/SKILL.md)), or a model-generated music-video-style piece
([generate-music-video](../music-video/SKILL.md)). Always `specialist_call(kind="work")` even
though it is free (local authoring only, no provider fee; 1..180 seconds,
16:9/1280x720 or 9:16/720x1280; HyperFrames at 24/25/30/50/60fps, default
30; Motion Canvas 30fps only). `framing`
(none/bust/full) is independent of `performance` (still/puppet/animated)
and `lip_sync` (off/cues/baked): bust only proposes lip-sync cues, never
substitutes for an explicit `off`; full supports whatever performance was
actually approved, never an automatic upgrade past it. Renderer is an
explicit engine choice made and preserved in the proposal, never a silent
switch: v1 HyperFrames suits HTML/UI or media-oriented compositions, v2
Motion Canvas suits reactive diagrams, algorithms and Canvas-based
explanation — it needs no external HyperFrames skills, using its own
local reference inside the leaf instead. An old v1 Motion Canvas
discussion-only proposal stays non-executable and needs a fresh v2
proposal and a new approval, never reuse of its old hash. Neither renderer
infers phonemes/visemes, authors a rig, or plays a native talking model:
a naturally talking video is not something this leaf generates on its
own. Already-authored cue JSON plus mouth PNGs, or a supplied finished
muted MP4 carrying its own sync evidence, may drive the performance
instead; a required performance asset that is missing is a pending-inputs
finding, never a silently lesser framing/performance/lip_sync. No current
hands leaf automatically produces reviewed mouth cues. Report that capability
gap until a separate method is approved; do not ask the user to write cue
JSON or assume generate-speech supplies it.

Character is not implicitly "none": ask whether it is none, an existing
character or a new one before filling the form. An existing character
missing a pose needed for this explanation is a missing-only-pose
generation request through the fitting image-creator mascot leaf,
preserving the approved anchor identity, never a fresh character concept.
New character art routes through image-creator's mascot family, script
text through Writer's `script-narration` workflow (write; never you
composing the script yourself), grounding facts through researcher as needed, and narration/audio
through audio-creator — each is its own separately released, separately
budgeted/approved unit, sequenced the same way as any other composite request
([commissioning](../../../technic/creative-commissioning/SKILL.md)).
VideoCreator never calls those hands/peers directly; a form that needs
one comes back to you as a dependency request, not a `no skill fits`.

A character from the library resolves through the `characters` tool:
`list`, then `show <slug>` for the character card (profile, primary assets,
voice ids), then `show <slug> visual` / `animation` / `voice` for that
medium's guide and approved files. Carry the profile's identity core and
boundaries into the form; drafts and archive are never canon. Any other
workspace/asset root and private asset names are
yours to resolve, never VideoCreator's: prefer a direct path or an
identity you already hold, else a bounded name-only lookup inside your
own known workspace; an ambiguous match is a question to the user,
never a guess, and never a broad scan of the whole home directory.
Explicit assets are retained as unchanged originals. Concrete input paths may
travel in private job forms/specs for execution, never in public repository
files, examples or exports. Use neutral staged asset names; private proposals
are not automatically public-safe documents. Its lifecycle mirrors Tour/Ad's
proposal-then-approval shape:
`propose` writes `plan.json`/`proposal.md`/an assets snapshot and returns
`pending-inputs` or `awaiting-approval` with the proposal's SHA-256 —
unresolved inputs are named in `spec.pending`, never invented as files or
hashes. Only `approved_plan`+`approval_sha256` releases `freeze`, and
only a matching `approved_preview`+`approval_sha256` releases `render`;
never self-approve, and a frozen project or delivered output is never
rewritten in place.

## Transport

| Leaf | Transport |
| --- | --- |
| video-creator's `create-explainer-video` | `specialist_call(target="video-creator", message=<the text>, kind="work")` even though free; the propose/freeze/snapshot/render rounds and any dependency-request round-trip are not one-reply work |
| video-creator's `analyze-explainer-video` | `specialist_call(target="video-creator", message=<the text>, kind="work")`, one conversation per video; reading every still of a multi-minute video outlives one reply. Several videos run as parallel conversations |

## Round-trip and approvals

For `create-explainer-video`, keep the propose/freeze/snapshot/render turns
in one specialist work conversation the same way as
[create-tour](../tour/SKILL.md). Relay
`propose`'s `pending-inputs`/`awaiting-approval` result and show the user its
proposal SHA-256 for approval before anything else; never invent a file or
hash for an input the spec marked pending. A dependency request the hands
return (missing character art, script, grounding, or narration) is a
finding for you to release as its own separately budgeted/approved unit
through image-creator/Writer's script workflow/researcher/audio-creator — never something
VideoCreator fetches itself, and never a reason to relax framing/
performance/lip_sync to something less than what was asked. The proposal
also fixes an explicit v1 HyperFrames or v2 Motion Canvas renderer; changing
it needs a new proposal too, never a silent switch, and an old v1 Motion
Canvas discussion-only proposal cannot be resumed as a render — only a
fresh v2 proposal and approval can. Only a
matching `approved_plan`+`approval_sha256` releases `freeze`, and only a
matching `approved_preview`+`approval_sha256` releases `render`; a changed
topic/audience/learning_goal or framing/performance/lip_sync choice needs
a new proposal, never a render against stale approval text. Never resolve
or relay your private asset root/name in the handoff text beyond
what the leaf's form actually needs.
