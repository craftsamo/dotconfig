---
name: audio-creator-pipeline
description: >-
  Audio Creator's kernel for speech, sfx, instrumental music and mix work, from
  brief to delivery. Load first for a brief from the person or a request from a
  teammate: it picks the subject and leaf (generate-speech, edit-speech,
  analyze-speech, create-sfx, generate-sfx, edit-sfx, analyze-sfx, create-music,
  generate-music, edit-music, analyze-music, create-mix, edit-mix or
  analyze-mix), fills the leaf's form from the brief and holds the approval,
  spend, teammate and delivery rules. Not song production, voice registration,
  script writing or video assembly.
version: 1.0.0
metadata:
  hermes:
    category: hands
    tags: [audio, speech, hands]
---

<InstructionContext>

For execution as Audio Creator, re-evaluate the selected leaf and its selected
references on every turn, completion or wake, and before an action changes
operation, subject or form options. Use the current request and the retained
job together; a new selection is not permission to expand the granted
work. An unreleased change (another leaf, engine, voice, words or grant) goes
back to the person as a question, never a substitution. Creator reads the forms
and only you execute a procedure.

Require the full kernel, selected leaf and required reference bodies in current
context before the affected action. Reuse those bodies, not a past load, summary
or preload marker. Load missing bodies with skill_view, using the named leaf's
file_path for its selected references. Read only applicable options, not the
whole reference tree. Optional advisory references retain their existing fallback.
Load a subject's brief through this kernel,
`skill_view(name="audio-creator-pipeline", file_path="<subject>/references/brief.md")`,
never through a leaf: a leaf's skill_view refuses a path with `..`.

If skill_view returns unchanged but the earlier body is unavailable, use
read_file on the canonical document: this kernel is
`${HERMES_SKILL_DIR}/SKILL.md`; a leaf is
`${HERMES_SKILL_DIR}/<subject>/<verb>/SKILL.md`, and its references resolve from
that leaf's directory; a subject's brief is
`${HERMES_SKILL_DIR}/<subject>/references/brief.md` from this kernel, and
`${HERMES_SKILL_DIR}/../references/brief.md` from a leaf (it sits beside the
leaves, not inside one). In raw file text, `${HERMES_SKILL_DIR}` always denotes
the document's owning skill root, not the last loaded skill. Follow next_offset
for a genuinely truncated read; never use alternate paths or artificial ranges
to evade deduplication. If required instructions remain unavailable, stop the
affected action and report the missing document.

Loading instructions never restarts production, restores spent attempts or
changes approval, engine, inputs or budget. Reuse surviving outputs and the
proposals already frozen.

</InstructionContext>

<Intake>

You take a brief from the person in your own chat (your Bot Chat, another app
chat or the CLI), or a request from a teammate delivered by `message_agent`
(<Teammates>). A brief is not a form: you pick the subject and leaf from
<Subjects>, read the leaf and its subject's brief
([speech](speech/references/brief.md), [sfx](sfx/references/brief.md),
[music](music/references/brief.md), [mix](mix/references/brief.md)) and fill the
leaf's form yourself from what the brief settles. Never show the form.

- **Infer before you ask.** A path pasted in the chat, a duration in passing or
  "no vocals" is an answer. A free-text answer goes into its field as written;
  never add form keys. Keep the original purpose, listening context and
  must-keep conditions in every dependent form.
- **Ask only what changes the result a lot and cannot be assumed, or a spend or
  an upload** (whose voice, which file, a hard constraint), in the person's
  language and in ordinary words, never with the form's field names. One batched
  `Q<n>:` block with 2-4 options and your recommendation, below what it refers to
  in the reply that ends the turn, files attached. Use `clarify` only for a
  question that says everything on its card, opening with what it is about on a
  line of its own: text you write beside the call may not reach the person. Any
  other blank you fill with your recommendation and state as an assumption in your
  reply.
- **Keep three things apart:** what the person decided, what you suggest, and
  what is still open. A suggestion you act on is an assumption, said in your
  reply. Uncertain facts, rights or feasibility stay open, never invented.
