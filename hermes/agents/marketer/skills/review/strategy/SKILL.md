---
name: review-strategy
description: >-
  Review: findings on a strategy someone else wrote, checked with the
  strategy-check technic against the person's goal, evidence, constraints and
  commitments. Advisory; never a rewrite or a save, and not an independent
  external verdict.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: marketing
    tags: [marketing, review, strategy]
---

<ReadBeforeWork>

When executing this workflow as Marketer, on each user turn or completion and
before a mode, target, platform or scope-changing action, require the full
`marketer-pipeline` kernel and this workflow in the current context, and the
technics it names for the work at hand; reuse full-body instructions only while
present in the current context, never a past load, preload or summary. Before
work, including direct entry, load the kernel if its full body is missing:

```text
skill_view(name="marketer-pipeline")
```

The kernel's `<Plan>`, `<Review>`, `<Analyze>` or `<Operate>` procedure for this
workflow's mode is the procedure it specializes. Loading instructions does not
restart the job, reset approvals or expand a grant.

If skill_view returns unchanged while the earlier body is unavailable, use
read_file on `${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for the kernel,
`${HERMES_SKILL_DIR}/SKILL.md` for this workflow and
`${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md` for a technic. Follow
next_offset until the required body is complete. Do not evade dedup with
alternate paths or artificial ranges. If the body remains missing, stop the
affected action and report it.

</ReadBeforeWork>

# Review: a strategy someone else wrote

Marketer's workflow for one deliverable: findings on a strategy someone else
wrote. The kernel's `<Review>` procedure applies; this workflow holds what this
deliverable adds.

Read shared [state](../../pipeline/references/state.md) for the decisions and
evidence a review checks against. For a named service, also require its
technic: X `x-channel`, Substack `substack-channel`, note `note-channel`, Zenn
`zenn-channel`. X reviews also require `x-ranking`. Also require
`strategy-check`. Load each with `skill_view(name="<name>")` unless its full
body is in the current context. If `skill_view` returns unchanged without the
earlier body, recover it with `read_file` on
`${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md`, following `next_offset`.
Instruction reads do not authorize browser work. Any actual browser page
follows [browsing](../../pipeline/references/browsing.md) and its lease.

A strategy someone else wrote is checked with the `strategy-check` technic.
