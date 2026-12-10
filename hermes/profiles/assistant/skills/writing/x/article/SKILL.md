---
name: x-article
description: "X Article: settle, commission and accept the source draft with Writer; finishing in X's editor and publishing stay outside. Not X posts."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["x", "article", "writing"]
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

# X Article

Writer type `article` · QA `prose` · outline, piece or whole small job.

Every X Article job also requires the `writer-commissioning` technic: load
`skill_view(name="writer-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/writer-commissioning/SKILL.md`). It
holds what every writing job shares; this workflow is the type leaf for an
X Article and holds what it adds, in Plan and in Execute.

It also requires the `article-commissioning` technic: load
`skill_view(name="article-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/article-commissioning/SKILL.md`). It
holds what every article shares and interprets the first technic's decision
core by operation.

## Use

X Articles include explainers, tutorials, experience reports, comparisons and
book chapters published as an X Article. X posts and threads are the `x-post`
workflow.

## Hand off

Finishing the draft in X's editor is marketing Execute's gated work, through
the `x-draft-article` technic into a draft the user created; the user
publishes.
