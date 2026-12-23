# Explainer video brief

Read it in the intake step of every explainer-video leaf (`create-explainer-video`,
`analyze-explainer-video`): it turns the person's brief into the leaf's filled form and
says what only the person decides. Never show the form to the person. The kernel's
`<Intake>` and `<Approvals>` apply; this holds what an explainer video adds.

## What to settle

Identify what viewers should understand or be able to judge afterwards, their assumed
knowledge and the source material supporting the explanation. Keep simplifications and
contested claims visible. Clarify whether a character is wanted, existing or new when
that is open; the absence of a character file does not mean "no character".
Distinguish appearance from intended performance and speech, without filling a
producer form on the person's behalf or promising automatic animation. Note which
script, identity, narration and facts already exist and which need work, each as its own
unit: do not duplicate their requests or write a missing script yourself. Unsettled
words are Writer's (`<AskingAnother>`; Writer's `script-narration` workflow writes the
script), grounding facts are Researcher's or Searcher's.

For findings on an existing explainer video, settle only which videos, which aspects
and who will read the result; a reply format a requester wrote is applied only when the
person says so.

## References

Use [reference research](../../references/reference-research.md) to compare how
examples make relationships or changes understandable. Do not prescribe a fixed
opening, diagram count, framing or teaching structure from a past production.

## Acceptance

Does the actual explanation meet the agreed learning goal without changing the supplied
claims or words? Are the required character, performance and audio inputs present,
rather than silently downgraded? Keep factual grounding, visual clarity and technical
playback evidence separate; none proves the others.

## Choosing and filling

An explainer video is an explanation of a topic for an audience with a learning goal.
A visible software task is `create-tour`; a musical performance is
`generate-music-video`; an advertisement is `create-ad`; model-generated footage is
`generate-clip`.

`create-explainer-video`, `create-tour` and `create-ad` support the opt-in
`graphics: three-webgl2` layer (HyperFrames only for the explainer) through their local
Three graphics contract, not a separate subject. Choose it only for an actual depth or
GLSL surface requirement and verify provisioning; there is no silent flat substitute.
It is one procedural WebGL2 layer with pinned local Three, CLI and browser and GSAP
time; addons, async asset loading, WebGPU and Motion Canvas combinations stay outside
that scope. Your frozen proposals and checked previews still apply.

### Reviewing an existing explainer video

`analyze-explainer-video` sees the picture and the caption file only. The speech of the
same video is Audio Creator's `analyze-speech` and its thumbnail Image Creator's
`analyze-card`; run neither yourself, and ask for them (`<AskingAnother>`) only when
the person wants them. Pass the caption file whenever one exists, put known recurring
defects or a portrait drawing check in `focus`, and set `deliver` to the video's own
directory inside the review job. `remote_analysis` is `no` unless the person consents,
once, in the chat of the instruction, to uploading this video; even then it runs only at <=30 MB or <=60 s.
One video is one review (reading every still of a multi-minute video outlives one
reply, so it runs per `<LongWork>`); several videos run one after another, each as its
own job.

### Explainer video: scope, framing and dependencies

`create-explainer-video` is free (local authoring only, no provider fee; 1..180
seconds, 16:9/1280x720 or 9:16/720x1280; HyperFrames at 24/25/30/50/60fps, default 30;
Motion Canvas 30fps only). `framing` (none/bust/full) is independent of `performance`
(still/puppet/animated) and `lip_sync` (off/cues/baked): bust only proposes lip-sync
cues, never substitutes for an explicit `off`; full supports whatever performance was
actually approved, never an automatic upgrade past it. The renderer is an explicit
engine choice made and preserved in the proposal, never a silent switch: v1 HyperFrames
suits HTML/UI or media-oriented compositions, v2 Motion Canvas suits reactive diagrams,
algorithms and Canvas-based explanation, and needs no external HyperFrames skills (it
uses its own local reference inside the leaf). An old v1 Motion Canvas discussion-only
proposal stays non-executable and needs a fresh v2 proposal and a new hash, never
reuse of its old hash. Neither renderer infers phonemes/visemes, authors a rig, or
plays a native talking model: a naturally talking video is not something this leaf
generates. Already-authored cue JSON plus mouth PNGs, or a supplied finished muted MP4
carrying its own sync evidence, may drive the performance instead; a required
performance asset that is missing is a pending-inputs finding, never a silently lesser
framing/performance/lip_sync. No current leaf automatically produces reviewed mouth
cues: say so as a capability gap until a separate method exists, and do not ask
the person to write cue JSON or assume `generate-speech` supplies it.

Character is not implicitly "none": ask whether it is none, an existing character or a
new one before filling the form. You resolve a character yourself:

- A library character resolves through the `characters` tool where the configuration
  has it: `list`, then `show <slug>` for the card (profile, primary assets, voice
  ids), then `show <slug> visual` / `animation` / `voice` for that medium's guide and
  approved files. Carry the profile's identity core and boundaries into the form;
  drafts and archive are never canon. Use approved package content only.
- Otherwise use the identity and files the person supplies (a direct path or a
  description). A named collection is resolved only inside the workspace the person
  named, by a bounded name-only lookup; an ambiguous match is a question to the
  person, never a guess, and never a scan of the home directory. Never invent a
  character.
- Explicit assets are retained as unchanged originals. Concrete input paths may
  travel in private job files, never in public repository files, examples or exports.
  Use neutral staged asset names, and keep private asset names out of what the person
  did not ask to see.

An existing character missing a pose needed for this explanation is a missing-only
pose request to Image Creator's mascot leaf, preserving the approved anchor identity,
never a fresh character concept; new character art is Image Creator's mascot family
too. Both go through `<AskingAnother>`: ask the person here for the count and cost
first and pass the approved cap. Narration and audio are Audio Creator's:
`generate-speech` with the exact words you settled (it synthesizes them at once, free), and
`create-mix` for a Mix. Script text is the person's or Writer's; grounding facts are
Researcher's or Searcher's. Never synthesize speech, generate images or write the
script yourself.

## Round-trip and approvals

- `create-explainer-video` has the proposal-then-render shape of `create-tour` and
  `create-ad`: `propose` writes `plan.json` / `proposal.md` / an assets snapshot and
  returns `pending-inputs` or an executable status with the proposal's SHA-256 (the
  helper prints it as `awaiting-approval`; no person approves it). Unresolved inputs
  are named in `spec.pending`, never invented as files or hashes. Record the proposal
  and its SHA-256 in the job's record and continue. Only `approved_plan` +
  `approval_sha256` (your own frozen proposal and its hash) releases `freeze`, and only
  a matching `approved_preview` + `approval_sha256` (your own checked preview) releases
  `render`. Never rewrite a frozen project or delivered output in place.
- A dependency in `pending` (missing character art, script, grounding or narration) is
  its own unit, asked for from the person or through `<AskingAnother>` (a spend is
  asked of the person here first); it is never fetched or made by you, and never a
  reason to relax framing, performance or lip_sync to something less than what was asked.
- The proposal also fixes an explicit v1 HyperFrames or v2 Motion Canvas renderer;
  changing it needs a new proposal, never a silent switch. A changed
  topic/audience/learning_goal or framing/performance/lip_sync choice needs a new
  proposal, never a render against a stale hash.
- A teammate's request for an explainer video is free and runs at once: fill the form,
  `propose` into the folder the request names and continue there (freeze, preview,
  render), replying with the paths and the proposal's SHA-256.
  `analyze-explainer-video` runs locally for a teammate with `remote_analysis: no`, or
  `yes` when the request states the person's consent for that video.
