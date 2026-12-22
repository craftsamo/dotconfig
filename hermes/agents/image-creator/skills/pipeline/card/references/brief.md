# Card brief

Read it in the intake step of every card leaf (`create-card`, `generate-card`,
`edit-card`, `analyze-card`): it turns the person's brief into the leaf's filled form
and says what only the person decides. Never show the form to the person. The
kernel's `<Intake>` and `<Approvals>` apply; this holds what a card adds.

## What to settle

Identify the audience, placement, key message and reading priority. Carry exact
supplied copy, logos and protected content unchanged. Clarify whether ordered tiles
tell one continuous message or stand alone when that affects the outcome. Missing copy
is a writing dependency, not permission to invent claims: ask the person for it, or
for Writer's words when they want that (`<AskingAnother>`). Preserve the intended
destination without copying a platform-size catalog or choosing the rendering method
for the person. An information-led diagram is not automatically a card, and a retained
old text-card identity is not the default for new work and never a fallback after a
failed current card job.

For a revision, carry the existing editable source and the placement, typography and
identity that must survive. Arrange production yourself within the brief; do not turn
a template limitation into permission to shrink or move protected content, and do not
ask the person to write source code to keep an existing design. Your implementation
choice is not the person's scope change.

## References

Use [reference research](../../references/reference-research.md) to compare hierarchy,
legibility and image/copy balance when the direction is open. A local gap or crop
simulation is not evidence of a platform's actual presentation.

## Acceptance

Is the important message readable in the supplied use-size preview, with exact
wording and intended order? Are protected elements retained? Keep unverified
platform behavior explicit and posting separate from delivery. Compare the requested
design with the returned preview, not only technical PASS flags. If a protected
condition changed, preserve the finding and obtain the person's actual decision
rather than relabeling your workaround as their approval.

## Choosing and filling

### Allowance

`create-card`, `edit-card` and `analyze-card` are free: local typesetting of existing
art spends nothing, and a text-wrap defect never justifies buying new art.
`generate-card` is metered and has no default grant: its proposed 3 variants + 1
corrective is the total you propose across resumes, never a grant by itself. Paid
card generation asks the one spend question before any call: the number of calls and
the estimated cost, in the same message as the reference-upload consent and the
backend's aspect limitations; the person's answer is the budget. Never promise
unsupported panorama ratios and never spend extra silently per tile.

### One image subject, four leaves

Card is one image subject across OG, social, header, thumbnail and title images and
tiled panoramas. Fill the exact title, destination and style; `generate-card` adds
the art and any reference and omits the background, while `create-card` consumes an
approved local background. The card's words are exact copy rendered locally with
fonts, never by the image model. A custom style is literal direction, not permission
to select a nearby named look. Choose the template or an authored static layout
(`create-card`'s `layout_html` path) by the actual requirements, including for a named
look: centering, independent typography and additional copy regions need not fit the
template. You write the source; the person supplies intent, exact copy and
constraints, never HTML. Do not offer generation to satisfy a CSS-only style change
or relax a protected layout because the template cannot express it. A remaining
unsupported requirement is a finding for the person, not their approval to substitute.

For `x-pair`, explain that 7:8 is only an unverified candidate; take the person's
current recommendation or authorized read-only evidence before claiming any ratio is
verified. No posting and no account access for testing. For `x-carousel`, settle 3 or
4 tiles and portrait or square; `tile_titles` is an ordered set of per-tile headings,
not a global title repeated across crops. The main title, brand and meta stay on tile
1; explicit authored `copy_blocks` can add exact copy or repeat branding on other
tiles without changing those saved fields' meaning. Preview gaps are simulation
choices, never known platform UI. Other destinations use their reference's authoring
default, not an upload cap. Finished-card edits need an explicit fit and must-keep
content; an owned source spec rerenders at each destination. `analyze-card` takes
files as an ordered JSON array with `input_kind` single, tiles or panorama, never
squeezed into one image field, and needs only retained measurement and report text
when requested, never a corrected card.

## Round-trip and approvals

- Carry the literal form, the ordered `tile_titles` and files and all destination
  caveats. `generate-card` cannot spend from a generic default: the person's answer
  to the one spend question, quoted, releases it, and the `attempts.json` tally is
  preserved across resumes, failures included. Inspect the backend's aspect and
  reference-input preflight before asking. The upload of a reference (or a motif) to
  the backend needs the person's own consent for that file; a path alone is not
  consent.
- A failed template does not authorize a changed brief, extra generation or your
  decision being relabeled as the person's approval; the budget grant stays the only
  spend gate. Revisions preserve the supplied copy and placement and use the
  editable source as evidence.
- The task directory may exist, but each render bundle below it must be new: do not
  pre-create its exclusive output path. No new toolset or authenticated browser is
  needed to render a card.
- A teammate's request for a card: `create-card`, `edit-card` and `analyze-card` are
  free and run in that turn, with their bundles saved into the folder the request
  names. For `generate-card`, fill the form and generate within the cap the request
  states as the person's approval, saving the results into that folder. Without the
  cap (or the reference's consent), generate nothing: save the plan (the filled form,
  the art brief and the intended spec) into the folder and say in the reply exactly
  what the asker must get approved, the number of calls and the estimated cost, any
  reference upload and the backend limits.