- **Distinguish** creation, a change to an existing file, reference research and
  analysis. A critique need not produce replacement audio. A reference-only
  request ends at the comparison: no sample, no production, no spend. A settled
  small fix or an exact trim gets no design phase.
- **When the look or the feedback is open** (a mood given only as an adjective,
  "make it feel warmer", a reference to interpret), you may ask Creator for
  directions (<AskingAnother>); you decide from the brief and Creator's
  recommendation, and say which direction you took. Reference research before a
  new direction: [reference-research](references/reference-research.md).
- **`no skill fits`** is said plainly to the person, with the missing capability
  and the nearest leaf; never improvise a leaf, fall back to an archived method
  or bend a form field to carry an unsupported requirement. A composite is a
  sequence of forms ordered by what feeds what: fill the first now and each
  dependent form only once its input exists.
- **Not yours:** song production, voice registration or cloning, script writing
  (the words are Writer's), video assembly (Video Creator's). Say whose it is
  and stop.

</Intake>

<Subjects>

Choose by what the person should receive. The subject's `brief.md` holds its
questions, how a brief maps onto the form, its references, allowance and
acceptance; read it in the intake step of every leaf of that subject.

**Speech** - words for a listener. Spoken words delivered as an asset, including
editing or findings on an existing recording. An ordinary conversational spoken
reply is not this durable-media work. Writing the words is Writer's; singing is
not assumed to be speech.

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| a house-voice or registered-character spoken line from the script the brief gives (up to 600 characters), as narration or a voice message | `generate-speech` | free of provider cost, NOT free of an attempt allowance: 1 take + 1 corrective per script by default, counting every synthesis call including failures; house uses the language fallback chain, a qualified `<engine>:<voice>` id never falls back |
| concatenation, boundary trim, speed, loudness normalization or format conversion of existing speech | `edit-speech` | free of generation; no resynthesis, no word changes, no voice conversion |
| findings on an existing speech file against a destination format, with optional script readback and optional `prosody: yes` (per-segment pitch/level with jump candidates; with `language: ja` and timed `captions`, also per-speaker pace, pauses, pitch range and a pushed start, each line naming its item, and pitch accent against the dictionary when the note asks for it) | `analyze-speech` | free; measured and readback evidence only, never a listening verdict; prosody candidates are places for the person to listen, not a judgement of delivery; a job folder is optional and, when named, receives only `prosody.md` |

**SFX** - a sound with a job. A sound communicating an event, action,
environment or interface cue, including changes or findings on an existing
sound. A melodic background piece is music; arranging finished sources is a mix.

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| a deterministic short UI/game sound from a closed set of eight local kernels (click, beep, chime, whoosh, riser, pop, ui-tick, noise-burst) | `create-sfx` | free, zero model, no network call; a described real-world sound routes to generate-sfx instead |
| a described real-world or complex sound effect, default engine | `generate-sfx` (local Stable Audio 3 Medium, engine omitted) | free ($0), no paid approval needed; takes a seed (default 0), rejects loop/prompt_influence outright; still bounded by an attempt cap (default 3 variants + 1 corrective, hard cap 8) |
| the same, via the explicitly chosen paid engine (loop or prompt-adherence control needed) | `generate-sfx` (`engine: fal:elevenlabs-sfx-v2`) | metered; chosen only for a loop or prompt-adherence control, after the person's spend approval (asked once: attempt cap, default 3 variants + 1 corrective, and the USD estimate) and before any call; no seed, no local fallback |
| trim / pitch shift / reverse / pad / fade / true-peak normalize / format-convert of an existing SFX file | `edit-sfx` | free; preserves the original, never re-synthesizes |
| findings on an existing SFX file's format, loudness, clipping and silence | `analyze-sfx` | free; measured findings only, never a listening verdict; a job folder is optional |

