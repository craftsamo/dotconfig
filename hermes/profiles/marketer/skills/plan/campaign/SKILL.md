---
name: plan-campaign
description: >-
  Plan: a bounded content or experiment plan. Turns the agreed direction into
  an achievable next piece or small set (purpose, reader, message, evidence,
  destination, media and completion condition) handed to the client as briefs
  to commission from Writer or Creator, or into a test with a hypothesis,
  observable outcome, comparison limits and stopping condition. Not content
  production, scheduling a publication or results analysis.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: marketing
    tags: [marketing, plan, campaign]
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

The kernel's `<Plan>`, `<Review>` or `<Analyze>` procedure for this workflow's
mode is the procedure it specializes. Loading instructions does not restart the
job, reset approvals or expand a grant.

If skill_view returns unchanged while the earlier body is unavailable, use
read_file on `${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for the kernel,
`${HERMES_SKILL_DIR}/SKILL.md` for this workflow and
`${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md` for a technic. Follow
next_offset until the required body is complete. Do not evade dedup with
alternate paths or artificial ranges. If the body remains missing, stop the
affected action and report it.

</ReadBeforeWork>

# Plan: a bounded content or experiment plan

Marketer's workflow for one deliverable: a bounded content or experiment plan,
meaning a bounded sequence of pieces or tests. The kernel's `<Plan>` procedure
applies; this workflow holds what this deliverable adds.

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

Translate the agreed direction into an achievable next piece or small set.
Identify its purpose, intended reader, message, supporting evidence, destination,
required media, dependencies and completion condition. A bounded edit need not
reopen positioning; an analysis request does not require a new manuscript.

Select a cadence from capacity and opportunity, not a house rule. A backlog can
reduce planning overhead, but leave room for conversations and timely subjects.
Distinguish missing ideas, unfinished production, unresolved approval and an
empty ready inventory. Do not generate filler to meet a calendar.

Hand each piece to the client as a brief it can commission from Writer or
Creator: subject, purpose, reader, protected decisions and claims with their
evidence, inputs, destination, expected artifact and deadline if actually
agreed. The client releases and accepts the work; dependencies have their own
permissions and budgets. A text approval is not media-generation approval or
service-upload consent.

If this is a test, name the hypothesis, observable outcome, data source,
comparison limits, observation window and cost/time or other stopping condition.
Check that the outcome is observable with the sources the analysis can
actually read before promising it. Do not
attach a sales KPI to every casual post, or call a before/after comparison a
randomized experiment. The client may explicitly choose learning or enjoyment.

Use the `strategy-check` technic before recommending it. Record the
selected action, rejected alternatives and reasons in [state](../../pipeline/references/state.md).
Scheduling a plan is not permission to schedule a platform publication or cron.
