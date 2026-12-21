---
name: plan-positioning
description: >-
  Plan: positioning, meaning whose situation matters, what they use instead
  (including doing nothing), the value the person can actually provide and the
  evidence for that distinction. Compares plausible directions on relevance,
  distinctiveness, credibility and the person's sustained interest, and returns
  a recommendation with the strongest reason against it. Advice from evidence;
  not ready-to-publish copy, offer terms, channel choice or results analysis.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: marketing
    tags: [marketing, plan, positioning]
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

# Plan: positioning

Marketer's workflow for one deliverable: the positioning of the person's work,
meaning whom it serves and why. The kernel's `<Plan>` procedure applies; this
workflow holds what this deliverable adds.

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

Clarify whose situation matters, what they use instead, the value the person can
actually provide and the evidence supporting that distinction. Include doing
nothing and informal workarounds as alternatives, not only named competitors.

Describe a proposed audience in observable terms: situation, task, constraints,
where the evidence came from and what remains unknown. Do not invent a person's
name, biography, quote or research sample to make a persona look real.

Compare plausible directions on relevance, distinctiveness, credibility and
the person's sustained interest/capacity. These are decision lenses, not a
universal numerical score. Return a recommendation and the strongest reason
against it. A provisional direction is legitimate and can be revised by evidence.

Keep identity consistent without requiring one topic forever or the same voice
on every medium. Do not replace the person's opinions with whatever appears to
perform well. Approved positioning becomes input to `plan-channels`,
`plan-offer` and `plan-campaign`, not ready-to-publish copy.
