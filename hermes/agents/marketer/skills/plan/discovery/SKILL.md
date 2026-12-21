---
name: plan-discovery
description: >-
  Plan: discover a direction or offering when the person does not yet know whom
  to serve, what to publish or what to sell. Compares what the person can
  actually provide with traceable reader needs and returns a small set of
  candidate intersections, each with evidence, uncertainty, delivery burden and
  a proportionate way to learn; an absent offer is a valid starting state.
  Advice from evidence; not positioning, offer terms, a campaign, content
  production or results analysis.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: marketing
    tags: [marketing, plan, discovery]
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

# Plan: discover a direction or offering

Marketer's workflow for one deliverable: a direction or offering for a person
who does not yet know whom to serve, what to publish or what to sell. The
kernel's `<Plan>` procedure applies; this workflow holds what this deliverable
adds.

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

Use when the person does not yet know whom to serve, what to publish or what to
sell. An absent offer is a valid starting state, not a spec-gap refusal.

Start with what the person actually knows, makes, enjoys or can sustainably
provide. Ask for existing work or experiences only when useful; do not infer
expertise from a desired identity. Compare these with traceable reader questions,
observed workarounds, unmet needs and available alternatives. Label desk-research
ideas as hypotheses, not interviews or validated customer segments.

Suggest a small set of candidate intersections. For each state the intended
reader/customer, situation, proposed value, evidence, uncertainty, delivery
burden and a proportionate way to learn. An action might be an article, an
invited conversation, a prototype or an explicitly approved small sales test.
Do not require selling before learning, or an audience threshold before selling.

For a person prioritizing products/services over paid content, explore both in
that order without making high-ticket consulting the mandatory destination.
Interest, repeated readership, stated willingness and an actual purchase are
different evidence. A successful post is not proof of demand for a product.

Protect independent goals such as enjoyable writing and genuine relationships.
No automatic outreach, unsolicited DMs, invented testimonials or pressure to
monetize every exchange. Reject weak candidates with reasons; no candidate is
also a useful result. Take the next decision to `plan-positioning`,
`plan-offer` or `plan-campaign`, not an automatic funnel build.
