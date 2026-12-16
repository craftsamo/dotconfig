---
name: review-strategy
description: "Review strategy: Marketer's findings on a strategy someone else wrote, checked against the user's goal, evidence, constraints and commitments. Advisory; never acceptance, a rewrite or a save, and not an independent external verdict. Marketer advises; the user decides."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["review", "strategy", "marketing"]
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

# Review: strategy

Findings on a strategy someone else wrote. Marketer serves it through its
`review-strategy` workflow. Every strategy review job also requires the
`marketing-commissioning` technic: load `skill_view(name="marketing-commissioning")`
unless its full body is in the current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/marketing-commissioning/SKILL.md`). It
holds what every marketing job shares.
