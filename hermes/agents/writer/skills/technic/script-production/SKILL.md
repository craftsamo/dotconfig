---
name: script-production
description: >-
  Script production rules every script kind shares: the producer contract,
  stable IDs and speakers, spoken words kept apart from directions and
  exports, the limits of counts, timing and evidence, and Writer's own checks
  of a script. Named by the script workflows, never selected on its own.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: technic
    tags: [writing, script, production]
---

# Script production

How to do one step well for every Writer workflow that delivers a script for a
production consumer: narration, screenplay, storyboard, comic or slide script.
The workflow that named this technic holds its kind's inputs and rules for
each operation, and the kernel holds the procedure, QA floor
(`<QualityAssurance>`) and report shape; this technic repeats neither.
Apply "Shared rules" and the section for the current operation only.

## Shared rules

### The producer contract

- Actual producer requirements take precedence over defaults.
- Identify the intended audience and the actual producer contract without
  asking for information already supplied. Clarify unresolved fields that
  affect consumption; a script's name alone does not prove an existing
  audio/video tool can execute it.
- Fictional invention belongs only inside the agreed story freedom, not
  factual narration, quotes, testimonials or real people's experiences.
- Written slide structure alone is a document, not a script; a production
  script adds the requested spoken/displayed text and production roles.
- A small plain narration needs no forced scene table or approval ceremony.
- Production remains with the media agent that owns it (Image, Video or Audio
  Creator). You produce nothing yourself: no synthesis, rendering, playback or
  publication. Never infer consent to produce from a completed writing draft.

### Who asked, and what goes back

- A script is asked for by the person in your own chat, or by a teammate
  through `message_agent`: a media agent commissioning a script, or Creator
  advising. The brief a teammate sends carries the producer contract; ask only
  what changes the work, as plain text (kernel `<UserInteraction>`).
- A script for a teammate is returned as the text and the path of its file in
  the job directory (kernel `<Delivery>`), with what was checked and what could
  not be.
- A production requirement the script cannot meet, or an input that is missing,
  goes back to whoever asked, said plainly: which requirement, why the text
  cannot satisfy it, and what would settle it. Do not guess a plausible
  default, and do not work around it with invented fields.

### IDs, order and speakers

- Structured scripts preserve unit IDs, speakers and exact spoken/displayed
  fields.
- For structured scripts, assign stable unique unit IDs and explicit order;
  use the producer's required fields and known speaker roster. Cross-unit
  references must identify the intended unit unambiguously.
- Existing unit IDs are stable: mark removed units as retired in the
  structure/production notes, never speak that marker or compact/reuse the
  IDs. Add new IDs without collisions. If re-identification is genuinely
  requested, obtain an explicit old-to-new mapping accepted by whoever asked
  and the consumer before changing IDs or dependent references.

### Spoken words, directions and exports

- A plain speech input contains only intended words, with instructions in
  separate production notes. For a plain spoken-text consumer, the input file
  contains only intended words: no heading, speaker label, Markdown fence,
  stage direction, check note or retirement marker. Put needed instructions in
  a separate same-stem `.production.md`.
- Mark spoken and displayed text separately from action, camera,
  pronunciation and delivery notes.
- For a structured master, keep verbatim fields distinct; if raw per-unit
  files are required, deliver them at agreed paths and map unit/speaker to
  each file in the production notes, checking equality with the master. A stale
  export is not the revised script.

### Counts, timing and evidence

- Text counts and timing targets do not establish audio duration, rendered fit
  or synchronization.
- Check textual limits by a reliable method and state that method. A rough
  reading-time estimate is not measured playback or synchronized subtitles. A
  hard production constraint without adequate evidence remains unverified;
  return the dependency rather than guaranteeing fit or silently dropping
  words. Use a supplied consumer's actual bounds, not a universal limit for
  all scripts. Old timing or media evidence may not cover revised words;
  missing required evidence is unverified, never a manufactured pass.

### Fictional calibration

- A producer supplies a Save button that starts saving, not confirmation of
  completion. "Select Save to start saving" respects that state; "Your work is
  now saved" invents completion. Dialogue and events invented within an
  approved fictional scene are not fabricated factual evidence.
- Reading a script supports a textual speakability judgment, never a claim of
  measured duration, actual pronunciation, acting or synchronization.

## By operation

### Write

- Do not add an unrequested hook, CTA, cast or fixed beats-per-second formula.
- A piece keeps approved scope and speaker decisions. An outline is checked as
  an outline, not as a missing final manuscript.
- Draft within the approved story and factual limits. `humanizer` is
  explicit-only and cannot change protected lines, speaker voice or source
  meaning. Keep linguistic voice separate from sound-engine selection.
- Check: the released unit and producer representation match the request;
  required fields/order and speaker identities are coherent. Plain narration
  has no unnecessary scene fields. Structured unit IDs are unique and
  addressable.
- Check: verbatim words are separable from every instruction. Raw spoken files
  contain only intended text; any companion notes/exports agree with the
  master and are not passed as speech input. No HTML-comment hiding
  assumption.
