# SFX brief

Read it in the intake step of every sfx leaf (`create-sfx`, `generate-sfx`,
`edit-sfx`, `analyze-sfx`): it turns the person's brief into the leaf's filled form
and says what only the person decides. Never show the form to the person. The
kernel's `<Intake>` and `<Approvals>` apply; this holds what sfx adds.

## What to settle

Identify the triggering event, the intended meaning and the listening context.
Note whether the sound should attract attention or stay unobtrusive, and any
sensitivities or protected source content. Preserve explicit repetition or timing
needs, but check what the chosen engine can do (a loop is a fal control; local
rejects it) rather than assuming a seamless loop; when the brief leaves the sound
open, ask Creator for directions (`<AskingAnother>`) and decide from its
recommendation, saying which direction you took. For a
revision, settle what changes and what must stay recognizable in the original.

## References

Supplied examples or descriptions help to communicate the event. No compulsory
search and no invented listening verdict. A found recording is neither licensed
reuse nor upload permission merely because it resembles the wanted sound; keep
the source and the permission details explicit.

## Acceptance

Does the returned evidence address the agreed cue and its intended use? Technical
measurements do not prove perceived pleasantness, realism or seamless looping.
Preserve those limitations and ask the person for their listening judgment when it
is needed, instead of taking repeated takes on unsupported inference.

## Choosing and filling

### Allowance

`generate-sfx` defaults to the local Stable Audio 3 Medium engine: $0 spend, no
paid approval needed. The explicit `fal:elevenlabs-sfx-v2` alternative proposes 3
variants + 1 corrective by default (a proposal, not a spend grant) and needs the
person's spend approval, asked once with the cap and the USD estimate, before any
call, never a default budget. `create-sfx`, `edit-sfx` and `analyze-sfx` spend no takes at
all.

### Short SFX, not a described score

A closed set of eight local kernels (click, beep, chime, whoosh, riser, pop,
ui-tick, noise-burst) is `create-sfx`: free, zero model, no network call. Fill
`kind`/`seconds`/`pitch` from what the person actually asked, never approximating a
real-world sound with the nearest kernel. Anything else described (a door creak, a
crowd cheer, an engine start) is `generate-sfx`. It defaults to the installed local
Stable Audio 3 Medium engine (`engine` omitted): $0 spend, no paid approval, a
`seed` (default 0; the actual seed used is reported per attempt). It rejects
`loop`/`prompt_influence` outright, so a person who asks for either gets a question
offering the fal alternative, never a silently dropped control.

Choosing the paid `fal:elevenlabs-sfx-v2` engine is always explicit, never picked
because local seemed slow or the person merely prefers it: the brief needs a loop or
prompt-adherence control that only fal offers. Before any call it needs the
person's approval, asked once in the chat where the instruction was given, of the
attempt cap and a USD estimate at the published per-second rate, stated with the
`sound` text, `seconds` and `loop` you will use; the answer is the grant, the same
way for any metered leaf. It takes no `seed` at all, so a request for a
reproducible fal take is a question to the person, never silently dropped or
rerouted to local. Neither engine ever substitutes for the other silently.

`edit-sfx` changes an existing file (trim/pitch/reverse/pad/fade/normalize/convert)
and is never a substitute for a fresh `generate-sfx` take; a defect in an existing
SFX is a `revise` on the leaf that made it, not a re-roll disguised as an edit.

## Round-trip and approvals

- `analyze-sfx` returns findings only, like `analyze-speech`, so a job folder is
  optional.
- `generate-sfx`: with no engine named, use the local Medium default (no paid
  approval to ask for; state the requested `seconds` and `seed` if the person cares
  about a specific take). With `fal:elevenlabs-sfx-v2`, the person's spend
  approval (the attempt cap and USD estimate, quoted), or the cap a teammate's
  request states as the person's approval, is what releases the first call; your
  own engine-availability finding never stands in for it. Never take a seed on fal
  or a loop/prompt_influence control on local; the leaf rejects both.
- A finished sfx WAV may later feed a video job as one distinct placed audio cue, or
  a mix (`create-mix`) as one of its `sources`; never fold it into a video
  generation job.
