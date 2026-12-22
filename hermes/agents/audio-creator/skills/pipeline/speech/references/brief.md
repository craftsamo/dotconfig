# Speech brief

Read it in the intake step of every speech leaf (`generate-speech`, `edit-speech`,
`analyze-speech`): it turns the person's brief into the leaf's filled form and says
what only the person decides. Never show the form to the person. The kernel's
`<Intake>` and `<Approvals>` apply; this holds what speech adds.

## What to settle

Identify the listener, the purpose, the words and any pronunciation concerns. Keep
exact text apart from production notes. Preserve an explicitly chosen voice or
character identity and a stated delivery intent; never substitute another voice to
work around a failure.

If the words are missing, say so: ask the person for the words, or, when the person
wants that, ask Writer for a draft (`<AskingAnother>`). Never invent the words
yourself and never synthesize provisional words as a finished input. The words the
person or the request gives are synthesized as given, without a round of approval
of the exact words: you state your assumptions (the voice, the sections) in the
delivery, and the person asks for changes afterwards.

Sending the person's file out (a remote listen) is asked once, with the file and
where it goes, in the same round as the related choice; the house chain may reach
an online engine, which the voice section below covers.

## References

Visual design research is not part of speech. A voice example or description the
person gives is recorded with its provenance and allowed use; never claim to have
listened to it, or that a person consented to being imitated.

## Acceptance

Compare the words with the readback and measurement evidence. Keep
pronunciation and performance uncertainty distinct from an ASR spelling variant.
Ask the person for the listening judgment when it is needed; neither a file nor a
transcript alone proves the requested delivery or identity. Ask about the specific
unmet performance criterion on the exact delivered candidate, and record the file
or version, the criterion and the person's actual observation as person-reported
evidence, not as your own listening verdict. General acceptance alone does not
prove that criterion or replace the technical and source checks.

## Choosing and filling

### Allowance

The allowance is 1 take + 1 corrective per script even though the leaf costs no
provider fee: free is not unlimited, and every synthesis call counts, successful or
failed. State it in the delivery.

### The script as given, not a draft

`generate-speech` takes the script file as given, not text to compose: never
rewrite, translate or extend what the person wrote, and keep each section to 600
characters or less. A longer script you cut yourself, at sentence ends, into
sections of at most 600 characters (the exact text of each, kept in the job
folder) and say so in the delivery: each section is a script with its own
allowance of 1 take + 1 corrective, and the script is never one paid-by-time take
stretched to fit. Pass the raw spoken-text file, not a structured master, speaker
labels or `.production.md` instructions. Changing the words is a new run asked for
by the person; the old take's timing is not proof for the revision.

### The voice

`voice:` is filled from a name the person actually gave (`house`, or the exact
`<engine>:<voice>` id); never guess an id from a description. Your own
`character_voices` catalog lookup is free, makes no audio and fills the voice
field: use it before offering a qualified voice or when the person asks what
exists. For a library character, read its voice with the `characters` tool where
your configuration has it (`characters show <slug> voice` names its `engine:id`
pairs and whether each engine is in sync); without it, ask the person for the
exact id. A qualified voice's optional `style` or `seed` may be offered only from
what that engine's catalogue advertises, looked up first; never invent a control
the person did not ask about.

`house` may reach the online Edge engine as its fallback for an unsupported or
English-dominant script. For a private or explicitly local-only brief, ask in the
same question whether the person wants a qualified local voice instead of the
house default, rather than defaulting to a fallback that leaves the machine. House
and a qualified voice never fall back into each other. The readback is ASR
text-match evidence, not a listening certification: never tell the person the line
was heard, and never ask for another take merely because the transcript came back
with an alternate spelling or homophone of a correctly spoken word.

Instrumental music is the music subject (`create-music`/`generate-music`).
Vocal-song generation and standalone audio visualization are `no skill fits`, said
plainly and never picked up through another route as a stand-in.

## Round-trip and approvals

- `generate-speech` runs from the brief at once: the words as given, the voice
  the person or the request names (`house` when none), and the sections you cut,
  with the assumptions stated in the delivery. Nothing is approved first; the
  person asks for changes afterwards, and a revision is a new run (the kernel's
  `<Approvals>` and `<Teammates>`).
- `analyze-speech`: a job folder is optional; the report is findings only, no new
  audio file. The exception is the Japanese accent and delivery check, whose
  candidate lines land as `prosody.md` under the job folder when one is named.
  Pass `captions` as `[m:ss] text` lines (a fetched transcript keeps that shape);
  the plain `script` stays for the readback. `analyze-sfx` is the same, see the
  [sfx brief](../../sfx/references/brief.md).
- A remote listen of the whole file (`audio_analyze`) leaves this machine: it
  needs the person's consent for that file, asked once in the chat where the person
  gave the instruction, or the consent a teammate's request states for that file;
  without either it does not run.
