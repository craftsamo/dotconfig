---
name: generate-music
description: >-
  Generate instrumental BGM or a short melodic cue with local Stable
  Audio 3 Medium, or paid fal after the person's spend approval. Freeze a
  proposal first and generate with it in the same run. Both engines take
  a seed; no fallback. Not songs, SFX, mixing, edit-music or create-music.
version: 1.0.0
metadata:
  hermes:
    category: hands
    hands: audio-creator
    cost: metered
    output: "proposal-v<N>/proposal.md + SHA-256; after approval, music_<slug>.wav + take evidence; raw/job ledger retained"
    form:
      what_for:
        required: true
        label: "what the music is for, in one sentence"
        example: "A 20-second uplifting montage closer"
      theme:
        required: true
        options: [warm, playful, dreamy, tense, uplifting]
        other: true
        references: references/themes/*.md
        label: "mood vocabulary; listed defaults are starting points, never fixed presets"
      theme_detail:
        required: false
        label: "the person's details override conflicting theme defaults"
      style:
        required: true
        options: [ambient, electronic, lofi, acoustic, jazz, orchestral]
        other: true
        references: references/styles/*.md
        label: "real-world sound direction sent to the model; not a guaranteed model output"
      instrumentation:
        required: false
        label: "instruments to feature or avoid, in words"
      direction:
        required: false
        options: [steady, gradual-build, contrast, motif-return]
        other: true
        references: references/direction/*.md
        label: "musical development; omit to have AudioCreator propose it"
      tempo:
        required: false
        label: "free text, may include a BPM figure the prompt names; approximate only, never frame-accurate"
      duration:
        required: true
        type: text
        label: "1-60 seconds, including release/tail"
        example: "20"
      ending:
        required: false
        options: [resolve, fade, loop]
        references: references/ending/*.md
        label: "closing behavior; omit to have AudioCreator propose it"
      must_keep:
        required: false
        label: "requirements that must never be silently dropped"
      reference_audio:
        required: false
        type: file
        label: "local reference only; never uploaded or automatically analyzed"
      reference_focus:
        required: false
        label: "required with reference_audio: what to borrow; analyze-music handles measurements"
      engine:
        required: false
        type: text
        label: "music_engines ID; default local:stable-audio-3-medium; fal needs paid approval"
        example: "local:stable-audio-3-medium"
      seed:
        required: false
        type: int
        label: "uint32 base seed, default 0; attempt N uses (base+N-1) mod 2^32, both engines"
        example: "0"
      approved_plan:
        required: false
        type: file
        label: "the frozen proposal-v<N>/proposal.md to generate from; absent means proposal only"
      approval_sha256:
        required: false
        label: "SHA-256 of that exact frozen proposal; required with approved_plan"
      slug:
        required: false
        label: "lowercase ASCII filename slug; default music"
      note:
        required: false
        type: text
---

<Procedure>

1. Read [the music brief](../references/brief.md) and fill the form from the
   brief; ask the person one batched `Q<n>` only for what changes the result a
   lot and cannot be assumed, or for a fal spend, and state every other
   assumption in the delivery. Confirm scope before anything else: this leaf
   generates **instrumental**
   BGM or a melodic opener/closer only. A request for a full song with
   lyrics/singing, standalone sound design/SFX, or audio mixing is `no
   skill fits` - a finding told to the person, never an approximated substitute.
   An "instrumental" direction in the prompt is a requirement to ask for,
   not a guarantee the returned take actually omits vocals - QA the
   actual content, never assume it from the prompt alone.
2. Read `references/engine.md` before proposing anything - it names both
   engines, confirms both take a `seed` (unlike SFX's fal endpoint, which
   has none), and the published fal per-audio estimate. Call
   `music_engines` (free) for the live list and its `available` fields;
   report an unavailable local engine as a setup finding, never a silent
   substitution to fal.
3. Load only the selected local references before drafting: theme from
   [warm](references/themes/warm.md), [playful](references/themes/playful.md),
   [dreamy](references/themes/dreamy.md), [tense](references/themes/tense.md),
   [uplifting](references/themes/uplifting.md); style from
   [ambient](references/styles/ambient.md), [electronic](references/styles/electronic.md),
   [lofi](references/styles/lofi.md), [acoustic](references/styles/acoustic.md),
   [jazz](references/styles/jazz.md), [orchestral](references/styles/orchestral.md);
   direction from [steady](references/direction/steady.md),
   [gradual-build](references/direction/gradual-build.md),
   [contrast](references/direction/contrast.md),
   [motif-return](references/direction/motif-return.md); ending from
   [resolve](references/ending/resolve.md), [fade](references/ending/fade.md),
   [loop](references/ending/loop.md). These are authored prompt recipes,
   not claims of proven model output; an `other` value gets an equally
   concrete written treatment, never coerced onto a listed one. Themes
   never imply a forced tempo or key; `gradual-build` is arrangement/
   energy language, never an automatic BPM-increase instruction.
   `theme_detail`/`must_keep` override conflicting defaults; resolve
   contradictions before freezing the proposal.
4. `reference_audio` is never uploaded to the generation provider and
   this leaf never auto-analyzes it. A description of mood/instrumentation
   from a human listen is enough for `reference_focus`; if the person
   instead needs an objective measurement (tempo/key/structure) from the
   file, that is a separate `analyze-music` run in its own turn, with
   its findings supplied back into this form - never a silent
   remote/local inference folded into this leaf's own round. No audio-
   conditioned generation (humming/reference-guided render) is supported.
5. Round A (no `approved_plan`): no `music_generate` call, no network, no
   uploads. For fal, the person's spend approval (the attempt cap and the USD
   estimate, asked once in the chat where the instruction was given, or the cap
   a teammate's request states as the person's approval) must exist before you
   freeze anything: without it, ask the person (in a teammate's turn, spend
   nothing and reply with what the asker must get approved). Resolve the complete effective form, proposing concrete
   defaults for any omitted `direction`/`tempo`/`ending` (never leaving
   them implicit). Write it to a fresh `<deliver>/form.json` and a short
   `<deliver>/arrangement.md` narrating the piece section by section.
    Distill a compact `<deliver>/prompt-v<N>.txt` (1-450 characters, the exact
   text that will be sent) separately from the fuller `arrangement.md` -
   do not concatenate the whole narrative into the model prompt. Then run:

   ```sh
    hermes-python "${HERMES_SKILL_DIR}/../../scripts/music_plan.py" propose --kind generate --form-file <deliver>/form.json --arrangement-file <deliver>/arrangement.md --prompt-file <deliver>/prompt-v<N>.txt --out <deliver>/proposal-v<N>
   ```

   Choose the next unused `N` even after a rejected proposal; never overwrite a
   previous proposal directory. Include the resolved `engine` (default
   local) and `seed` (default 0) in `form.json`. That `form.json` is
   AudioCreator's **internal** control file for `music_plan.py`, distinct
   from the public leaf form above. The person's grant stays outside the
   public form; never add `variants`/`budget` fields to either form.
   AudioCreator serializes the grant the person gave (or the leaf's local
   default) into this
   internal `form.json` as `max_calls` (and, for fal, `max_usd`)
   alongside the resolved creative fields. A smaller explicit cap,
   including `max_calls: 1`, overrides the local default of 3 and is
   never enlarged. A local $0
   grant means no media fee: omit `max_usd` from `form.json` entirely -
   not even `null` or `0` - since local rejects the key outright and the
   resulting `settings.max_usd` is `null`. An explicit fal grant is
   copied into `form.json` exactly as approved, both `max_calls` and
   `max_usd`, and needs the person's spend approval before any call. Local
   default allowance when the grant is unstated is **2 variants + 1
   corrective, max 3, hard cap 8**, every attempt including failures
   counted - disclose that default in the delivery; a genuinely ambiguous
   grant is a question to the person, never a guess. Fal never gets an implicit
   default budget. **Internal local one-attempt controls** (not a complete form):

   ```json
   {"engine":"local:stable-audio-3-medium","seed":0,"max_calls":1}
   ```

   Merge these controls with the resolved creative fields in `form.json`.
   Record the returned proposal's path and SHA-256 in the job's record and keep
   a short summary and the planned allowance for the delivery. Round A means
   zero generation and zero spend; do not stop: continue to round B in the same
   run.
6. Round B uses your own frozen proposal (path and SHA-256 from step 5):
   `approved_plan` and `approval_sha256` are that proposal and its hash, with
   `intent: revise <previous delivery>`. A changed creative field or a
   materially different engine/duration/seed/budget needs a new frozen proposal,
   never a generation against stale proposal text. Inventory any existing
   job state first; never start a new `job_dir` to reset an attempt count.
   Start a new job:

   ```
   music_generate({action: "start", job_dir: <new absolute dir>, approved_plan: <path>, approval_sha256: <hash>})
   ```

   Add `paid_approved: true` only for a fal engine the person's spend approval covers;
   local rejects that key outright, including `false`. `job_dir`'s parent
   must exist and `job_dir` itself must not.
7. Poll a `pending` fal job with `music_generate({action: "resume",
   job_dir: ...})` a few times with a short pause; stop polling in the
   foreground past that, tell the person it is pending and resume when the
   person says to continue rather than looping. `resume` never submits a new request and, on local,
   never regenerates - it only re-validates the existing take against the
   job's frozen receipt. An interrupted local attempt with no result and
   no running process is marked `failed` automatically and stays counted.
8. For each additional approved variant within the grant, call
   `music_generate({action: "next", job_dir: ...})` with no approval
   fields to reuse the last frozen prompt, or with both `approved_plan`
   and `approval_sha256` together for a corrected proposal you froze - engine,
   duration, base seed and the call/dollar cap stay frozen from `start`;
   only the creative/prompt fields may change on a corrective proposal,
   and attempts never reset on resume or correction.
9. A `success: false` "submission outcome unknown" result (fal only) is a
   manual finding - stop and report it; never start a new `job_dir` to
   reset the attempt count around a stuck submission.
10. Once a result reports `status: raw-needs-qa`, package that attempt's
    raw take (never re-generate to fix a packaging problem - reuse the
     existing raw file). Use the frozen `artifact` path returned by that
     attempt's proposal (`proposal-v<N>/generation-prompt.txt`), not a newer
     correction's scratch prompt. Match its approval hash to the attempt:

    ```sh
    hermes-python "${HERMES_SKILL_DIR}/../../scripts/music-media.py" track <raw> --take-file <take_json> --prompt-file <deliver>/proposal-v<N>/generation-prompt.txt --out <deliver>/take-NN --slug <slug>
    ```

    Pass the receipt exactly as returned - never fabricate or edit `take.json`.
    Keep the job's `state.json` and every raw take file as the audit
    trail; a QA failure on a packaged bundle is never grounds to
    regenerate rather than report the finding.

</Procedure>

<QA>

- Proposal: theme/style/direction/ending expanded into concrete prompt
  language, not just the label; the compact prompt is 1-450 characters
  and matches its frozen hash exactly. The hash matches the exact
  proposal text/settings before any spend.
- Grant: the proposal's execution settings match the cap the person granted,
  including a one-attempt limit; local has no dollar-cap input. A
  mismatch is corrected in a new proposal before any call,
  never accepted as an automatic increase to the default allowance.
- Structural intent: consult the selected theme/style/direction/ending
  reference's own QA cue and report the requested character explicitly,
  separate from whether the returned take actually delivers it
  perceptually (unverified without a listen).
- Per packaged attempt: full decode, positive non-silent duration close
  to the requested `duration_seconds` (report the actual measured value),
  no clipping; quote peak/true-peak/LUFS from the packaging result.
- Provenance: engine/model/attempt count/seed (and, for fal, `request_id`)
  are the tool's own returned values, never invented.
- No auditory/listening verdict is ever claimed; vocals-absence,
  instrument identity and perceived mood stay unverified even on a PASS
  bundle - state that explicitly.

</QA>

<Report>

Round A is not reported on its own: tell the person, in the delivery, the frozen
proposal's path and SHA-256, the resolved theme/style/direction/ending with any
AudioCreator-proposed defaults called out explicitly as assumptions; engine and
seed; planned allowance; `spend: local $0` or `spend: fal 0/<approved cap>;
~$0` for that round. If the run stops before generation (blocked), say so with
the proposal's path: it is a proposal, not a delivered cue.

Round B: proposal/digest, prompt/job/packaged-bundle paths (each WAV as a
`MEDIA:/absolute/path` line), each
attempt's outcome (including failed/pending/unknown-submission ones)
with the QA measurements above, `spend: local $0` or `spend: fal
<calls>/<approved cap>; ~$<estimate>` and remaining budget. State any
`must_keep` or reference-audio-derived requirement that remains unmet,
offer `analyze-music` or `edit-music` as separate next steps, and
never claim you listened or make a further attempt past the granted
cap without the person's answer, asked in the chat where the instruction
was given.

</Report>
