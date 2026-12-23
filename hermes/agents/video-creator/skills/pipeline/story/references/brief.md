# Story brief

Read it in the intake step of `create-story`: it turns the person's brief into the
leaf's filled form and says what only the person decides. Never show the form to the
person. The kernel's `<Intake>` and `<Approvals>` apply; this holds what a story adds.

## What to settle

Settle with the person: the premise (setup, turn, ending), the purpose and viewer, the
aspect and length (fps only if the person asks: 24/25/30/50/60, default 30), the cast,
the world and its look. The cast means approved art that already exists: a mascot
anchor and its pose pack, a library character, or supplied character images. An
unspecified cast is not "no cast": ask whether it means existing characters or new
ones. New characters and missing poses are Image Creator's mascot units (a new design,
or a round-B `pack: custom` of the missing poses on the approved anchor) before or
alongside the storyboard. Tell the person up front that there is no lip sync: speaking
is staged with poses, expressions and timing.

## Choosing and filling

`create-story` is the route for a short character story (10..120 s): recurring
characters from their approved art act out a narrative across scenes, with dialogue
from an approved script and a finished soundtrack, staged by you as 2.5D HTML
animation. It is not a learning explanation with a character (`create-explainer-video`),
a piece that presents a product or place (`create-promotion`), a model-generated music
video (`generate-music-video`) or a generated shot (`generate-clip`). Characters are
never generated per scene: generated video drifts from the approved art.

You resolve the cast yourself: a library character through the `characters` tool where
the configuration has it (`list`, then `show <slug>` for the card, then `show <slug>
visual` / `animation` / `voice` for that medium's guide and approved files; approved
package content only, drafts and archive are never canon), otherwise the art and
identity the person supplies. Never scan the home directory, never invent a character,
and keep private asset names out of what the person did not ask to see.

Plan the dependency order as separate units: the script (the person's, or Writer's
`script-screenplay` workflow when they want it; every spoken and on-screen line),
cast art through Image Creator, then your frozen storyboard, then voices through
Audio Creator's `generate-speech` per line (with the exact words of the script; it
synthesizes them at once, free) and `create-mix` for lines, music and SFX on
the storyboard's timeline (captions come with the Mix when the speech has word timing).
A pending storyboard is a useful preliminary plan; dependencies can be released once
it names what they need. Never write a line, synthesize speech or generate art
yourself.

## Round-trip and approvals

- `cast` is a comma list of `id=path` pairs pointing at approved art (one image or a
  pose directory per character); `script` is the approved script file. Round A returns
  `proposal-v<N>/storyboard.md`, its SHA-256, the cast hashes, a status and a pending
  list. Record them in the job's record; the storyboard (beats, cast on screen, quoted
  lines, world, audio plan) goes to the person in your delivery, and no one approves
  it. `approved_plan` + `approval_sha256` are that file and its hash, which you froze.
- For each pending id, ask its producer as its own unit (`<AskingAnother>`), and place
  the finished file it delivers:
  - `script`: the person's, or Writer's `script-screenplay` workflow (write); a changed
    line means a new storyboard.
  - `cast:<id>-<pose>`: Image Creator's `generate-mascot` round B for the missing poses
    only: `intent: revise <that character's round-A dir>`, `anchor: <approved
concept>`, `pack: custom`, `items: <missing poses>` (at least two items; batch the
    missing poses of one character). A character that did not come from a mascot job
    is a new `generate-mascot` job with the supplied image as `reference`. Either
    spends: ask the person here for the count and cost first and pass the approved
    cap in the request. Take the new pack directory: only items its manifest marks passed count.
  - `audio`: Audio Creator: `generate-speech` for each line from the approved script,
    then `create-mix` placing lines, music and SFX on the storyboard's audio plan into
    one master of the exact duration. These are free: when the reply wakes you, take
    the master (and the Mix `captions.json` when captions are drawn) from its
    subfolder.
- Changed beats, lines, cast, duration or aspect need a new numbered storyboard and
  hash; redrawing a place or restaging a shot does not.
- A teammate's request for a story is free and runs at once: fill the form, run
  `propose` into the folder the request names and continue there, replying with the
  storyboard's path and SHA-256 and the paths of what you made. A missing cast pose
  or audio stays a pending id named in the reply, since no other agent is asked in
  a teammate's turn.
