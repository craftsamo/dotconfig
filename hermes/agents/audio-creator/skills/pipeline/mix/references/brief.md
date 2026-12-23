# Mix brief

Read it in the intake step of every mix leaf (`create-mix`, `edit-mix`,
`analyze-mix`): it turns the person's brief into the leaf's filled form and says
what only the person decides. Never show the form to the person. The kernel's
`<Intake>` and `<Approvals>` apply; this holds what a mix adds.

## What to settle

Identify the supplied sources, the intended final use, what should lead and which
relationships matter: speech over a background, a cue at a particular event, or a
transition the listener should perceive. Preserve exact timing when the person or a
consumer (a video job) already specified it; otherwise propose an arrangement
yourself rather than asking the person for a technical cue sheet. For a revision,
name the changed relationship and the protected material, not a new blanket
mastering recipe, and keep the previous accepted bundle identifiable. Missing
narration, music or effects are separate dependencies, to be made by their own
subject first: never sounds that a mixing request silently lets you generate.

## References

Prefer the actual source set and the intended context (the picture or the event it
accompanies) to unrelated style searching. Reference examples describe
relationships, not a compulsory gain chain. Existing audio and sidecars remain
inputs with their provenance; never invent a replacement source to complete the
proposal.

## Acceptance

Are the agreed sources and relationships represented, with no unwanted replacement
or omission? Use the leaf's arrangement and measurement evidence and any listening
feedback the person gives; numerical conformance alone is not proof of balance by
ear. Retained source defects stay disclosed and do not become PASS by being mixed.

## Choosing and filling

`create-mix` places 1-16 already-finished, standalone local speech/sfx/music files
(WAV/FLAC/Ogg/MP3/AIFF, each ≤128 MiB, ≤512 MiB combined, ≤600 s decoded) onto one
shared timeline (≤32 cues, ≤600 s total) with gain/fade/piecewise-dB-envelope
automation and renders one 48 kHz PCM master. It never synthesizes or generates a
component sound (that stays with generate-speech/create-sfx/generate-sfx/
create-music/generate-music first), never loops a source to length, and never
applies EQ, reverb, source separation, or assembles video: a request needing any of
those is `no skill fits` for this leaf, routed to the fitting leaf first, never
approximated here.

Fill `what_for`/`sources`/`direction`/`duration` from the brief. `arrangement`
(exact per-cue start/gain/fades/envelope) is optional and, when supplied, preserved
verbatim, never reinterpreted; an out-of-range or nonexistent-source control is a
question to the person, not a silent clamp. You author relative cue placement from
`direction`/`must_keep` when no `arrangement` is given; no user-written spec is
required. An optional `timing` file constrains named cues' exact
`start`/`source_start`/`duration` and is never adjusted.
`target_lufs` has no hidden default: state it as an explicit authored choice (`null`
is valid) rather than leaving it implicit. The leaf assembles already-finished
sources; it spends no provider fee and takes no attempt grant (`cost: free`
throughout).

`edit-mix` revises one existing mix bundle (added/removed/moved cues, re-gained or
re-faded automation, a changed duration or loudness target) from a plain-language
`changes` request against the previous bundle's frozen sources and spec. It never
re-uploads or re-synthesizes a source and never separates stems out of the previous
master; it has the same two-round shape as `create-mix`. `analyze-mix` returns
format/loudness/clipping/true-peak findings on any finished mix file, and, when a
previous bundle directory is supplied, the actual recorded cue/source placement
from its `mix.json`: findings only, no delivery file. A finished sfx/speech/music
WAV may feed `create-mix` as one of its `sources`, the same way it may feed a video
job as a distinct placed cue; the two are separate forms, never folded into one.

## Round-trip and approvals

- `create-mix` and `edit-mix` are TWO rounds, always, like music (see the
  [music brief](../../music/references/brief.md)), in the same run. Round A freezes
  only a `proposal-v<N>/proposal.md` and its SHA-256, with zero renders; record its
  path and hash in `job.md` and give the person a short summary of it in the
  delivery. Round B then renders with that exact `approved_plan` and
  `approval_sha256` (`intent: revise <previous delivery>`), your own frozen
  proposal and its hash: a mix is free, so no person's approval is needed. A
  changed source, cue placement, gain/fade/envelope, duration or loudness target
  needs a new frozen proposal, never a render against stale proposal text; the
  person asks for such a change after delivery, and it is a new run.
- A mix for an ad or a tour: the timing file comes from Video Creator, whose
  request arrives as a teammate's message. Take its path and hash as the `timing`
  field, author gains and ducking (never the video's required cue times), freeze
  the zero-spend proposal into the folder the request names and render with it in
  the same run. Reply with the paths, the proposal's SHA-256 and the checks. The
  delivery names the `mix_bundle` folder, so that Video Creator's own plan binds
  the real audio bytes: no placeholders or pending assets in a video plan, and no
  source-stem double playback.
- `analyze-mix` is a free, bounded leaf like `analyze-sfx`/`analyze-music`; a job
  folder may be omitted, and it works on any finished mix file, not only this
  pipeline's own deliveries.
