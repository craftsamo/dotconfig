---
name: plan-channels
description: >-
  Plan: channel choices from the person's and readers' actual behavior, not a
  fixed funnel. Compares reach, depth of interaction, longevity, cost,
  workload, available observations, platform dependency and ways to reconnect
  with consenting readers, and recommends a manageable starting allocation and
  how to revisit it. Not a posting rule, cross-posting everywhere, a new
  account, copy or results analysis.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: marketing
    tags: [marketing, plan, channels]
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

# Plan: channel choices

Marketer's workflow for one deliverable: a channel choice, meaning where and
how to reach people. The kernel's `<Plan>` procedure applies; this workflow
holds what this deliverable adds.

Read shared [state](../../pipeline/references/state.md) for the strategy
record. For a named service, also require its technic: X `x-channel`, Substack
`substack-channel`, note `note-channel`, Zenn `zenn-channel`. X content, result
and conversation questions also require `x-ranking`. Also require
`strategy-check`. Load each with `skill_view(name="<name>")` unless its full
body is in the current context. If `skill_view` returns unchanged without the
earlier body, recover it with `read_file` on
`${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md`, following `next_offset`.
Instruction reads do not authorize browser work. Any actual browser page
follows [browsing](../../pipeline/references/browsing.md) and its lease.

Choose channels from the person's and the reader's actual behavior, not a fixed
SNS-to-newsletter funnel. One medium may serve several purposes; a channel used
for enjoyment or relationships need not justify itself through sales alone.

Compare reach to the relevant people, depth of interaction, discovery/longevity,
cost and workload, available observations, platform dependency and ways to
reconnect with consenting readers. Exportability is not unrestricted ownership
or permission to move subscriber data elsewhere. Verify actual capabilities and
terms when a choice depends on them; vendor policy and algorithm notes expire.
For X, the `x-ranking` technic carries the dated ranking
facts and how they constrain reach.

Read the relevant platform technic before promising delivery:
X `x-channel`, Substack `substack-channel`, note `note-channel`, Zenn `zenn-channel`.
Distinguish what Writer can produce from what the destination holds and what
Writer can actually save there: a note or Substack draft through its tool behind
Writer's card, an X or Zenn draft in Writer's own browser after the person's
exact consent. Other destinations need their own capability check before a plan
depends on them. YouTube is the one channel Marketer operates itself: read its
state and numbers with `google_youtube_read`, and bring a change on it to
`operate-youtube`, never into a plan as a step already allowed.

Recommend a manageable starting allocation and how to revisit it. No compulsory
daily posting, fixed promotional ratio, cross-posting everywhere or new account.
Coordinate existing accounts. The pieces of a channel plan are asked by
Marketer through `message_agent`: the words of a media adaptation from Writer,
new images, video or audio from the media agents, each as the request
`plan-campaign` describes, and only once the person has chosen the plan. Record
decisions and reasons in [state](../../pipeline/references/state.md).