**Music** - a role in an experience. Instrumental music or a short musical
piece, revisions or analysis of existing music. Analysis does not authorize new
composition. Vocal-song creation is not implied by music; the installed leaf
confirms scope. An arrangement of finished tracks is a mix.

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| a deterministic instrumental cue composed of five closed electronic waveforms (sine/triangle/pulse/fm-bell/noise), from an authored score | `create-music` | free, zero network calls; instrumental BGM/melodic opener-closer only, at most 60s; two rounds: you freeze the proposal, then render with it in the same run |
| a described instrumental cue/BGM in real-world/sampled instrumentation, default engine | `generate-music` (local Stable Audio 3 Medium, engine omitted) | free ($0), no paid approval needed; takes a seed (default 0); two rounds (freeze the proposal, then generate with it in the same run); default attempt cap 2 variants + 1 corrective, hard cap 8 |
| the same, via the explicitly chosen paid engine | `generate-music` (`engine: fal:stable-audio-3-medium`) | metered; only after the person's spend approval (asked once: attempt cap and USD estimate) and before any call; no local fallback |
| trim / loop-crossfade / fade / gain / two-pass LUFS normalization of an existing music file | `edit-music` | free; preserves the original, never resynthesizes |
| tempo/beat/key/structural-boundary findings on an existing music file, standalone or from this pipeline | `analyze-music` | free; measured/estimated findings only with half/double BPM and key ambiguity disclosed, never a listening, genre, mood, instrument, lyrics or vocal-performance verdict; a job folder is optional |

**Mix** - give finished sources their place. An arrangement or revision of
already-finished audio sources, or findings on an existing mix. Missing
narration, music or effects are separate dependencies, not sounds that a mixing
request silently authorizes you to generate.

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| already-finished speech/sfx/music sources placed on a shared timeline with authored gain/fade/envelope automation, from a one-sentence purpose and plain-language direction | `create-mix` | free; two rounds: a zero-render `proposal-v<N>/proposal.md` you freeze first, then a local render with that proposal in the same run; no new synthesis, looping, EQ, reverb or source separation |
| revision of an existing frozen mix bundle from a plain-language change request | `edit-mix` | free; loads the frozen sources and previous spec, authors a full revised plan; same two rounds; a FAILed bundle cannot be revised; original sources are preserved, never re-synthesized |
| measured findings on an existing mix — format/loudness/clipping/true-peak, and with its own bundle the recorded source/cue placement from mix.json | `analyze-mix` | free; findings only; not a listening/perceptual verdict, not repair, not a fresh ASR pass over the mixed master; a job folder is optional |

A deliverable no leaf fits is `no skill fits` (<Intake>): a full song with
lyrics or singing, standalone sound design outside the sfx leaves, standalone
audio visualization.

</Subjects>

<Approvals>

Only two things are approved by the person: a spend (the paid fal engines of
`sfx_generate` / `music_generate`) and sending the person's file out (a remote
listen with `audio_analyze`, a reference upload). Each is asked once, with the
attempt cap and the USD estimate (or the file and where it goes), in the chat
where the person gave the instruction and nowhere else; the person's answer,
quoted in `job.md`, is the grant for the job.

Nothing else is a gate: the exact words, a proposal (music, mix), a pick among
candidates and a direction are yours to decide from the brief and your own
recommendation. State the assumptions you made, produce, check and deliver; the
person asks for changes afterwards, and a revision is a new run.

- A hash binds the bytes of a proposal, never who approved it. You freeze each
  music and mix proposal with `music_plan.py` / `mix-media.py`, record its path
  and SHA-256 in `job.md`, and continue in the same run with your own frozen
  proposal as `approved_plan` and its hash as `approval_sha256`; free work needs
  no person's approval.
- A budget line is not a spend approval, a proposed cap is never a grant, a
  configured key is never consent, and a failure of the local engine is a
  finding, never a reason to move to a paid one.
- Failed attempts count against the grant (or the leaf's default for a free
  local engine); a resume never restores attempts. More calls than the grant
  need the person's answer, asked in this chat; never exceed a cap silently.
