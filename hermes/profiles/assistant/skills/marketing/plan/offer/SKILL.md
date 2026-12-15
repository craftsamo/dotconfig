---
name: plan-offer
description: "Plan offer: offer options and a bounded test, advised by Marketer and relayed with the user's actual answers. Marketer recommends; it never opens sales or changes prices, and the user decides terms. Not copy, channel choice, a campaign or results analysis."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["plan", "offer", "marketing"]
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

# Plan: offer

Offer advice: options and tests of what to provide. Marketer serves it
through its `plan-offer` workflow. Every offer job also requires the
`marketing-commissioning` technic: load `skill_view(name="marketing-commissioning")`
unless its full body is in the current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/marketing-commissioning/SKILL.md`). It
holds what every marketing job shares; this workflow holds what an offer adds.

What to relay to Marketer and what not to impose is in
[offer/channels](../../../technic/marketing-commissioning/references/offer-channels.md),
which this workflow shares with `plan-channels`.
