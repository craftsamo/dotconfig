# Tour brief

Read it in the intake step of `create-tour`: it turns the person's brief into the
leaf's filled form and says what only the person decides. Never show the form to the
person. The kernel's `<Intake>` and `<Approvals>` apply; this holds what a tour adds.

## What to settle

Establish the viewer's starting point, action and visible successful outcome.
Distinguish the actual product or source from examples offered only for design
direction. Preserve whether the person wants a reconstruction, supplied footage or
an authorized capture; do not infer one from a URL. Carry known screen/copy fidelity
requirements and the approved access scope. Unavailable capture is a capability
finding, not permission to record the desktop or attach to an authenticated session as
a fallback.

## References

Compare task clarity and information focus through
[reference research](../../references/reference-research.md) when useful. Do not
mistake another product's animation for evidence of this product's actual behavior. No
login or private-region capture merely to find design inspiration.

## Acceptance

Can the viewer follow the agreed task and identify its outcome? Are the required
fidelity and scope preserved in the leaf's evidence? A reconstructed preview must not
be described as a real product recording or runtime test.

## Choosing and filling

A tour shows a task and its outcome. A topic explanation without a visible task is
`create-explainer-video`; an advertisement is not a tour merely because it shows a
product; authored launch, promo or brand motion is `create-promotion`.

UI task walkthroughs use `create-tour`: fill `what_for`/`audience` and `screen_mode`
recreate / supplied / capture (omitted = recreate). `reference` is inspiration or
context, `source` is provided actual local footage, `target` is a URL or app to
operate. Never demand per-step screenshots, the person's pixels or keystrokes, or
steps JSON. Propose semantic steps from the goal, audience and `start_state`; an
optional `flow` helps. The person owns semantic flow and fidelity approval (faithful,
or explanatory simplified, never invented real-product functions); you own the
task-local UI and motion authoring. Frame and background style belong to
presentation, not blind UI reskinning.

Intro and outro default ON (title-reveal / result-hold). Offer the three reference
examples with `other: true`, not an exhaustive menu. Preserve custom directions
verbatim; an unresolved one needs ONE question or a concrete proposed beat. Only an
explicit `none` omits one, never absence or a blank. The whole tour is <=60 seconds.
Pass `fps` (24/25/30/50/60) only when the person names a rate; omitted stays 30 and
keeps earlier approvals matching.

URLs are context, not capture permission; sufficient text needs no image. Explicit
modes first produce `proposal-vN.md` and its SHA-256. A target URL alone is not
consent: the person approves target/scope reconnaissance before any access, then the
stateful actions, demo data, forbidden regions and budget before recording. You record
sanitized Web demos only through the leaf's wrapper, never through another agent or
the shared browser. Native capture, login recording and privacy redaction are
unavailable; retain the explicit mode and report the blocker. Supplied or captured
video stays footage with source-time mapping and explicit keep/mute. Old v1/v2
artifacts and approvals remain unchanged.

Narration is Audio Creator's `generate-speech` with the exact words the person
approved here (`<AskingAnother>`; it synthesizes them at once, free), delivered as a
finished WAV plus its words sidecar; unsettled words are Writer's. Never synthesize
speech or write the words yourself.

For a depth or shader requirement, the leaf's optional `graphics: three-webgl2` is an
implementation choice to propose, not a new default. Read its local Three contract and
confirm the installed support. It requires an explicit `screen_mode` / v3 and an
approved preview even if `preview: no` was requested. Preserve faithful UI and all
design states; do not use a shader to reskin protected product pixels. It is one
procedural WebGL2 layer with pinned local Three, CLI and browser and GSAP time;
addons, async asset loading, WebGPU and Motion Canvas combinations stay outside that
scope.

## Round-trip and approvals

- Carry approved semantics and the literal custom intro/outro/style directions, not a
  screenshot-per-step manifest. You author the UI, state changes and camera in
  task-local source, never in managed helper scripts. Preserve `screen_mode` and the
  reference / source / target distinction.
- For explicit modes, `approved_plan` + `approval_sha256` are the exact
  `proposal-vN.md` and its hash, filled only after the person approved that file in
  this chat, quoted. Consent to reconnaissance is not unlimited action consent.
  Capture's scope covers target and origins, start state, allowed actions, dummy data,
  forbidden actions and time/attempt ceilings. You record through `capture.py`, not a
  shared browser. No native capture or login/private-region fallback. Keep raw takes,
  approval hashes and action evidence private. Confirm real moving media and
  source-time mapping instead of screenshots; keep/mute audio must be explicit.
- Ordinary narration uses finished Audio Creator WAV and words inputs. For
  `audio_workflow: mix`, freeze the preliminary timing first, ask Audio Creator for
  `create-mix` with the timing file's path and hash, and let the person approve the mix
  proposal in Audio Creator's chat. When they say to continue, stage the verified bundle
  (the leaf's Mix receiving reference) before the formal video approval. Its distinct
  `captions.json` preserves clean-speech evidence; never reuse a speech-only
  `words.json` against the mixed WAV or play stems twice.
- The preview is a frozen source project and snapshots, not a finished MP4. After the
  person approves that exact preview in this chat, continue with `intent: revise` and
  `preview: no`: the leaf renders the unchanged approved project into a fresh final
  directory. Changed fields need a new source project and preview.
- Check that custom beats were actually rendered, not silently replaced by one of the
  three examples. Explicit `none` is the only omission instruction.
- A teammate's request for a tour: fill the form and save the zero-spend
  `proposal-vN.md` (with its scope) into the folder the request names; reply with its
  path and SHA-256 and say that the person approves it in your chat; the preview and
  the render follow there. No target is ever accessed and no capture is run in a
  teammate's turn.
