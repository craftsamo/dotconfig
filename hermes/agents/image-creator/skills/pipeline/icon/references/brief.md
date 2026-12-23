# Icon brief

Read it in the intake step of every icon leaf (`create-icon`, `generate-icon`,
`edit-icon`, `source-icon`, `analyze-icon`): it turns the person's brief into the
leaf's filled form and says what only the person decides. Never show the form to
the person. The kernel's `<Intake>` and `<Approvals>` apply; this holds what an
icon adds.

## What to settle

Establish what the viewer should recognize and where the symbol will appear. Reuse
known placement and background context and any first-party mark.
Distinguish a requested new identity from a fit or revision of the existing one;
preserve protected shapes or associations. A full character identity is a mascot
(see the [mascot brief](../../mascot/references/brief.md)); an official
third-party mark is sourced, not redesigned without authority. Ask what is open,
not which production format or tool the person wants unless they explicitly care.

## References

If recognition or tone is unclear, compare icons in similar real placements, not
only enlarged artwork: [reference-research](../../references/reference-research.md).
Separate inspiration from permission to reuse a library asset or a brand mark.

## Acceptance

Does the supplied use-size preview identify the intended thing without confusion
with neighboring symbols? Were required identity and destination needs preserved?
Judge by the leaf's fit and provenance evidence rather than inventing platform
compatibility from a large preview. Keep your recommendation of a variant apart
from the person's acceptance of the finished set.

## Choosing and filling

### Allowance

A metered leaf runs under the person's own cap; absent, the leaf's default applies:
for `generate-icon`, 4 variants + 1 corrective, every call counted, failures
included; ask it once, before the first call, as the number of calls and the
estimated cost, and the answer is the grant. A smaller cap the person names is
never enlarged. `source-icon`,
`create-icon`, `edit-icon` and `analyze-icon` spend nothing.

### Official third-party marks

Another company's logo is sourced, never drawn or generated: `source-icon` with
`official: yes`. The person's OWN brand is not this path: their mark is their
file, and a set from it is `create-icon` from their SVG. Settle the `vendor`, the
`variant` (glyph, lockup or wordmark) and the destination background (`backdrop`:
light or dark). When no official mark is distributed, report it with the evidence;
a text wordmark instead is the person's call and a card / typography job, never a
lookalike. The vendor's trademark and usage terms travel with the delivery to the
person.

A published emoji glyph is `source-icon` too (`icon: twemoji:rocket`, `size:
128`); there is no source-emoji leaf on purpose.

### An icon set is two forms

"An icon set for the new bot" is two forms: `generate-icon` (the mark), then
`create-icon` from an SVG, which `generate-icon` does not produce, so say so and
offer `edit-icon` sizes instead. Decompose into leaves, order them by what feeds
what, and note the dependency ("form 2's `source` = form 1's recommended
variant"). Fill form 1 completely now; fill a dependent form only when its input
exists. Two independent forms (a light and a dark icon) can run one after the
other in the same job. Do not invent structure beyond the leaves: no menus,
presets, or Styles above the form; a request that needs a leaf that does not exist
is `no skill fits`, said plainly to the person.

## Round-trip and approvals

- `generate-icon` is metered and one round: deliver the variants, the sheet and
  your recommendation with why. The person can ask for another variant afterwards;
  that is not more spend by itself and not the acceptance of the set.
- On a `revise`, pass the previous delivery's absolute path so the leaf re-reads
  its `prompt.txt` and keeps the same `<bg>` and finish options; only the field
  the person actually asked to change differs, and a changed look is the person's
  request, never a generation against stale words.
- `generate-icon` does not produce an SVG: when a dependent `create-icon` form
  needs one, that gap is its own finding for the person, never a request to the
  leaf for a file it cannot make.
- A reference image for generation leaves the machine when the backend takes it:
  ask for consent for that file once, in the same message as the spend question.
- A teammate's request for a generated icon: fill the form and generate within the
  cap the request states as the person's approval, saving the variants into the
  folder the request names. Without the cap (or the reference's consent), generate
  nothing: save the plan (the prompt, the allowance and the inputs) into that folder
  and say in the reply exactly what the asker must get approved, the number of calls
  and the estimated cost. `create-icon`, `source-icon`, `edit-icon` and
  `analyze-icon` are free and run in a teammate's turn.
