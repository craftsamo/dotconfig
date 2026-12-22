# Music brief

Read it in the intake step of every music leaf (`create-music`, `generate-music`,
`edit-music`, `analyze-music`): it turns the person's brief into the leaf's filled
form and says what only the person decides. Never show the form to the person. The
kernel's `<Intake>` and `<Approvals>` apply; this holds what music adds.

## What to settle

Establish the music's role, the intended mood, the listening context and whether it
is foreground or supports words or action. Distinguish existing tracks to retain
from new music to make. Preserve constraints such as no vocals or a particular
ending without promising the available method can satisfy them. The person
describes the result, not a score or a generation prompt: you develop the proposal
and state the allowance. A mood given only as an adjective or two is open: you may
ask Creator for directions (`<AskingAnother>`) and decide from its
recommendation, saying which direction you took.

## References

Record the examples the person gave and the person's description of what matters in them. Do
not claim you heard instrumentation, mood or musical quality from a file path or
numerical analysis. Reference audio does not automatically become conditioning
input, a licensed soundtrack or permission to upload it.

## Acceptance

Check the requested role, the preservation of supplied sources and the delivery
against the leaf's evidence and any listening feedback the person gives. Estimated
tempo/key or technical loudness is not a verdict on genre, instrument identity or
mood. Keep the frozen proposal distinct from the person's acceptance of the
finished cue.

## Choosing and filling

### Allowance

The local default allowance is 2 variants + 1 corrective (hard cap 8), and every
attempt counts, failures included, as in the [sfx brief](../../sfx/references/brief.md);
fal needs the person's spend approval of an explicit cap and USD estimate, never a default budget.
`create-music` and the deterministic `analyze-music`/`edit-music` spend no provider
fee. A smaller cap the person names (even one attempt) overrides the default and is
never enlarged.

### An authored score or a described cue, not a song

Music is scoped to instrumental BGM or a short melodic opener/closer, create and
generate at most 60 seconds (edit and analyze accept up to 600 seconds and 128
MiB). A full song with lyrics or singing, or standalone sound design, is `no skill
fits`, never approximated by either music leaf. Combining finished
speech/sfx/music sources onto one timeline is `create-mix`/`edit-mix` (see the
[mix brief](../../mix/references/brief.md)), never a music leaf approximating a
mixer.

Fill `what_for`/theme/style/duration and any optional
`direction`/`tempo`/`ending`/`must_keep`/`reference_audio` from the brief the same
way as for any other leaf: `theme_detail`/`must_keep` override conflicting theme
defaults, and `reference_audio` is never uploaded. A person who wants an objective
tempo/key/structure measurement from a reference file needs a separate
`analyze-music` run first, its findings fed back into this form.

An exact deterministic composition from the five closed score waveforms
(sine/triangle/pulse/fm-bell/noise) is `create-music`: free, zero network calls.
`minimal-electronic`/`chiptune`/`ambient-synth` are starting styles; custom
directions within the five-waveform palette remain valid. A described
real-world/sampled-instrument direction outside that palette is `generate-music`
instead; it defaults to the local Stable Audio 3 Medium engine (`engine` omitted,
$0 spend, seed-controlled, default `style` options
`ambient`/`electronic`/`lofi`/`acoustic`/`jazz`/`orchestral`), with an explicitly
named `fal:stable-audio-3-medium` request as the one metered path, gated on the
person's spend approval of the attempt cap and USD estimate, asked once, exactly
like generate-sfx's fal alternative, and with no automatic fallback in either
direction.

`edit-music` changes an existing file (trim/loop-crossfade/fade/gain/two-pass LUFS
normalize) and never resynthesizes: a defect in the actual composed music goes back
to a `create-music`/`generate-music` proposal, not a hand-patched edit.
`analyze-music` returns tempo/beat/key/structural-boundary findings only, with
half/double BPM and key ambiguity disclosed, never a genre/mood/instrument or
lyrics/vocal-performance verdict, and works standalone on any song the person
supplies for arrangement or harmony-style analysis, not only this pipeline's own
deliveries.

## Round-trip and approvals

- `create-music` and `generate-music` are TWO rounds, always, in the same run.
  Round A freezes only a `proposal-v<N>/proposal.md` and its SHA-256, with zero
  spend and no render or `music_generate` call; record its path and hash in
  `job.md` and give the person a short summary of it in the delivery. Round B
  then renders or calls `music_generate` with that exact `approved_plan` and
  `approval_sha256` (`intent: revise <previous delivery>`), your own frozen
  proposal and its hash: no person's approval is needed for free work.
- A changed creative field (theme/style/direction/tempo/duration/ending/key/meter/
  melody/harmony/must_keep, or a materially different engine/duration/seed/budget)
  needs a new frozen proposal, never a generation against stale proposal text. The
  person asks for such a change after delivery, and it is a new run.
- `generate-music` with no engine named uses the local Medium default (no paid
  approval to ask for). An explicit `fal:stable-audio-3-medium` request needs the
  person's spend approval of the attempt cap and USD estimate, asked once before
  you freeze the proposal, and the proposal carries exactly that cap; your own
  `music_engines` availability finding never stands in for it.
- `edit-music` and `analyze-music` are free, bounded leaves like
  `edit-sfx`/`analyze-sfx` (see the [sfx brief](../../sfx/references/brief.md)); the
  job folder may be omitted for `analyze-music`.
- A teammate's request for music runs both rounds at once into the folder the
  request names. The free local engine and `create-music` need nothing more; a
  fal request runs only within the cap the request states as the person's
  approval, and otherwise spends nothing and says in the reply what the asker must
  get approved.
