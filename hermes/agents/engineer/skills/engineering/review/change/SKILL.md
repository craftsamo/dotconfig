---
name: review-change
description: "Review change: findings on someone's change, from an OpenCode review run on a fresh session."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["review", "change", "engineering"]
---

<ReadBeforeWork>

Re-evaluate the workflow when the request, mode or deliverable changes, including within a turn.
Reuse full-body instructions only while present in the current context, not a past load or summary.
When the kernel or the commissioning technic body is missing, load:

```text
skill_view(name="engineer-pipeline")
skill_view(name="engineering-commissioning")
```

Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md` for the kernel and on `${HERMES_SKILL_DIR}/../../../technic/engineering-commissioning/SKILL.md` for the technic.
Recover this workflow and its own references from ${HERMES_SKILL_DIR} likewise.
Follow next_offset until the whole required document is available; do not invent alternate paths or ranges to evade dedup.
If the required instructions remain missing, stop the affected action and report it, never infer a pass.

</ReadBeforeWork>

# Review: change

Findings on someone's change, from an OpenCode `review` run on a fresh session.
Its case in the technic's "What goes to OpenCode" table: "Review of someone's
change". Every change review job also requires the `engineering-commissioning`
technic: load `skill_view(name="engineering-commissioning")` unless its full
body is in the current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/engineering-commissioning/SKILL.md`). It
holds what every engineering job shares; this workflow holds what a change
review adds.
