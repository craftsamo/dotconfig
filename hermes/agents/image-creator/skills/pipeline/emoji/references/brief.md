# Emoji brief

Read it in the intake step of every emoji leaf (`create-emoji`, `generate-emoji`,
`edit-emoji`, `analyze-emoji`): it turns the person's brief into the leaf's filled
form and says what only the person decides. Never show the form to the person.
The kernel's `<Intake>` and `<Approvals>` apply; this holds what an emoji pack
adds.

## What to settle

Identify the conversation setting, the intended reactions and any wording that
must remain exact. Use an existing character or reference when given; do
not silently replace it. Distinguish creating an identity from extending its
expressions: a character's original design is a mascot (see the
[mascot brief](../../mascot/references/brief.md)), and an emoji of an existing
mascot takes its anchor as `reference:`. A pack need not mean generating
new art: settle whether the person wants new reactions, changes to a delivered
pack or findings. Ask about culturally or personally unwanted gestures where
material, not a compulsory inventory of moods. Keep the target chat surface and the
desired pack contents in the brief without copying platform geometry (the platform
table lives in the finish script). When the person names a library character, read
its visual guide with the `characters` tool where your configuration has it;
otherwise ask for the reference.

## References

When useful, compare how real packs communicate different reactions at chat size.
Look for distinguishable emotions and tone, not a style to copy wholesale:
[reference-research](../../references/reference-research.md). A photo remains
subject to separate production-use and upload permissions.

## Acceptance

Can the intended reactions be told apart in the supplied use-size evidence? Is
identity consistent with the reference or the chosen anchor, and exact text
preserved? Your pick of an anchor is not the acceptance of the pack: keep it
apart from the person's acceptance of the delivered pack.

## Choosing and filling

### Allowance

`generate-emoji` runs under the person's own cap; absent, the leaf's default
applies: 3 anchor candidates, then 1 per item + ceil(items/4) correctives for the
pack, every call counted, failures included. Ask it once, before the first call,
as the number of calls (both rounds of it) and the estimated cost: that is what
you propose, and the answer is the grant. A smaller cap the person names is never
enlarged.
`create-emoji`, `edit-emoji` and `analyze-emoji` spend nothing.

### Two rounds: the anchor, then the pack

`generate-emoji` runs both rounds within the one grant and never waits between
them. Round A (no `anchor`) draws three character sheets; you pick the best by
your own check against the character's features and say why. Round B continues at
once as `intent: revise <that dir>` with your pick as `anchor:` and draws the pack
on it. The three files, the contact sheet and your pick come with the pack, so the
person can ask for another pick afterwards: the pack redrawn on the candidate they
name, or a new round A that numbers its candidates on, is new spend, asked once.
A file the person supplies as the anchor skips round A.

An item that comes back `passed: false` in the manifest is not a failure to hide:
the leaf ran out of correctives. It is delivered marked; a corrective for those
items only (a cap of N correctives for the named items, asked once, never taken)
is new spend. Correctives on a pale-haired or pale-skinned character almost
always mean a prop (tears, sweat, "?") that must be large, saturated and off the
hair: say so in the form's `note`.

### A character lives once

A mascot's anchor becomes this leaf's `reference:` when the person's emoji is of
an existing mascot (see the [mascot brief](../../mascot/references/brief.md)
"A character lives once"). When no mascot exists yet, "an emoji of our mascot" is
two forms in order: `generate-mascot` first, `generate-emoji` on its anchor
second, and you say so.

### A published glyph and a text emoji

A published emoji glyph (Twemoji, Noto, OpenMoji, Fluent) is `source-icon`
(`icon: twemoji:rocket`, `size: 128`); there is no source-emoji leaf on purpose.
Text emoji (Approved / LGTM / Thanks) are `create-emoji`: the text travels in the
`items` field, never as generated pixels.

## Round-trip and approvals

- The upload of a photo for `reference:` leaves the machine: ask for consent for
  that file once, in the same message as the spend question (<Approvals>), before
  round A.
- Round A's three candidates, your pick and why are delivered with the pack, with
  the paths. Your pick is not the pack's acceptance and not more spend beyond the
  allowance asked at the start.
- Round B's allowance is the leaf's default unless the person's cap overrides it;
  preserve it across a revise the same way a metered tally survives a resume.
- A teammate's request for a pack: fill the form and run both rounds at once
  within the cap the request states as the person's approval, finishing the pack
  into the folder the request names. Without the cap (or the photo's consent),
  generate nothing: save the plan (the prompt, the allowance and the inputs) into
  that folder and say in the reply exactly what the asker must get approved, the
  number of calls and the estimated cost, or the photo and where it goes.
  `create-emoji`, `edit-emoji` and `analyze-emoji` are free and run in a
  teammate's turn.