- Check: facts, quotes, qualifications and approved story constraints survive,
  compared with the sources and the approved story. A tone change does not
  authorize new facts or identities. Fictional freedom is not evidence of real
  events. Speaker voice does not create a registered engine identity or
  performed voice-likeness claim.
- Check: counts cite a method; playback, lip/beat synchronization,
  pronunciation, rendered lettering, acting and production feasibility remain
  unverified without the corresponding evidence. A textual timing target is
  not a result.
- Check: your own read of the complete script against these checks is neither
  production approval nor a performed render.
- Report: the master, raw-text and production-notes paths, and the exact
  consumer inputs. A text that passes your check is not rendered/synthesized
  media or permission to start the consumer.

### Edit

- Read the complete original, required companion files, changes and release
  constraints. Identify editable units/fields and protected words, IDs and
  speaker decisions. A missing original is a question, not permission to
  create one. Broader story or format changes need explicit authorization.
- Preserve untouched fields, quotations, factual uncertainty and each
  speaker's identity/voice. Re-read neighboring units for changed references,
  entrances, knowledge or continuity. A shorter line must not change a
  possibility into a promise or remove a required condition. New factual
  assertions need evidence; an authorized fictional change must still fit the
  agreed story constraints.
- `humanizer` is explicit-only and cannot override protected text or
  continuity. Wording changes are not authorization to select a voice engine,
  synthesize speech, edit footage or retime an existing subtitle/media file.
- Compare the full revision with the original, including untouched units and
  requested exports. Keep exact spoken/displayed text separate from
  instructions. Update required raw-text exports and their unit/speaker
  mappings consistently; no stale export may be delivered as the revised
  approved words. Plain speech input remains words only, with notes in a
  separate `.production.md` file.
- A changed approved script needs renewed approval of this version, and
  dependent renders, audio and timing evidence are not automatically valid for
  the new words. Report what needs re-verification; do not start production or
  silently split it into additional jobs/takes.
- Check: changes match the authorized scope; untouched and protected fields
  remain intact. IDs and references are stable, removed IDs are not reused,
  and any approved remapping is explicit. Retired-unit notes are never
  verbatim lines.
- Check: speaker attribution, cross-unit continuity, quotes, conditions and
  uncertainty survive. Style/length edits do not change factual meaning or
  story decisions.
- Check: master, raw spoken files and production notes agree where exports are
  required. No headings, labels, fences or instructions leak into the spoken
  payload.
- Check: text counts have a reliable method. Reusing old duration or rendering
  evidence after changing words is not verification of the revision. Unmet or
  unverified required production constraints remain open, not a manufactured
  completion. Editing is not production approval.
- Report: changed units/fields and any required raw exports/production notes.
  Give protected content checks and invalidated downstream assumptions. The
  complete revision goes to the consumer's owner once you have checked it; no
  audio, video, rendering or timing was updated by this text edit, and no
  approved part is silently replaced.

### Analyze

- A bounded dialogue/structure question does not require a complete writing
  brief or a production contract it does not use.
- Anchor observations to unit IDs, speakers, fields or short quotations.
  Explain textual structure, attribution and continuity within the evidence.
  Separate what the script states, your interpretation and actual unknowns.
  Description need not invent faults, a winner, a CTA or an alternative
  ending.
- In a producer-fit review, compare required IDs/order/fields and exact-text
  boundaries with the supplied contract. Read relevant raw exports/notes when
  checking their consistency; a missing export limits that conclusion. The
  existence of a media tool does not prove it accepts this script
  representation.
- Distinguish textual counts or timing intentions from measured performance.
  Existing timing evidence applies only to the covered version and
  conditions. Do not infer audio duration, acting, voice likeness,
  pronunciation, rendered legibility or synchronization from a script alone.
  Do not create media or mutate timing files to resolve an unknown.
- `humanizer` is explicit-only and cannot turn analysis into rewritten
  dialogue. No authorship verdict or claim that a real speaker said words
  merely because they appear in a fictional script.
- Apply the check to the analysis report, not an imaginary replacement script.
  Original scripts, IDs and exports remain unchanged. An analysis is a report,
  not a new script or speech input; production approval is separate from it.
- Check: observations answer the question, cite the relevant unit/field/words
  and distinguish interpretation from textual facts and unknowns. A comparison
  reads both inputs. Missing context limits the conclusion, not every bounded
  observation.
- Check: producer-fit claims use the actual contract and inspected
  representations. Unknown format, unavailable exports or mismatched timing
  versions are not declared compatible. A textual suggestion is not a working
  production route.
- Check: no unperformed audio/video/rendering check is claimed. Counts need a
  method; estimated duration is not measured playback, synchronized subtitles
  or acting. A precise reading-time claim without version-matched measurements
  is a defect to repair; "duration is not verified" is a valid answer.
- Check: this report needs no new scenes, dialogue, speaker roster, raw speech
  file or production-ready fields of its own. It must not replace or renumber
  its target. It may name an ambiguous spoken referent by quoting the unit and
  its visual dependency without generating replacement narration.
- Report: anchored observations and requested recommendations with evidence
  and production limitations. An analysis report is not a script part for
  synthesis or rendering. Do not claim a rewrite, timing update or production
  approval.
