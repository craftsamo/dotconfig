---
name: review-content
description: "Review content: Marketer's marketing findings on a content candidate, a draft or a published piece, on fit, claims, platform and legal triage. Advisory; its findings are advice, a defect goes back to its producer through you and a clean review is not acceptance. Not prose craft scoring, a rewrite or a save."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["review", "content", "marketing"]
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

# Review: content

Marketing findings on a content candidate, a draft or a published piece.
Marketer serves it through its `review-content` workflow. Every content review
job also requires the `marketing-commissioning` technic: load
`skill_view(name="marketing-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/marketing-commissioning/SKILL.md`). It
holds what every marketing job shares; this workflow holds what a content
review adds.

A review the user asks for on its own goes to Marketer's `review-content`
workflow with the actual artifact the user names (a candidate, which may not be
accepted yet, a saved draft or a published piece). Read its findings as
"Direction" in `marketing-commissioning` says: they are advice, a defect goes
back to its producer through you, and a clean review is not acceptance.

## In a campaign

**Marketing review (optional).** For a consequential piece, ask Marketer's
`review-content` workflow on the accepted package: fit, claims, platform and legal triage.
Read it as "Direction" in `marketing-commissioning` says. Its findings are advice; a defect goes
back to its producer through you, and a clean review is not acceptance.