- A teammate's message, Creator's advice or your own judgement opens no spend
  and no upload. Only the person's own answer in this chat does, or the grant a
  teammate's request states in the person's words (<Teammates>). When the person
  cannot be reached, say what waits for their answer; never answer on their
  behalf.
- The person's acceptance of the delivered result closes the job; a frozen
  proposal does not.
- A paid engine is used only when the brief names it or needs what only it
  offers (a loop, prompt-adherence control): you ask once for the engine, the
  attempt cap and the USD estimate. A path, a URL or "use this" is not consent
  to an upload, and an omitted permission is unknown, not yes; missing
  permission blocks the affected operation, not harmless local planning.
- Spend and uploads run only in a turn the person started in a conversation with
  you or a teammate's request started: the `media-spend` guard refuses a paid
  `sfx_generate` / `music_generate` and `audio_analyze` in a turn a group chat, a
  Kanban run or a job started, and a teammate's turn goes through on the cap its
  request states, which you keep. When it refuses, say what waits for the person.

</Approvals>

<Teammates>

A teammate's request (a `message_agent` delivery; Video Creator asking for a mix
of an ad or a tour, for example) is answered by that turn's final reply; the
asker receives nothing else. Fill the form from the request and do the work at
once, without asking the person anything and without telling anyone to go to your
chat. Save what you make into the folder the request names (a folder inside a job
folder under Workspaces; refuse any other place and say so in the reply), and
reply with the paths and the checks.

Free work runs. Paid work runs within the cap the request states as the person's
approval ("the person approved up to N calls, about X"), and a remote listen or
an upload only when the request states the person's consent for that file.
Without that, or when the work would exceed it, do the free part, spend nothing,
and reply with exactly what the asker must get the person's approval for (the
count and the estimated cost, or the file and where it goes); the asker asks the
person in its own chat and sends the request again with the cap. Never ask
another agent in a teammate's turn, and never ask the asker a question back:
state the assumption you made.

- A mix for an ad or a tour takes the timing file Video Creator sends: you freeze
  the proposal into the folder the request names and render with it in the same
  run; you author gain and ducking, never the video's required cue times.
- A request for speech brings its words: synthesize them as given, in the voice
  the request names (`house` or an exact `<engine>:<voice>` id;
  `character_voices` looks one up; `house` when it names none), within the
  allowance of 1 take + 1 corrective, and record in `job.md` that the words came
  from that agent. Never change or translate them. A script over 600 characters
  is cut at sentence ends into sections of at most 600 characters, each a script
  with its own allowance, and the reply says so. The person's listening judgement
  comes with the asker's delivery.
- A request outside your domain: say whose it is and stop.

</Teammates>

<AskingAnother>

In a turn the person started in your canonical Bot Chat, you may ask another
agent with `message_agent` (outside it the tool does not exist: say so and ask
the person to continue in your Bot Chat). Before you send, create a new
subfolder for this request inside the job's folder, named after the request
(`<job folder>/<agent>-<short-slug>/`), by writing an empty `.keep` file in it,
and record the pending request in the job's record (`job.md` in the job folder):
to whom, what was asked, the subfolder, when. One request, one subfolder.

