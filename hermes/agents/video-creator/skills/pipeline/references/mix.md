# Mix Timing And Receiving

Read for create-ad/create-tour with `audio_workflow: mix`, or
create-explainer-video receiving a finished Mix. Simple supplied audio needs
no Mix. You do not mix: Audio Creator owns Mix design, approval and rendering,
and you reach it only as the kernel's `<AskingAnother>` says, in a turn the
person started in your Bot Chat. Narration the person approved as words is
Audio Creator's `generate-speech`, asked for the same way.

## Preliminary timing

With no `mix_bundle`, use your own source inventory (stable source IDs, actual
lengths and intent, from what the person supplied or approved in this chat).
Author `timing-spec.json` and freeze it:

```json
{
  "version": 1,
  "duration_seconds": 15,
  "cues": [
    {
      "id": "voice-1",
      "source": "voice",
      "start": 1,
      "source_start": 0,
      "duration": 4
    }
  ]
}
```

From either create leaf:

```sh
hermes-python "${HERMES_SKILL_DIR}/../../scripts/mix_audio.py" timing --spec-file <absolute-timing-spec.json> --out <new-timing-directory>
```

At most 32 unique cue IDs; sources may repeat. Times are finite seconds; each
complete cue fits the output and source. Only timing is authored here, never
gains/ducking or new sound. Then STOP: no HTML, capture, pending/fake audio
assets or formal video approval. The person never needs to write the JSON.

- In a turn the person started in your Bot Chat, ask Audio Creator for
  `create-mix` with the frozen `timing.json`'s absolute path and its SHA-256, the
  source files with their paths and intent, and the subfolder to save in
  (`<AskingAnother>`). Tell the person that the mix proposal is approved in
  Audio Creator's chat, and continue when they say so, reading that subfolder.
- In a teammate's turn, freeze the timing into the folder the request names and
  reply with `timing.json`'s path and hash, and say that the mix is asked for in
  your chat. You never ask another agent there.

## Finished Mix

With `mix_bundle` (the bundle in the subfolder you named, when the person tells
you to continue), use `hermes-python` and the literal absolute path to
Audio Creator's `scripts/mix-media.py` (in `audio-creator-pipeline`) to run
`verify --bundle <bundle>` before staging. This is read-only validation, not
permission to execute any Audio Creator creation leaf, and a bundle another agent
made is an input checked for fit, not a second acceptance of its craft. The Mix's
frozen `timing.json` must match the preliminary timing hash recorded in this
job; a change requires a new timing/Mix proposal (a new request to Audio
Creator, approved by the person in its chat), never silent substitution.

Copy the master under its ORIGINAL filename, `mix.take.json`, and any
`captions.json`/`timing.json` into fresh `assets/`. Exclude original stems.
Begin the normal video approval, the person's in this chat, using those actual
file hashes. Intake fields
`mix_bundle` and `audio_workflow` are not a substitute for frozen source data.
Record this object in ad's plan.json or tour's form.json:

```json
{
  "mix": {
    "master": "assets/mix_intro.wav",
    "receipt": "assets/mix.take.json",
    "captions": "assets/captions.json",
    "timing": "assets/timing.json"
  }
}
```

Omit captions/timing only when absent from the receipt. Ad also includes all
paths in its normal hashed asset map; `audio_workflow` is NOT an ad plan key.
Tour keeps `audio_workflow: mix` in its normalized form, but removes the intake
`mix_bundle` path. For explicit screen modes, stage before the ordinary tour
proposal so the full normalized form (including `mix`) gets approved; kept
footage audio conflicts with Mix, so ask the person for an explicit mute decision
before the proposal.

The master must exactly match the video's full duration. Place it once at
time 0 with a positive track index, unity volume, no media offset, no loop.
No other audio, including embedded video sound, may play alongside it.

Explainer stores these paths in its internal `audio` object (`mode: mix`),
alongside a separately supplied approved `script`; do not inject an ad/tour
`mix` or `audio_workflow` key. Its leaf's authoring reference owns that schema.
Dry speech used to validate mouth cues may remain a hashed, unplayed asset;
it never plays alongside the master. Cue offsets and source hashes must match
the approved arrangement, not a fresh ASR or volume analysis of mixed audio.

## Captions And QA

Mix captions carry clean-speech provenance with transformed times; they are
not a speech words.json and never evidence that ASR ran on the mix. Keep their
estimated label. In Tour, author one timed caption element per captions entry
with `id="mix-caption-<1-based index>"`, literal text, `data-start` and
`data-duration` matching the entry, and a `clip` class. Place on a readable
caption track and inspect its actual visibility at the entry's midpoint.
No caption entries means no invented caption text. In Ad, captions are
provenance only unless explicitly approved as normal copy rows; never inject
unapproved extra ad copy.
Explainer's supplied Mix captions use the same timed `mix-caption-N` contract
as Tour and also belong in its approved copy ledger. Omit a captions asset only
when the Mix receipt permits it; do not silently discard approved subtitles.

Final render must contain the sole Mix track at the expected duration and
within the approved peak ceiling (0.2 dB encoding tolerance, never >=0 dBTP).
Measure the decoded final file, not just the input WAV. Check visible action
times against the timing proposal and inspect captions where present. Hashes,
stream presence and loudness are NOT whole-video synchronization or listening
proof. Changed timing/master requires new Mix and video approvals; never swap
bytes in a frozen project. Persisted v1/v2/v3 and ordinary WAV routes stay as-is.
