---
name: plan-positioning
description: "Plan positioning: whose situation matters, what they use instead and the value the user can actually provide, advised by Marketer and relayed with the user's actual answers. Not ready-to-publish copy, offer terms, channel choice or results analysis. Marketer advises; the user decides."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["plan", "positioning", "marketing"]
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

# Plan: positioning

Audience and direction advice: whose situation matters and why. Marketer
serves it through its `plan-positioning` workflow. Every positioning job also
requires the `marketing-commissioning` technic: load
`skill_view(name="marketing-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/marketing-commissioning/SKILL.md`). It
holds what every marketing job shares; this workflow holds what positioning
adds.

Route audience/identity/differentiation questions to Marketer's `plan-positioning`
workflow (`plan-discovery` when direction is unknown). Supply
actual context, evidence and personal non-goals. Do not invent a persona,
force a fixed niche or decide the strategy here. Use [the plan](../../../technic/marketing-commissioning/SKILL.md).
