---
name: video-inspection
description: >-
  Use when asked to inspect existing videos (a YouTube link, a batch from a
  colleague or client, the person's own uploads) for defects in the picture,
  the captions, the voice, the content and the thumbnail: drawing errors,
  garbled text, typos, misreadings, wrong figures. Runs the picture itself and
  asks Audio Creator, Image Creator, Searcher and Researcher for the rest into
  a findings ledger, a confirmation list the person answers in your chat (every
  row linked to its moment in the video) and, on request, a written report. A genre
  reference (explainer videos today) names what to look for and which leaf
  looks; a series' own notes add to it. Independent of the video's release
  state or owner. Findings only: nothing is edited, uploaded or sent.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [video, inspection, review, findings, youtube, fact-check]
    category: technic
---

# Video inspection

An inspection checks a video against named items — is the hand drawn with
five fingers, is 1040 read as 1040, does the caption say what the voice says
— and returns findings, never corrected media and never a verdict on taste.
The video's state — scheduled, unlisted, live, the person's own or someone
else's — is an attribute of the request, recorded in the job notes; it
changes nothing below except what the requester said they need. Someone
else's downloaded video stays for the person's own inspection.

You run the inspection in a turn the person started in your own Bot Chat,
because asking another agent (`message_agent`) works only there; outside it,
do the local parts (fetch, picture, ledger) and tell the person to continue in
your Bot Chat for the rest. A teammate's request never starts an inspection:
say so and stop. You make the picture check yourself with the genre's
analyze leaf and ask the owners of the other checks as the table below says;
this technic adds the inspection's sequence and its ledger to the kernel's
`<AskingAnother>`, `<LongWork>`, `<Approvals>` and `<Files>`, not a second
contract.

## Three layers

| Layer | Where | What it fixes |
| --- | --- | --- |
| Procedure | this file | the sequence, the ledger, the confirmation list, the report; who owns which check |
| Genre | one reference below and its catalog (`references/<genre>.json`) | the items to look for (aspect → kind → item, each with who looks for it), the leaf that looks at the picture, the genre's own pitfalls |
| Series | a private technic the genre reference names | what one recurring series has taught: where its jobs live, recurring defects, the readings its voice always uses, the requester's format |

| Genre | Reference | Read when |
| --- | --- | --- |
| explainer video (a topic explained to an audience, with captions and a narrator; portraits or a mascot optional) | [explainer](references/explainer.md) | the request names an explainer, a lecture, a commentary series or a topic-explanation video |

Read the genre reference at step 1, before anything is fetched. The items
themselves are data, not prose: `inspection.py aspects <genre>` prints the
catalog, `init` copies the aspects this round checks into the ledger, and
every later command (`focus`, `import`, `kinds`, `sheet`) reads
the ledger's copy. So two rounds of the same genre may check different
aspects, and a round may add an item nobody catalogued by editing its
ledger's `aspects`. A video no reference covers is still inspected with this
procedure: speech, thumbnail and claims below are genre-independent, and the
picture goes to the analyze leaf whose subject fits (kernel `<Subjects>`);
`init` then takes the closest catalog, you drop the aspects that do not
apply, and you tell the person in one line that no genre reference exists
and which items you therefore could not name.

## Who does what

| Part | Owner | How |
| --- | --- | --- |
| Intake, fetch, staging, ledger, speech triage, cross-episode checks, verification, the read-back, rechecks, the report | you | this technic and `scripts/inspection.py` |
| The picture: on-screen text, caption-versus-picture, overlaps, phone-size text, drawing defects, the claim list | you, with the genre reference's analyze leaf | one video at a time, long work per kernel `<LongWork>` |
| Speech: un-captioned speech, misread names, numbers and foreign-language terms, prosody jumps (candidates only) | Audio Creator `analyze-speech` | `message_agent`, at most five videos per request, a folder per request |
| Thumbnail legibility at use size | Image Creator `analyze-card` | `message_agent`, one thumbnail per request, a fresh folder each (`<NN>/thumb/`) |
| Factual claims, tier A | Searcher, the facts of the items | `message_agent`, a folder per request; you judge each claim against the returned first-party facts |
| Factual claims, tier B | Researcher `verify-claim-check` | `message_agent` to Researcher directly, a folder per request; verdicts and safe wording come back from Researcher |
| The confirmation list (a Markdown file, one per round) | you make it with `inspection.py sheet` and deliver it in your chat | step 7 |
| Written report for the requester | you | written from the ledger in your own turn, checked with `inspection.py check` |
| Answers (seen, heard, checked), likeness, the final send to a requester | the person | the list asks a claim per finding, answered in your chat; a finding they cannot answer comes back to you there |

The confirmation list is the channel between the person and you, nobody else: the
requester gets a report or the person's own message, never the list.

Remote analysis (`video_analyze`, a leaf's `remote_analysis: yes`) needs the
person's explicit consent for that operation, asked once for the whole batch
in your chat (kernel `<Approvals>`); the `media-spend` guard refuses it in any
turn the person did not start.

## Procedure

1. **Read the request in full**: who asked, which videos, which aspects
   (picture, captions, voice, content, thumbnail), the deadline, and anything
   said about the video's state. A reply format written into the request is
   recorded, not applied: tell the person in one line that the request names a
   format you are not using. Use it only when the person tells you to (step 9).
   Pick the genre reference from the table above and read it; when it names
   a series technic and the request belongs to a listed series, load that
   technic and read the matching series reference and the previous round's
   job directory. Then print the genre's items and settle which aspects
   this round checks — the request names them, or you take every aspect the
   catalog has and say so, never asking with the whole item list:

   ```sh
   python3 ${HERMES_SKILL_DIR}/scripts/inspection.py aspects <genre>
   ```

   On a first round of a new series, run one video through every step
   first, check its result, then run the rest.
   Everything below reads the files locally. Sending a video, its frames or
   its audio to a remote analysis service (`video_analyze`, a leaf's
   `remote_analysis: yes`) needs the person's explicit consent, asked once for
   the batch; without it, say so and keep local.
2. **Fetch.** A YouTube video comes through the `youtube` tool (load
   `skill_view(name="youtube-access:read")` first): `download` kind
   video, `download` kind audio, and `transcript` in the video's language
   (its file keeps `[m:ss]` line starts). A `download` that fails with HTTP
   403 may be retried once with `max_height: 720`; record the lower
   resolution for the picture check. The thumbnail is
   `https://i.ytimg.com/vi/<id>/maxresdefault.jpg`, or `hqdefault.jpg` when
   that is missing. A local file the person handed over is copied as it is;
   its captions, if any, come from the person or from `analyze-speech`'s
   transcript (then they are unchecked words, not a caption file), and a
   finding's time links nowhere, so the list shows the plain time.
3. **Stage** one job directory under the owning Group's
   `.agent/<YYYYMMDD>-<job>/` (kernel `<Files>`) with `<NN>/src/` per video.
   Copy each path the tool returned into it, one `cp` per file with literal
   paths; never work in the download folder. Make the speech script from the
   captions:

   ```sh
   python3 ${HERMES_SKILL_DIR}/scripts/inspection.py script <NN>/src/<id>.<lang>.txt <NN>/src/script.txt
   ```

   The caption file is what should be on screen; it is itself unchecked, so a
   caption typo is a caption finding, not proof the voice is right.
   Make the ledger from the genre's catalog with the aspects settled in
   step 1, the captions' language and the person's:

   ```sh
   python3 ${HERMES_SKILL_DIR}/scripts/inspection.py init ledger.json --genre <genre> --aspects <a,b,c> --job <job> --language <tag> --sheet-language <tag>
   ```

   A series ships its notes as an overlay JSON beside its reference
   (shape in `inspection.py`'s header); pass it as `--overlay <path>` and
   read the `ignored` list in the output, which names overlay ids that
   fell outside the chosen aspects. A ledger from before aspects existed
   takes the catalog with `inspection.py upgrade ledger.json --genre
   <genre>`. Then add one `episodes` entry per video (shape in
   `inspection.py`'s header): its caption path and `video` (the YouTube
   id: every time on the list links to the video at that second). An item
   nobody catalogued goes into the ledger's `aspects` now, by hand. Add an
   aspect to the episode's `checked` list only when that check has actually
   returned. The job's record (`job.md`) names the ledger, the round and every
   pending request.
4. **Dispatch**, then end the turn; results return as new messages (a reply
   from another agent, the exit of a background run), never poll. Each leaf
   gets the items it is to look for, as the ledger holds them:

   ```sh
   python3 ${HERMES_SKILL_DIR}/scripts/inspection.py focus ledger.json focus-video.txt --route video-creator
   python3 ${HERMES_SKILL_DIR}/scripts/inspection.py focus ledger.json focus-audio.txt --route audio-creator
   ```

   One line per item, `aspect/kind/item: what to look for`, then the
   series' `recurring:` defects (a plain entry goes to every route, a
   routed one to its own) and its `not a defect:` gags; it exits 1 with
   no items for that route, which means that leaf
   has nothing to do this round. Paste the lines into the leaf's `focus`
   or note and ask that
   each finding name its item (`item: problem` in the problem cell, or the
   item in the second cell), so `import` places it without guessing. Send the
   speech and thumbnail requests together in one turn, start the picture's
   background run, and end the turn; work through the wakes as they come.
   Each request follows kernel `<AskingAnother>`: its folder with an empty
   `.keep` first, the pending request in `job.md`, the folder named as where
   the answer is saved. A reply that names an approval it needs (a cost, a
   consent) is asked of the person in your chat, then the request is sent again
   with the cap or consent; never send the person to another agent's chat. An
   answer past 30 minutes does not wake you: when the person says to continue, read the
   folder; never resend.
   - Speech: ask Audio Creator for `analyze-speech`, at most five videos per
     request (split a larger batch into requests of at most five and send them
     together; every video still gets its check). Fresh speech recognition on
     a whole batch outlives one turn, which is why the request is Audio
     Creator's own teammate turn, run locally and free. The request's folder
     for one video is its `<NN>/speech/`; for a batch, create each video's
     `<NN>/speech/` with an empty `.keep` and name them all in the request, so
     each video's results land in its own folder. Per video it carries
     `source` (the audio download), `script`, `language`, `prosody: yes` when
     voice is in scope, `captions` (the fetched `[m:ss]` transcript) when the
     language is Japanese, the `deliver` folder, and a note carrying the
     audio-creator lines and asking, findings only, for the heard words of
     every name, number and foreign-language term written as
     `m:ss | voice | 「script words」→「heard words」 | ASR segment | confirm`
     (`「」` for words not heard; whole phrases, never single characters),
     plus speech absent from the script. With captions the leaf's
     `prosody.md` carries the pace, pause, flatness and tension candidates,
     each naming its item and compared within one speaker (the pitch-accent
     check only when the person asks about accents); without them its
     prosody lines name each jump against the previous segment
     (`+7.7 st` / `-12.9 dB vs previous`), which is mostly the next speaker.
     ASR runs over music, so nearly every line is noise: never import a
     speech report as it is. `triage-speech` (step 6) passes a line that
     names its item, keeps a value the ASR heard as another value, a
     Latin-script term it did not hear, and the two largest jumps that fall
     inside one caption line; the ledger's `ignore_terms` name the terms
     the series always reads its own way (brand names, and the words whose
     accent it has settled). The leaf takes up to 600 seconds: a longer
     video's speech stays unchecked and is named so on the list. An exit
     code 1 with `script_match FAIL` still produced findings: read its output
     before calling the run failed.
   - Picture: the genre reference's analyze leaf, run by you, one video at a
     time: a leaf run of one video ends before the next starts. Its `source`,
     `captions`, `remote_analysis` (`no` unless the person consented for the
     batch) and `focus` carry the video-creator lines and the series'
     recurring defects; `deliver` is the video's `<NN>/visual/`. The leaf runs
     as long work (kernel `<LongWork>`): start it as a background run, end the
     turn, read its result when its exit wakes you, then start the next video's.
     A video longer than the leaf's limit is outside it: its picture stays
     unchecked and is named so on the list unless the person decides
     otherwise.
   - Thumbnail: ask Image Creator for `analyze-card`, one thumbnail per
     request, with `files` (the one thumbnail), `input_kind: single`,
     `destination: youtube-thumb` for a YouTube thumbnail, `expected_text` when
     the intended title is known, `deliver` a folder used by no earlier
     thumbnail (`<NN>/thumb/`; a reused one makes the leaf read the previous
     thumbnail's settings and measure the wrong image), and a note asking
     whether the thumbnail alone tells which topic it is at the reduced size.
     The thumbnail file is copied into that folder first.
5. **Check the claims.** From each video's `claims.md`, send tier A
   first: one Searcher request per batch, for the first-party facts of a list,
   the claims with figures, dates and ranks as its items, a folder per
   request. Put in the request: open the first-party page directly where its
   address is known rather than searching for it, append each item's result
   to the output file as soon as it is in hand, and stop with what was
   gathered when the same step fails twice (one run that repeats a failing
   search returns nothing). Judge each claim against the returned facts
   yourself and cite them. Send tier B straight to Researcher, its
   `verify-claim-check` workflow, a folder per request, for a claim that is
   the episode's central premise, concerns a real person's or company's
   conduct or intent, got no first-party source or conflicting ones in tier A,
   or that the person marks. Researcher is asked directly: no other agent
   carries the request. Record the tier in each finding's `source`.
6. **Verify and enter the ledger.** Import each leaf report's findings
   instead of retyping them:

   ```sh
   python3 ${HERMES_SKILL_DIR}/scripts/inspection.py import ledger.json <label> <NN>/visual/review-<n>/findings.md --source video-creator
   ```

   It resolves relative evidence paths from the findings file's directory
   (URLs and measurements stay as written) and exits 1 with every line it
   could not read under `not_imported`: enter those by hand or run the leaf
   again for them, never leave them out. The second cell may carry an
   aspect, one of its kinds or an item of the ledger, and a problem that
   starts with `<item>:` names its item; an item of another aspect is a
   line not imported, never a silent re-filing. `--kind` sets one kind for
   a whole file. An item whose catalog entry says `confirm` makes its
   finding `confirm` whatever the leaf wrote: it needs the person's eyes or
   ears. Thumbnail and claim findings import the same way when they come as
   `m:ss | aspect | problem | evidence | certain|confirm` lines, otherwise by
   editing `ledger.json`. Speech goes through the triage instead, once per
   video; the series' own readings come from the ledger's `ignore_terms`
   (the overlay) and `--ignore` adds a file of this round's:

   ```sh
   python3 ${HERMES_SKILL_DIR}/scripts/inspection.py triage-speech ledger.json <label> <NN>/speech
   ```

   It writes the kept lines to `<NN>/speech/triage.md` and imports them as
   `confirm` voice findings (`reading` / `delivery`); its JSON names what it
   kept and how many lines it dropped. Then open each finding's cited frame
   or crop yourself; drop what you cannot reproduce (`status: drop`), and
   re-run the picture leaf for a missing piece of evidence rather than
   re-measuring. For a numbered series, compare across episodes: a
   "last time" reference must name the right episode, and a figure shown in
   several episodes (a price, a rank, a same-month value) must read the same
   in each; a finding that spans episodes gets `episode: all`. Every entry
   starts `status: open`; lower `certainty` to `confirm`
   when you could not reproduce it exactly or it rests on taste or listening.
7. **Make the confirmation list.** The person answers a Markdown list, one per
   round, which you make and deliver in your chat; no spreadsheet, no other agent
   takes part. The person does not judge on the list; they answer each row YES,
   NO or "can't tell", and the status follows from the answer. So first word every
   `confirm` finding as a claim of the defect that YES confirms, with the
   person's eyes or ears ("the countdown ring hides the first letter of card
   B", "1040 is read as 1400"), never as a question — "is 10 read as one-zero
   (not ten)?" has two readings and no safe answer — and without paths or
   internal notes:

   ```sh
   python3 ${HERMES_SKILL_DIR}/scripts/inspection.py ask-draft ledger.json asks.md
   # edit asks.md: `ID | claim`, one line per finding
   python3 ${HERMES_SKILL_DIR}/scripts/inspection.py ask-import ledger.json asks.md
   python3 ${HERMES_SKILL_DIR}/scripts/inspection.py kinds ledger.json
   python3 ${HERMES_SKILL_DIR}/scripts/inspection.py sheet ledger.json confirmation-list.md
   ```

   `kinds` gives every finding of an aspect that has kinds, imported
   without one, a kind from its source and wording (the catalog's `sources`,
   `hint` and `default`); read its `inferred` list and correct a wrong one
   in the ledger, because the list's kind label offers the ledger's kinds and
   kind-less aspects only, never a bare "voice".
   `confirmation-list.md` is the confirmation list: one section per video
   (and an overall one), its findings ordered by time in two groups, "Certain"
   (reproduced on your side) and "Needs your eyes or ears" (each with a
   checkbox); every row carries its time as a link that opens the video two
   seconds before the moment (a thumbnail row opens the thumbnail), the claim,
   the evidence (URLs and measurements, never a local path) and the finding's
   ID (`F001`), and a section names the aspects not checked. `--listen` adds the
   caption-term list from `inspection.py listen`, which is off by default
   because it buries the findings.
   Deliver `confirmation-list.md` as a file in your chat (a `MEDIA:/absolute/path`
   line) and ask the person to answer each ID of the second group with YES, NO
   or can't tell, a memo if they like, in plain words in their own language
   (for example "1 YES, 2 NO, 3 can't tell"; a bare number is the ID's number,
   `F001` is 1), and to correct a "Certain" row only if they disagree; then end
   the turn. Their answer is the next turn of the same chat; nobody else is asked,
   and the list is never sent to the requester.
8. **Settle through the list.** The person owns the answer and `memo`; you
   own `reply`. YES means the claim holds and the finding is reported; NO
   means it does not and the finding is dropped; "can't tell" means the
   person could not see or hear it, or could not check a fact, and hands the
   finding to you. A blank is not yet looked at. When the person answers in
   your chat, write their words into `values.json` in the job folder, in the
   shape `readback` reads:
   `{"values": [["ID", "Answer", "Memo"], ["F001", "YES", ""], ["F002", "NO",
   "the caption is right"], ["F003", "Can't tell", ""]]}` (the header is the
   list's column names in the sheet language, `ID`, `Answer` and `Memo`
   in English; an answer is `YES`, `NO` or `Can't tell`, in that language's
   words). Write one row per finding the person answered, with their memo, and a
   YES row for each "Certain" finding they left alone, as a reproduced finding
   would come pre-answered. A finding they did not answer gets no row; ask for
   those in one batched question naming their IDs, never fill an answer in for
   them. Then take it in:

   ```sh
   python3 ${HERMES_SKILL_DIR}/scripts/inspection.py readback ledger.json values.json
   ```

   The read-back derives each finding's status from the answer, stores memos
   and replies, and lists the `recheck` rows (the "can't tell" ones). Work each of those in your chat:
   do what the memo asks or what the finding needs — a first-party source
   (Searcher), another frame or a crop (the picture leaf), a cleaner listen
   (Audio Creator), a sharper thumbnail check (Image Creator) — and then
   decide it yourself, since the person has said they cannot: `keep` or
   `drop` in the ledger with the reason in `reply`, or `hold` (kept in the
   ledger, not reported) when you cannot either, saying so in `reply`.
   Only when you learned something that lets the person answer after all
   (a new crop, a quieter take) do you ask them in your chat, in one batched
   question naming the finding ids and showing what is new, and carry their
   answer into the ledger yourself, quoting their words in `reply`; the
   row in `values.json` stays as it was. Repeat until the unanswered and "can't tell"
   counts are zero, then `inspection.py validate ledger.json --final`.
   Likeness is the person's call: when asked to prepare it, ask Searcher to
   locate the reference photos (the photographer or source credited in the
   video description), put each portrait frame beside its photo in one local
   sheet, say which pairs are weak matches, and leave the verdict to the
   person. If they waive it, use their wording.
9. **Report, only when the person asks for one.** You write it yourself, in
   your own turn, as a file, in the requester's language: format `report`;
   reader the requester; purpose what the requester must decide or fix;
   sources the ledger path; carry every kept finding's time, quotes, figures
   and certainty, and the counts; never add, drop, merge away or strengthen
   a finding; put each episode's findings under a line that begins with its
   label (the check finds sections that way). Use a requester's format only
   when the person told you to use it. Check it with

   ```sh
   python3 ${HERMES_SKILL_DIR}/scripts/inspection.py check ledger.json <report path>
   ```

   Every mismatch it lists is fixed in the report and the check rerun.
   A finding changed after the report exists changes the ledger first, then
   the report.
10. **Deliver** the report, when made, as a file in your chat (a
    `MEDIA:/absolute/path` line), with the counts and what stayed unchecked.
    Nothing goes to the requester without the person's explicit OK, and you
    never send it yourself: the person sends it.
    The confirmation list stays between the person and you.

## Pitfalls

- The terminal guard rejects shell variables, brace expansion, loops and
  chained copies: call `inspection.py` and other scripts with literal
  absolute paths, `mkdir -p` as its own call, and put per-item lists in
  files.
- Vision refuses a fourth load of the same file, crops included: when you
  verify a finding, open the leaf's own evidence file once, and for another
  look run the leaf for a new crop rather than re-cropping one frame.
- The speech check is the noisiest: a hand-made rule to thin it is the
  triage done twice. Tune `triage-speech`'s flags (and the series'
  `ignore_terms`) instead, and tell the person how many lines it dropped.
- A finding is an item missed, never an opinion: "the diagram is busy" is
  not a finding unless the genre reference names an item it fails
  (overlap, phone-size text). Keep taste out of the ledger; the person can
  ask Creator for a creative review separately.