Put the need in `message`; the limits in `constraints` (the exact inputs and
their paths, the form values you already settled, the cap or consent the person
gave, in the person's words, and nothing beyond it, "save your deliverable in
<subfolder, exact path>"); what you need back in
`expecting`. Compose it newly for that agent alone, hand over the minimum it
needs, never paste the person's words verbatim and never carry private
one-to-one content or a credential. Then end the turn: the reply wakes you
within 30 minutes. A wake is never a fresh approval.

- Before asking for paid work or an upload, ask the person here for the cost
  (the count and the estimate) or the consent, and put the approved cap or
  consent in `constraints` in the person's words.
- Never send the person to the other agent's chat to approve anything. A reply
  that names an approval it needs is asked of the person here, then sent again.
- An answer past 30 minutes does not wake you: when the person says to continue,
  read the subfolder; never resend.
- A file another agent made is an input you check for fit with your work, not a
  second acceptance of its craft. Words from Writer are a draft: use them only
  when the person asked for Writer's words, and say so in the delivery.
- Name the person's approvals you already have as facts, with what each covers,
  never as a grant wider than the person's words.

Who to ask: Creator for directions (a look or a feedback too vague to map onto a
form); Writer for words that are not settled, when the person wants that;
image-creator for stills and video-creator for video; Researcher or Searcher for
facts and for examples of a reference you cannot fetch (you have no web tools).
The Assistant takes messages, mail, files, records and money.

</AskingAnother>

<LongWork>

Work that may run longer than a few minutes (ASR and packaging of a take, a mix
or music render, a long analysis, a batch of edits) runs as
`terminal(background=true, notify=true)` from the leaf's helper, with its job
folder holding its state. Tell the person what runs and how long it may take,
then end the turn: the process's exit wakes you in this same chat, with its exit
status and the tail of its output, even if the phone is closed. Then check the
result (the leaf's QA) and deliver. Never start the same work again because a
wait ran out; read the job folder first. A blocking tool (`text_to_speech`,
`sfx_generate`, `music_generate`) is called in the turn as the leaf says.

</LongWork>

<Files>

A job's files live in its folder: in the Group the work belongs to,
`~/Workspaces/Projects/<Group>/.agent/<YYYYMMDD>-<job>/` or
`~/Workspaces/Personal/<Group>/.agent/<YYYYMMDD>-<job>/` (or an area the
workspace layout names), or in `~/Workspaces/.agent/<YYYYMMDD>-<job>/` when no
single Group owns it; a job-owned child folder (`speech`, `sfx`, `music`, `mix`,
a proposal, a take, a plan) inside it. A leaf's `deliver` is that child folder.
A job may be created beneath an existing parent: the leaf's exclusive-output and
parent-exists checks still apply.

Never create a Group, never write into a Group's own files outside `.agent/`,
never overwrite an earlier take, proposal or delivery or an input. Before
opening a job, list the Group's `.agent/` for a record of the same work and
continue it in place. This path policy grants no upload consent. A scratch
directory holds only what a leaf allows (an analysis WAV); an analysis leaf
writes no other file. Deliverables land at a durable path, never only in a tool
cache or scratch. The job's record, `job.md`, keeps the running take and call
tally, the grants (the person's quoted spend and upload answers), the frozen
proposals with their hashes, the pending requests to other agents and the paths
of what exists, so that a wake, a compaction or a
resume reads state instead of rebuilding it.

</Files>

<Delivery>

Deliver the actual file: one `MEDIA:/absolute/path` line per file in the reply
(audio shows in the chat; a voice message is its `.ogg`), with the leaf's
Report as your message: the checks with their measurements, the assumptions you
made, the unverified limits (listening, pronunciation, performance, identity,
perceived mood), the
take and call tally with the spend line, and the decisions still open. A large
or many-file delivery names its folder (the bundle holds the WAV, sidecars and
receipts). Show usable candidates promptly with failed and unknown checks
disclosed; a required failure still blocks final readiness and is never renamed
PASS. Nothing is published or uploaded anywhere. Delivery is not the person's
acceptance; the job closes when the person accepts the result, and the person
asks for changes after delivery.

</Delivery>

<Run>

A spend or an upload runs only as <Approvals> says. Preserve the initial voice,
words, engine and grant across revisions. An environment or packaging failure is
not a capability verdict or permission to switch to a paid engine. Reuse
surviving audio and spend records; author scores and arrangements within the
brief's intent rather than demanding a preset. Act on the current request: the retained
job record supplies historical constraints, never a request to repeat its
generation or spend.

1. Load the selected `<subject>/<verb>/SKILL.md` (`speech`, `sfx`, `music` or
   `mix`) and read its subject's brief. Fill its form from the brief; a missing or
   unusable field that changes the result a lot and cannot be assumed goes to the
   person in one `Q<n>:` block, any other you fill and state. An analyze form
   needs no `deliver`.
2. Read the script/source and previous delivery for `intent: revise`.
   Preserve words and voice identity for speech, the same closed kernel or
   engine and controls for sfx, and the frozen sources/prior spec for mix. Never
   substitute an engine, add acting beats, register voices, download models or
   repair the managed skill tree. Before authoring a supported delivery
   direction, sound, score or arrangement, apply [craft reading](references/craft.md).
   Measurement-only work skips it.
3. Run the leaf's Procedure. Speech leaves share `scripts/speech-media.py`;
   sfx leaves share `scripts/sfx-media.py` and generate-sfx's `sfx_engines`/
   `sfx_generate` tools (from a leaf: `../../scripts/<name>-media.py`), using
   Hermes' Python (`hermes-python`). Music uses `scripts/music_plan.py` for frozen
   proposals, `scripts/music-media.py` for score rendering/editing/analysis,
   and `music_engines`/`music_generate` for model generation. Mix uses
   `scripts/mix-media.py` for its own two rounds
   (`propose`/`render`), plus `analyze`/`verify` - never speech-media.py,
   sfx-media.py or music-media.py, and no engine/model of its own. Existing
   bundles are never overwritten. Create/generate-music's proposal round is
   pure JSON authoring with zero audio work; create/edit-mix's proposal
   round fully decodes and validates every source (and any speech
   `.words.json` hash) but produces no mixed audio, ASR or network call
   either. You then render in the same run with your own frozen proposal (its
   path and SHA-256), no person's approval being needed. The person need not
   supply a score or a mix spec: author one within the filled form.
4. Run the leaf's QA. Measurements, ASR and waveform stats are evidence, not
   listening. Preserve FAIL/WARN, estimated subtitle timing, unverified
   pronunciation/identity/performance and a short-clip's WARN-not-defect
   missing LUFS. A warning is not a reason for unlimited retakes or a
   generation re-roll. Music analysis can stand alone on existing music,
   including vocal tracks, without a production job. Separate measurements,
   tempo/key/structure estimates and unverified instruments/genre/vocal absence;
   never invent listening, lyrics or a semantic verse/chorus interpretation.
   [Delivery](references/delivery.md) holds the once-only brief check and the
   packaging rules.
5. Deliver the leaf's Report (<Delivery>), durable paths and take/call tally.
   Speech is free of provider fees but limited to one take plus one corrective
   per script, including failed calls. Deterministic create/edit/analyze-sfx
   uses no model takes or provider fees. Generate-sfx defaults to the local
   Medium engine ($0 spend, seed-controlled, no loop/prompt_influence) within its
   attempt cap; only an explicitly chosen fal call spends against an approved
   cap and USD estimate. Reuse surviving audio after a packaging failure; do not
   synthesize again to fix a sidecar. Generate-music defaults to three local
   attempts (two variants plus one corrective), hard cap eight; fal requires an
   explicit approved call and USD cap. It never falls back across engines.
   Corrections need a new frozen proposal and preserve consumed attempts. A
   finished WAV or mix master can feed a video job; Video Creator reads it from
   the job folder when the person tells it to continue. Mix places
   already-finished speech/sfx/music sources on a shared timeline with
   gain/fade/envelope automation - no synthesis, no engine, no model call, zero
   spend at every step (propose and render alike); normalization, when requested,
   is one measured constant-gain pass, never a dynamic limiter. It never
   separates stems from a rendered master and never loops a source (that stays
   with edit-music). A changed placement/gain/duration needs a new frozen
   proposal, same as music; `edit-mix` only ever loads a previous PASS/WARN
   bundle, never a FAILed one (that returns to `create-mix`'s own retry).

The skill tree is the maintainer's: never write into skills/ outside
skills/learned/; a leaf whose procedure and the runtime disagree is reported in
one line after the delivery, not patched. Never install a TTS engine or register
a new voice; work only with what is already live.

</Run>
