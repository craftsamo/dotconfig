---
name: substack-article
description: "Substack article: settle, commission and accept a post's source with Writer, then hand it to the gated save as a Substack draft; releasing it stays the user's. Not Notes, X Articles, note, Zenn or blog articles."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["substack", "article", "writing"]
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

# Substack article

Writer type `article` (platform `substack`) · QA `prose` · outline, piece or
whole small job.

Every Substack article job also requires the `writer-commissioning` technic:
load `skill_view(name="writer-commissioning")` unless its full body is in
the current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/writer-commissioning/SKILL.md`). It
holds what every writing job shares; this workflow holds what a Substack
article adds, in Plan and in Execute.

It also requires the `article-commissioning` technic: load
`skill_view(name="article-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/article-commissioning/SKILL.md`). It
holds what every article shares and interprets the first technic's decision
core by operation.

## Use

Substack articles are posts for the user's own Substack publication. Brief
them with `platform: substack`: Writer then applies its Substack format
rules; it cannot run the save's conversion, so its format check is by
reading. A Note is not
this workflow. An analysis of a published post reads its text with the
Substack read tools and needs none of the decisions below. X Articles are
the `x-article` workflow, note articles the `note-article` workflow and Zenn
articles the `zenn-article` workflow; a blog article has no Writer
workflow, so the Assistant writes it itself, following the section "When no
Writer workflow serves the deliverable" of `writer-commissioning`.

## Client decisions

Beyond what every article settles:

- **Title and subtitle.** Fields of their own, settled with the text; a new
  draft needs a title.
- **Publication.** Which of the user's own publications, the primary one
  unless named, and which account when more than one is set up.
- **Images.** Which images the post carries, each standing alone: a local
  file under `~/Workspaces` or an `https://` address. A local image makes the
  save ask every time, and approving it is part of the save's consent.
- **Target.** A new draft, or a named existing draft that the read shows is
  neither published nor scheduled (those are out of scope). An update names
  the revision it read and gives only what changes. A new body starts from
  the draft's whole Markdown as read with `substack_draft_read` `view`, and
  Writer's edit starts from that text; a body the read clipped stays the
  user's in Substack's editor, though its title or subtitle alone can still
  change. A marked block goes only when the user approves removing it, and
  the brief names it for Writer.
- **Audience and release.** A new draft gets the default audience,
  everyone, as the save's card shows, and an update leaves the audience as
  it is: this job never sets it. Who can read the post, publishing,
  scheduling and email are the user's, in Chat or in Substack.

## Acceptance

Beyond the article acceptance, Writer's report carries what its Substack
sections ask by operation: for a written source, a format check made by
reading; for an edit, a whole body with every marker line as read, apart
from a block approved for removal; for an analysis, format findings only
where the question covers format.

The save is the first to run Substack's conversion: a refused construct,
named with its line, goes back to Writer, or gets a markup-only fix as
service drafts allow, never a wording change. A stale revision means
reading the draft again and asking anew; any other failure follows the
route's own failure rules. After the save, the fresh `view` is compared with
the accepted source, a local image as the uploaded image in its place; a
view clipped past 40,000 characters proves only what it shows, and the rest
is reported as unverified.

## Hand off

When the user asked for the post as a draft on Substack, saving the accepted
source is the `service-drafts` technic's gated work from its Consent step on, through
`skill_view(name="substack-tools:publishing")`, into an unpublished draft of
the user's publication; a request for the text alone saves nothing. Nothing
is published, scheduled or emailed; the user releases it.
