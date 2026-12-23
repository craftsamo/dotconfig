# Kit brief

Read it in the intake step of every kit leaf (`generate-kit`, `create-kit`,
`edit-kit`, `analyze-kit`, `source-kit`): it turns the person's brief into the leaf's
filled form and says what only the person decides. Never show the form to the
person. The kernel's `<Intake>` and `<Approvals>` apply; this holds what a kit adds.

## What to settle

Identify the receiving project, scene or interface and the actual items and states
needed. Preserve any supplied asset list, visual identity and consumer requirements;
never infer missing states from a generic game template. Distinguish new props or art
from exact interface geometry and from repackaging an existing set, and choose the
production method yourself. Ask the person about required handoff information only
when it is genuinely unknown. A kit is art for a game or an interface, not the
implementation of web components or a game system: that stays with its existing owner.

## References

Compare sets in their intended use, including how states remain related, through
[reference research](../../references/reference-research.md). Source or license
evidence and inspiration are different: a coherent screenshot is not permission to
extract its assets, nor proof that they meet the receiving project's contract.

## Acceptance

Are the agreed items and states present, identifiable and coherent? Do the previews
and evidence support the actual consumer's alignment and reuse needs? Do not claim
implementation success from delivered art, or accept missing states merely because
the individual pictures look good.

## Choosing and filling

### Allowance

`generate-kit` is metered. The default allowance is 3 style sheets, then 1 call per
item plus `ceil(items/4)` correctives, every attempt counted, failures included;
it is asked once, before the first call, as the number of calls and the estimated
cost, and the answer is the grant. A smaller cap the person names overrides it and
is never enlarged. More than 24 items is a count that one question names, never
taken from a default. `create-kit`, `edit-kit`,
`analyze-kit` and `source-kit` spend no image calls. Do not conflate call counts with
a verified currency quote.

### A kit is a list, not one image

`generate-kit` is TWO rounds in one spend, like the emoji and mascot leaves. First
fill `what_for`, `style`, `contents` and any explicit `items`, and write the expanded
item list and the design lock: they cost nothing and fix the call count the one spend
question names. Round A then draws one style sheet of representative props and UI per
candidate and you pick the best by your own check; round B follows at once on your
pick, the list, the design lock and the image-call allowance the person granted.
The sheets, the list and your pick are delivered with the assets, so the person can
ask for another pick afterwards (new spend, asked once). Normal, pressed, hover and
disabled each count as an item, never a free variant hidden in the count.

The listed categories are suggestions, not a closed world or a five-item cap.
Explicit `items` REPLACE the defaults. A described category needs agreed items and
canvases before the batch. World props use the chosen camera; UI faces the screen.
`size` in kit forms is an integer scale, not a single square imposed on every
category. A reference image may be uploaded to the image backend only on the person's
explicit consent for that file; a local path alone is not consent, and the consent is
asked once, in the same message as the spend question.

An AI-generated state pair can differ in silhouette even on the same anchor. When the
person needs exact interchangeable controls, offer `create-kit` for supported
flat-vector or pixel UI and explain its generic geometry rather than promising a
hand-painted reproduction. A PNG that fails the state check stays flagged, never a
production-ready kit by dropping its failed status. `source-kit` is stock retrieval
with the pack's own look and license, not a route to redesign it; a search's
best candidate is your pick, delivered with the others listed. `edit-kit` cuts out, fits, palette-maps or packs
an existing set, and `analyze-kit` returns findings only: a missing expectation is a
GAP, never an invented PASS.

## Round-trip and approvals

- Round A returns style sheets and your pick; the expanded item list was written
  before it. Round B follows at once within the one grant, with `intent: revise <dir>`
  and `anchor:` carrying your pick, the list and the design lock unchanged. Round A
  and round B both call `image_generate` and spend against the one grant.
- An item the person adds or removes after delivery changes the call count: it is
  new spend, asked once, not a silent batch against the old total. More than 24 items
  always names its count in the spend question before round A.
- Failed attempts count; a resume never restores them. A PNG that fails the state
  check stays flagged in the manifest, and a second `generate-kit` attempt at the same
  silhouette match is not the answer: offer `create-kit` for exact geometry instead.
- A teammate's request for a kit: `create-kit`, `edit-kit`, `analyze-kit` and
  `source-kit` are free and run in that turn, with their results saved into the
  folder the request names (a `source-kit` search takes its best candidate and lists
  the others in the reply). For `generate-kit`, fill the form, write `items.json` and
  `design-lock.md` into the folder the request names, then generate both rounds at
  once within the cap the request states as the person's approval. Without the cap
  (or the reference's consent), generate nothing and say in the reply exactly what the
  asker must get approved: the number of calls and the estimated cost, and the
  reference upload if any.
