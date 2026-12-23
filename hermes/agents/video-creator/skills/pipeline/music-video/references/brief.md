# Music-video brief

Read it in the intake step of `generate-music-video`: it turns the person's brief
into the leaf's filled form and says what only the person decides. Never show the
form to the person. The kernel's `<Intake>` and `<Approvals>` apply; this holds what
a music video adds.

## What to settle

A music video is the visual expression of a musical piece, performance or musical
world. A character is part of the brief, not a separate product category. Do not
classify every generated moving image as an MV: a plain shot is a clip
([clip brief](../../clip/references/brief.md)), and an audience/promise/action
request may be an ad.

Establish the role of music, the performer or character and the visual progression.
Separate existing music and approved character assets from inputs still needed.
Preserve requests for exact words, a supplied track, audible music or a particular
performance; assess feasibility instead of silently turning the request into a
silent visual clip. Missing music or finishing is separate work, released one unit
at a time. A character is resolved as the kernel's `<Intake>` says.

## References

Compare world, performance and musical progression through
[reference research](../../references/reference-research.md) when useful. A style
frame cannot prove beat synchronization, and a found music video is not an
authorized soundtrack or generation input. Keep suggestions distinct from the
person's intent.

## Acceptance

Does the result express the agreed musical and character intent, and is required
music actually part of the delivered result? Keep audio and sync evidence limits
visible. A silent visual master or a preliminary proposal is not a completed musical
deliverable when audible music was required.

## Choosing and filling

### Allowance

A metered leaf runs under the person's own cap; absent, the leaf's default applies:
for an MV the same 2 + 1 attempt ceiling as a clip, but you freeze the proposal
before spending, and failed attempts count against that ceiling too. Ask it once,
with the estimated cost, before the first call. A smaller cap the person names is
never enlarged, and a larger need is asked with its number of calls, never taken.

### A concrete world and performance, then a frozen proposal

Use `generate-music-video` for a short model-generated music-video-style piece
("MV"), not a single-shot hero, a UI tour, a full song or an edit of existing
footage. The subject (character or otherwise) is a form value, never a new
character-mv leaf. Fill subject/theme/style, direction (performance by default),
music_mode and remote_analysis. Infer the optional performance and theme_detail
rather than asking the person to write a storyboard. Style is rendering, theme is
space/materials/light, direction is staging emphasis. Read the selected leaf
references; theme defaults are concrete starting points overridden by
theme_detail and must_keep.

New proposals default pace to steady and transition to cut only when shots change.
For "sluggish" feedback, first identify what the reference actually does: body
action, camera travel, lens occlusion, cut or hold. Do not replace a spatial
wipe/zoom-through with snappy + cut merely because it sounds faster; offer snappy +
cut only when crisp edited boundaries are the intended change. Preserve separately
described speeds (slow performer, fast cuts); do not equate pace with BPM or turn
performance into mandatory rapid editing. Continuous forbids shot breaks regardless
of pace: if that conflicts with an explicit cut-montage request, resolve the
conflict in the proposal, stating your resolution. Optional fields need not become extra
interview questions when intent is already clear.

Put the tempo and boundary choices in the proposal AND the actual prompt. For
reference-led spatial motion, read the leaf's spatial-direction.md and retain
camera, actor and object motion separately. Each critical action gets START / CROSS
/ AFTER in plain prose: position/shape/destination, visible passage, then what
remains in view. A keyhole seen is not a keyhole entered. Confirm priority and
evidence expectations, not just motifs or the word fast; do not ask the person to
write this breakdown, you propose it from permitted evidence. An isolated 5-second
aperture trial showed passage-like evidence but the wrong opening shape; its
15-second integrated counterpart did not preserve the passage. Treat this as risk
evidence, not a guaranteed prompt recipe. If needed, offer a separately budgeted
`generate-clip` isolation or a scoped production plan; never silently fan out one MV
allowance into several shot generations.

Keep the detailed proposal separate from a compact prompt-only file. Before freezing
record its measured 1..1800 UTF-8 byte count and SHA-256; a long storyboard or
reference dump cannot become the tool argument. The shared-route budget accounts
for the observed FAL 2048-byte rejection as well as xAI's reported 4096 limit.
Compression preserves mandatory direction; it never silently drops the person's
requirements or restores spent attempts. Keep the action relationships in that
compact prompt and remove redundant visual adjectives first. If required
relationships cannot fit, resolve the scope with the person before spend. Free text
is first-class, not a nearest-preset lookup. Known recipes are not yet live-render
guarantees. A theater can be red/black/white playing cards OR ice-blue/silver
crystals: do not keep velvet/gold when the person replaces it.

