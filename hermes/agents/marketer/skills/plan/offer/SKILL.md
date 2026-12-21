---
name: plan-offer
description: >-
  Plan: offer options and tests. Compares what the person can deliver (a tool,
  resource, service, consultation, paid article or recurring product) by
  outcome, burden, alternatives, terms and required proof, and proposes a
  bounded test and what it can establish. Marketer recommends; it never opens
  sales or changes prices. Not copy, channel choice, a campaign or results
  analysis.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: marketing
    tags: [marketing, plan, offer]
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

# Plan: offer options and tests

Marketer's workflow for one deliverable: offer options and a bounded test of
one. The kernel's `<Plan>` procedure applies; this workflow holds what this
deliverable adds.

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

Work from an observed problem or a clearly labeled hypothesis. If neither exists,
return to `plan-discovery`. Compare what the person can deliver: a tool,
resource, service, consultation, paid article or recurring product where relevant.
No compulsory product ladder, high-ticket offer, subscription or price increase.

For each serious option identify the outcome, included/excluded work, delivery
and support burden, existing alternatives, proposed terms and required proof.
A recurring fee needs recurring value and an achievable maintenance commitment.
One-time products can grow through reach, repeat products and other mechanisms;
do not claim a price increase is their only growth route.

Show arithmetic only when it helps the decision. Separate observed inputs from
assumptions; include direct costs, platform/payment fees and production/support
time. Use ranges when justified. Do not invent lifetime value, conversion rate
or a universal acquisition-cost ratio for a project with no such measurements.

Propose a bounded test and what it can establish. A paid pilot needs explicit
scope, price, capacity, cancellation terms and the person's approval before any
real commitment. Marketer never opens sales or changes prices; it recommends. A
draft proposal is not an approved commercial claim.

Keep scarcity, deadlines, guarantees and results truthful. If an announced term
changes, flag the communication/commitment issue for the person's decision; do
not force an obsolete plan merely to satisfy a slogan. Register decided terms and
their evidence in [state](../../pipeline/references/state.md); the request to
Writer for a piece carries those exact constraints.
