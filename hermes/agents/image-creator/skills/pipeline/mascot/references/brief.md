# Mascot brief

Read it in the intake step of every mascot leaf (`generate-mascot`, `edit-mascot`,
`analyze-mascot`): it turns the person's brief into the leaf's filled form and says
what only the person decides. Never show the form to the person. The kernel's
`<Intake>` and `<Approvals>` apply; this holds what a mascot adds.

## What to settle

Establish whom the character represents, its personality, its distinguishing traits
and its intended future uses. If an identity already exists, preserve its original
assets and identify only the missing poses or changes. Do not invent a new
character because a supplied file cannot be found: ask for it. Separate the
person's non-negotiable traits from features you may propose; avoid imposing a
fixed pose count or a mandatory concept style. Reinterpreting a photo without
designing an identity is reimagine (see the
[reimagine brief](../../reimagine/references/brief.md)). A mascot request is not
automatically a request for animation, a rig or a talking model: say so when
that is what is wanted. When the person names a library character, read its visual
guide with the `characters` tool where your configuration has it; otherwise ask for
the reference.

## References

Compare silhouette, expression and perceived personality where examples would help:
[reference-research](../../references/reference-research.md). Another character is
inspiration, not a template whose protected identity may be copied.

## Acceptance

Does the character convey the agreed personality and remain identifiable across the
delivered variants? Are required features preserved and requested uses supported by
evidence? Keep the original identity distinct from the acceptance
of a later pack and from any claim of animation readiness.

## Choosing and filling

### Allowance

`generate-mascot` runs under the person's own cap; absent, the leaf's default
applies: 3 concepts, then 1 per item + ceil(items/4) correctives for the pack, every
call counted, failures included. Ask it once, before the first call, as the number
of calls (both rounds of it) and the estimated cost: that is what you propose, and
the answer is the grant. A smaller cap the person names is never enlarged. `edit-mascot` and
`analyze-mascot` spend nothing.

### Two rounds: the concept, then the pack

`generate-mascot` runs its rounds the same way as emoji (see the
[emoji brief](../../emoji/references/brief.md) "Two rounds: the anchor, then the
pack"): round A (no `anchor`) draws three full-body concepts plus a silhouette sheet;
you pick the best by your own check and the silhouette verdicts, and say why. A
person who only wanted the character stops after round A: the concept IS the
deliverable (the concepts, the silhouette sheet and your pick), so never open round
B on a request the person did not make. Round B needs `pack:` (`turnaround` for a
model sheet, `poses` for the everyday eight, `custom` + `items`) exactly as the
person chose, and follows round A at once within the one grant, as
`intent: revise <that dir>` with your pick as `anchor:`; the candidates come with
the pack, and another pick afterwards is new spend, asked once. An item that comes
back `passed: false` is delivered marked, as for emoji; a corrective for those items
only is new spend, asked once.

### A character lives once

A character lives once: the anchor is the `reference:` for its emoji pack
(`generate-emoji`, see the [emoji brief](../../emoji/references/brief.md)), and a
mascot the person wants for video goes through `edit-mascot` with
`background: chromakey` rather than a second generation. "An emoji of our mascot"
with no mascot yet is two forms in order, `generate-mascot` first, `generate-emoji`
on its anchor second, and you say so. There is no source or create leaf
for a mascot on purpose: a mascot is designed, not fetched, and a first-party mark
becomes an icon set (`create-icon`), not a character.

## Round-trip and approvals

- A reference image (a logo, a sketch, an existing character) leaves the machine
  when the backend takes it: ask for consent for that file once, in the same message
  as the spend question, before round A.
- Round A's candidates, your pick and why are delivered with the paths (and with the
  pack, when one was asked). Your pick is not the pack's acceptance, and the person's
  acceptance of the delivered result closes the job.
- Round B carries `pack:` and `items:` as the person chose; the anchor is a durable
  identity, passed on unchanged as `reference:` to a later emoji form and to
  `edit-mascot`'s chroma-key request.
- A teammate's request for a pose or an item the character's anchor lacks (Video
  Creator asking for a pose, for example): fill a round B form on that anchor with
  `pack: custom` and only the missing items, and generate it at once within the cap
  the request states as the person's approval, saving the result into the folder the
  request names. Without the cap, generate nothing: save the plan (the prompt, the
  allowance and the anchor's path) into that folder and say in the reply exactly what
  the asker must get approved, the number of calls and the estimated cost. It never
  opens a new concept round and never replaces the anchor. `edit-mascot` and
  `analyze-mascot` are free and run in a teammate's turn.
