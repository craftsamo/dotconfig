---
name: zenn-article
description: "Zenn article: settle, commission and accept the source draft with Writer, then hand it to the gated save on Zenn; publishing stays the user's. Not X Articles, note or blog articles."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["zenn", "article", "writing"]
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

# Zenn article

Writer type `article` (platform `zenn`) · QA `prose` · outline, piece or
whole small job.

Every Zenn article job also requires the `writer-commissioning` technic:
load `skill_view(name="writer-commissioning")` unless its full body is in
the current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/writer-commissioning/SKILL.md`). It
holds what every writing job shares; this workflow holds what a Zenn article
adds, in Plan and in Execute.

It also requires the `article-commissioning` technic: load
`skill_view(name="article-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/article-commissioning/SKILL.md`). It
holds what every article shares and interprets the first technic's decision
core by operation.

## Use

Zenn articles are the user's personal Articles on Zenn, such as technical
explainers, tutorials and comparisons. Brief them with `platform: zenn`:
Writer then applies its Zenn rules; it has no Zenn tool, so no check of the
platform is claimed. An analysis of a published Zenn article reads it as a
public page through the web tools, as `zenn-dev` says, and needs none of the
decisions below. X Articles are the `x-article` workflow, note articles
the `note-article` workflow and Substack posts the `substack-article`
workflow; a blog article has no Writer workflow, so the Assistant writes it
itself, following the section "When no Writer workflow serves the
deliverable" of `writer-commissioning`.

## Client decisions

Beyond what every article settles:

- **Kind.** A personal Article for the browser editor, so Writer adds no
  Zenn CLI frontmatter (a repository-managed source keeps its own). This
  route never saves a Scrap, a Book or GitHub-synchronized content. No
  Publication: an article affiliated with one can notify its members even
  unpublished, so it is the user's separate decision.
- **Type and topics.** Settled with the user, never invented, and no
  expertise or tags added to reach more readers.
- **Images.** Which images the article carries, each with its alt text and,
  where wanted, a caption kept apart from it; an update keeps the images and
  supported embeds the draft already holds, unless the agreed change covers
  them. Approving them is part of the save's consent. A required asset or
  construct the editor does not support goes back to the user, never
  silently removed.
- **Target.** A new draft, or a named existing draft. An update starts from
  that draft's current Markdown, which comes before consent from the user or
  from a read that opens no editor; without it the update waits. Writer's
  edit starts from that text.

## Acceptance

Beyond the article acceptance, Writer's report keeps the source's Markdown
syntax, its code-to-claim reasoning and anything actually run apart: a
fenced example is not a test, and no run output is invented. An edit leaves
protected code, links, image sources and metadata as they were unless the
scope includes them. A source-level check certifies neither execution nor a
rendered Zenn page; a draft's rendered page is seen only in `zenn-dev`'s
proof after the save.

## Hand off

When the user asked for the article as a draft on Zenn, saving the accepted
source is the `service-drafts` technic's gated work from its Consent step on, through
`skill_view(name="zenn-dev")`, into an unpublished personal Article of the
user's Zenn account; a request for the text alone saves nothing. Nothing is
published; the user publishes in the browser.
