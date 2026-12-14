---
name: commission-card
description: "Commission card: a message-bearing image, header, thumbnail or ordered card set, by image-creator's card leaves."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["commission", "card", "creative"]
---

<ReadBeforeWork>

Re-evaluate the workflow when the request, mode or deliverable changes, including within a turn.
Reuse full-body instructions only while present in the current context, not a past load or summary.
When the kernel body is missing, load:

```text
skill_view(name="assistant-pipeline")
```

These dependencies also apply to direct entry. Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md`.
Recover this workflow and its own references from ${HERMES_SKILL_DIR} likewise.
Follow next_offset until the whole required document is available; do not invent alternate paths or ranges to evade dedup.
If the required instructions remain missing, stop the affected action and report it, never infer a pass.

</ReadBeforeWork>

# Commission — image-creator: card

Card - a message in an image. Read
[commissioning](../../../technic/creative-commissioning/SKILL.md) first: every
creative job requires the `creative-commissioning` technic, loaded with
`skill_view(name="creative-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/creative-commissioning/SKILL.md`). It holds
what every creative job shares; this workflow holds what a card adds: its Client
guide for the technic's Plan (Use, Client decisions, References, Acceptance) and
its commissioning for the technic's Execute (Leaves, Choosing and filling,
Transport, Round-trip and approvals).

## Use

A message-bearing image, header, thumbnail or ordered card set. An
information-led diagram is not automatically a card; the hands resolve the
production boundary. A retained old text-card identity is not the default
for new work and never a fallback after a failed current Card job.

## Client decisions

Identify the audience, placement, key message and reading priority. Carry
exact supplied copy, logos and protected content unchanged. Clarify whether
ordered tiles tell one continuous message or stand alone when that affects
the outcome. Missing copy is a writing dependency, not permission to invent
claims. Preserve the intended destination without copying a platform-size
catalog or choosing the hands' rendering method.

For a revision, carry the existing editable source and the placement, typography
and identity that must survive. Let the hands arrange production within granted
discretion; do not turn a template limitation into permission to shrink or move
protected content. Your implementation choice is not the user's scope change.
Do not ask the user to write source code to retain an existing design.

## References

Use [reference research](../../../technic/creative-commissioning/references/reference-research.md) to compare hierarchy,
legibility and image/copy balance when direction is open. A local gap/crop
simulation is not evidence of a platform's actual presentation.

## Acceptance

Is the important message readable in the supplied use-size preview, with
exact wording and intended order? Are protected elements retained? Keep
unverified platform behavior explicit and posting separate from delivery.
Compare the requested design with the returned preview, not only technical PASS
flags. If a protected condition changed, preserve the finding and obtain the
user's actual decision rather than relabeling your workaround as their approval.

## Leaves

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| exact-copy OG/social/header/thumbnail/hero/title card from supplied text/assets | `create-card` | free; named templates or task-authored static HTML/CSS, independent typography and exact copy blocks; ordered panorama tiles; authored work uses resident |
| the same card with a generated text-free background | `generate-card` | proposed 3 variants + 1 corrective across resumes; explicit current-conversation user budget approval before paid calls; backend aspect preflight |
| an existing finished card fitted with cover/contain/pad/focus, optional text band | `edit-card` | free; reject destructive protected-content crops; own editable source rerenders create-card |
| measured and visual findings on a single card, ordered tiles or a panorama | `analyze-card` | free; files array + input_kind, no corrected media; platform crops remain unverified |

## Choosing and filling

Card is one image subject across OG, social/header/thumbnail/title and tiled
panoramas. Read create/generate/edit/analyze-card. Fill exact
title/destination/style; generate adds art/reference and omits background,
create consumes approved local background. Custom style is literal direction,
not permission to select a nearby named look. ImageCreator can use the
existing template or author a static layout through create-card's
`layout_html` path. Centering, independent typography and additional copy
regions need not fit the template. Let the hands author the source; the user
supplies intent, exact copy and constraints, not HTML. Do not offer generation
to satisfy a CSS-only style change or relax a protected layout because the
template cannot express it. A remaining unsupported requirement is a finding,
not user approval to substitute. Your implementation choice is not the user's
scope change.

For x-pair explain that 7:8 is only an unverified candidate; obtain the user's
current recommendation or authorized read-only evidence before claiming any
ratio is verified. No posting or account access for testing. For x-carousel
settle 3/4 tiles and portrait/square; tile_titles is an ordered set of
per-tile headings, not a global title repeated across crops. The main
title/brand/meta stay on tile 1; explicit authored copy_blocks can add exact
copy or repeat branding on other tiles without changing those saved fields'
meaning. Preview gaps are simulation choices, never known platform UI.
Other destinations use their reference's authoring default, not an upload cap.
Finished-card edits need explicit fit and must-keep content; own source specs
rerender at each destination. Analyze accepts files as an ordered JSON array
and input_kind single/tiles/panorama, never squeezes them into an image field.

Generate-card's 3 variants + 1 corrective is a proposed total across resumes.
Unlike a metered leaf's documented default allowance, paid Card generation
always needs explicit user budget approval in this work conversation before
any call. Ask in the same round as reference-upload consent and backend aspect
limitations; never promise unsupported panorama ratios or silently spend extra
per tile.

## Transport

| Leaf | Transport |
| --- | --- |
| image-creator's generate-card, authored-layout/custom-style Card or multi-tile Card | `kind="work"`; explicit budget/creative questions or multiple local renders/looks need the same persistent conversation |

`create-card`, `edit-card` and `analyze-card` are free, bounded one-reply
leaves: use the generic `inquiry` row in [commissioning](../../../technic/creative-commissioning/SKILL.md)
instead, but only for a simple, single-tile, named-style template case. An
authored-layout, custom-style or multi-tile request on any of these leaves
still takes the `kind="work"` row above, the same as generate-card.

## Round-trip and approvals

Card uses create/generate/edit/analyze-card. Pass the literal form, ordered
tile_titles/files and all destination caveats. Generate-card cannot spend from
a generic default: relay explicit current-work user approval and preserve its
attempts.json tally across resumes, including failures. Inspect backend
aspect/ref-input preflight before release. Local typesetting of existing art
is free; do not buy new art for a text-wrap defect. Let ImageCreator choose
template versus authored source by actual requirements, including for a named
look. Revisions preserve approved copy/placement and use the editable source
as evidence. A failed template does not authorize a changed brief, extra
generation or your decision being relabeled as the user's approval. Existing
proposal/preview and budget gates remain. The task directory may exist, but
each render bundle below it must be new; do not pre-create its exclusive
output path. Analyze needs only retained measurement/report text when
requested, never a corrected card. No new profile/toolset or authenticated
browser is needed to render a card.
