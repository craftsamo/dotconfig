# Reimagine brief

Read it in the intake step of `generate-reimagine`: it turns the person's brief into
the leaf's filled form and says what only the person decides. Never show the form to
the person. The kernel's `<Intake>` and `<Approvals>` apply; this holds what a
reimagined photo adds.

## What to settle

Identify the original photo, what must stay recognizable and what may change:
identity, pose, composition or context. Keep the original unchanged. Distinguish an
artistic direction from a request for factual restoration. A reaction pack is emoji
(see the [emoji brief](../../emoji/references/brief.md)) and a new reusable identity
is a mascot (see the [mascot brief](../../mascot/references/brief.md)). Settle
whether the transformation the person wants is one the leaf supports (the same
subject, pose and composition in a medium, or only the subject in the style's own
scene) instead of treating all edits as alike.

## References

Use [reference-research](../../references/reference-research.md) only if a comparison
helps choose the medium or the degree of change. Explain which traits of the example
are relevant rather than turning the entire found image into a model input.

## Acceptance

Compare the original with the result for the person's stated invariants and the
agreed degree of reinterpretation. A pleasing image that changes the protected
identity is not a successful result. Report uncertainty where the leaf's evidence
cannot establish preservation.

## Choosing and filling

### Allowance

`generate-reimagine` runs under the person's own cap; absent, the leaf's default
applies: 2 candidates per style + 1 corrective per style, every call counted,
failures included. Ask it once, before the first call, as the number of calls and
the estimated cost, and the answer is the grant. A smaller cap the person names is
never enlarged. A style whose both candidates failed gets its own
corrective, never one shared across styles.

### The photo as the edit input

`generate-reimagine` sends the supplied photo to the image backend as the edit input,
whatever it shows: a person, a pet, an object, a place. It is the edit input the
model receives, never incidental context, so the asset and upload consent applies to
every one of those subjects, not only a person. Ask for it once, in the same message
as the spend question, and tell the person plainly that the photo leaves the machine
for the backend; a path, "use this" or a chosen style alone is not consent, and an
omitted permission is unknown, not yes. Several styles on one photo are ONE form (`style: comic-book,
80s-anime`), not one per style: the leaf writes the identity lock once and every
style is judged against the same note. `keep` stays at its default unless the person
asked for a new scene ("put me in a 70s New York street" is `keep: identity`; "make
this photo a comic" is the default).

## Round-trip and approvals

- One form carries the photo path and every requested style exactly as filled. The
  photo is sent as the edit input (`image_url`), never as a reference, and several
  styles on one photo stay one run.
- Preserve `keep`, `background`, `aspect` and `size` across a revise. A `revise`
  points at the previous delivery directory so the leaf re-reads `subject.md`,
  `prompt.txt` and `manifest.json` and keeps the same identity lock; only the field
  the person actually changed differs, and a note about a drift becomes the
  corrective wording, never a fresh identity look unless the note says the lock
  itself was wrong. Another style on the same lock is a `revise` that spends its own
  allowance, asked once first.
- Show the person, per style, the photo-plus-candidates sheet and your recommended
  file, say which backend member received the photo and any member that refused it
  exactly as the leaf stated it; the person can ask for another candidate
  afterwards. The consent was given once, when the form was filled; it is not asked
  again for a revise of the same photo.
- A teammate's request for a reimagined photo: the photo is sent only when the request
  states the person's consent for that file, and generation runs within the cap it
  states as the person's approval, saving the results into the folder the request
  names. Otherwise no image is generated and the photo is not sent anywhere: save the
  plan (the identity lock, the prompt, the allowance and the photo's path) into that
  folder and say in the reply exactly what the asker must get approved, the number of
  calls and the estimated cost, and the photo and where it goes.