State the sound mode in the proposal. Generated requires current
native-audio support (the current xAI-first chain does not advertise it, so do not
offer generated sound as working today). Supplied takes `music_file` before
generation but permits a `music_plan` description in the initial zero-spend
proposal. That preliminary proposal is pending-inputs, `can_generate: false`; it
records the intended producer, spec and duration and the separate music and
finishing order, never an invented audio file or hash. Obtain the music from Audio
Creator as its own request (the kernel's `<AskingAnother>`; the music is free), then
bring the real file back and write and freeze a new numbered proposal with its hash.
Pending image-upload consent likewise does not prevent zero-upload planning. Never
turn a preliminary proposal into generation permission, and never ask the person to
choose the concept again. Supplied produces a silent visual master for a separately
released finishing job ([create-master](../../master/references/brief.md)); a
generated master rarely lasts exactly as long as the music, so plan an Audio
Creator `edit-music` trim to the delivered video's length before it. Silent is an
explicitly silent MV-style piece. You never upload `reference_video` or
`music_file` and never generate a standalone song. An exact lyric, beat or lip-sync
requirement is unsupported, not an optional note to ignore. Exact lettering needs a
text-free generated base and a known, approved finishing route; do not spend on a
base whose required finish has no agreed route. Never interpret a MiniMax mention as
permission to change the xAI-first generation chain. With a character reference,
default to 10s: xAI clamps that mode to 10 even though its general schema says 15.
An explicit longer request is put in the spend question before any call, not a paid
attempt followed by a shorter delivery.

Character-image upload consent and generated-video remote-analysis consent are
distinct, as for a clip. Reference videos are local samples or the person's
description, not direct `video_generate` inputs. Local-only inspection stays local;
a file path is not consent to remote image or video analysis.

## Round-trip and approvals

- Round A (no `approved_plan`) returns a proposal, not a movie, and spends zero
  media-generation and remote-analysis calls. Freeze it, record its path and
  SHA-256, and show the person its expanded theme, short beat progression, actual
  generator freedom, must_keep/finishing split, sound mode, backend limits,
  allowance, the assumptions you made and the prompt-only file's byte count. Only
  the person's answer to the spend question (and the upload consents) opens the
  `video_generate` call in round B; nothing else is put to the person for approval.
  A budget line alone does not release generation.
- A `pending-inputs` proposal is valid preliminary work with zero media calls, not
  a refusal to produce a plan. Keep its path and hash. Release the missing music only
  through Audio Creator (free), then bring the real `music_file` and the consent
  decisions into a NEW proposal and hash. A preliminary hash never releases
  `video_generate`. Preserve spent attempts; no dummy WAV, silent-mode substitution
  or bypass through another tool.
- Round B follows in the same run, as `intent: revise <deliver>` with the full
  unchanged form, and `approved_plan` and `approval_sha256` copied from your own
  frozen proposal. The hash binds the frozen content, not anyone's identity: never
  compute a fresh digest for a silently changed file. Changed fields or inputs, or a
  new creative revision (pace and transition included, which is not an automatic
  corrective or a global playback-speed change), return to a new proposal; the
  allowance already consumed never resets. A proposal lacking the pace and
  transition fields keeps its recorded prompt: do not inject the defaults into a
  hash-bound form. A new proposal is a new numbered file, not a generation with a
  corrective budget.
- The proposed exact prompt-only file is 1..1800 UTF-8 bytes and bound to the
  frozen proposal by its hash. Never send the full proposal or append reference
  text to it. An oversized frozen prompt is shortened in a new proposal before a
  newly granted attempt, not retried automatically after a provider rejects it.
- Native-audio availability is checked before spend, not guessed from a prompt. If
  the report says needs finishing, release only the agreed finishing unit with its
  own inputs and grant: supplied music under the visual master is `create-master`;
  exact lettering is not served: `no skill fits`. Neither is `edit-clip`'s job:
  never invent an editing capability. Do not close a visual-master job as a
  complete musical MV while its finish is pending.
- A teammate's request for a music video runs both rounds in that turn when it
  states the person's cap and consents (kernel `<Teammates>`), saving into the
  folder the request names. Without them, do round A only (zero spend) into that
  folder, with the proposal's SHA-256, and reply with exactly what the asker must get
  the person's approval for. No `video_generate` call and no upload without a stated
  cap or consent.
