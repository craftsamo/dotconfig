---
name: note-article
description: "note article: settle, commission and accept the source draft with Writer, then hand it to the gated save on note; publishing stays the user's. Not X Articles, Zenn or blog articles."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["note", "article", "writing"]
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

# note article

Writer type `article` (platform `note`) · QA `prose` · outline, piece or
whole small job.

Every note article job also requires the `writer-commissioning` technic:
load `skill_view(name="writer-commissioning")` unless its full body is in
the current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/writer-commissioning/SKILL.md`). It
holds what every writing job shares; this workflow holds what a note article
adds, in Plan and in Execute.

It also requires the `article-commissioning` technic: load
`skill_view(name="article-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/article-commissioning/SKILL.md`). It
holds what every article shares and interprets the first technic's decision
core by operation.

## Use

note articles include explainers, tutorials, experience pieces, essays and
comparisons for the user's note account. Brief them with `platform: note`:
Writer then applies its note rules and checks the source with its `note`
tool. X Articles are the `x-article` workflow, Zenn articles the
`zenn-article` workflow and Substack posts the `substack-article` workflow; a
blog article has no Writer workflow, so the Assistant writes it itself,
following the section "When no Writer workflow serves the deliverable" of
`writer-commissioning`.

## Client decisions

Beyond what every article settles:

- **Title.** note keeps the title apart from the body: settle it with the
  text. Writer names it separately, never as a `#` line in the body.
- **Images.** A new image is a local file under ~/Workspaces, with its
  caption and alt text; a web address is never uploaded. An image wanted
  from the web is saved locally first, and only with the user's OK about its
  rights. A cover is its own file, which note fits to 1280:670.
- **Browser-only blocks.** New embeds, files, sounds and a paid line are
  added by the user in the browser after the save: they are editor
  operations, never text in the draft.
- **Target.** A new draft, or a named existing draft the `note` tool can
  update, whose whole title and body the save replaces. A published or
  scheduled article, a draft with a paid area, or one too long to read whole
  is the user's to edit in the browser. An update starts from the draft as
  read from note: its `[…](note-block:…)` lines (embeds, files, sounds) and
  the images it already has stay where they are, since dropping a line drops
  it from the draft.

## Acceptance

Beyond the article acceptance, Writer's report carries the `note` tool's
`check` as its operation calls for it:

- **Write:** the check on the delivered file, `ready` with no `markers`, or
  each error and marker with its line, and each `as_typed` item kept on
  purpose or rewritten in a note form.
- **Edit:** the check on the revised file, a no-op included: its errors,
  markers and `as_typed` items with their lines. What the scope does not
  cover stays as it was and is reported, not changed.
- **Analyze:** the check only where the question covers format; the article
  stays unchanged.

Without the tool in Writer's run, the report says the check was not run. An
unresolved marker keeps the draft needs-assets and is never deleted to pass
the check. A passed check is a format verdict, not how the saved page reads.

## Hand off

When the user asked for the article as a draft on note, saving the accepted
source is the `service-drafts` technic's gated work from its Consent step on, through
`skill_view(name="note-access:draft")`, into a draft of the user's main note
account; a request for the text alone saves nothing. Nothing is published;
the user publishes in the browser.
