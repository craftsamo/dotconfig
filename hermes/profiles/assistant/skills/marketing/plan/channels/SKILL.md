---
name: plan-channels
description: "Plan channels: where and how to reach people, advised by Marketer from the user's and readers' actual behavior and relayed with the user's actual answers. Not a posting rule, cross-posting everywhere, a new account, copy or results analysis. Marketer advises; the user decides."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["plan", "channels", "marketing"]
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

# Plan: channels

Channel advice: where and how to reach people. Marketer serves it through its
`plan-channels` workflow. Every channel job also requires the
`marketing-commissioning` technic: load `skill_view(name="marketing-commissioning")`
unless its full body is in the current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/marketing-commissioning/SKILL.md`). It
holds what every marketing job shares; this workflow holds what a channel
choice adds.

What to relay to Marketer and what not to impose is in
[offer/channels](../../../technic/marketing-commissioning/references/offer-channels.md),
which this workflow shares with `plan-offer`.
