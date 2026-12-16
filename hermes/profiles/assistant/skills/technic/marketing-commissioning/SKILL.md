---
name: marketing-commissioning
description: "Consulting Marketer and reading its answers, the boundaries of a marketing job and the record. Use when commissioning marketing work: asking Marketer for strategy, review or result analysis, turning its briefs into released units, accepting them yourself and handing the approved package to a service draft. Marketer advises and the user decides; what the deliverable adds stays with the workflow that loads it, and saving the draft is the service-drafts technic."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [marketing, marketer, strategy, commissioning, record]
    category: technic
---

# Commissioning marketing

What every marketing job shares, whatever its deliverable: how you consult
Marketer and read its answers, the boundaries of the job and the record. The
workflow that loaded this technic mirrors the Marketer workflow that serves the
deliverable and adds what that deliverable needs. A marketing request whose
deliverable is not settled yet starts from "Plan" below. Saving a service draft
is the `service-drafts` technic. Read only applicable detail references below.

## Plan

Marketer is the strategy advisor: reader/offer discovery, positioning, channels,
campaigns, review findings and outcome interpretation, with its private
strategy record. You own the execution plan: which Writer and hands units to
release, the text you write yourself where no Writer workflow serves it,
their acceptance and the service-side draft. The user owns
commitments, approvals and publication. Do not build a parallel strategy;
do not hand Marketer execution either.

Ask Marketer when direction, audience, offer, channel, timing or the reading
of results matters: `specialist_call(target="marketer", kind="inquiry")` for a
bounded question, `kind="work"` for a multi-turn strategy conversation or
anything that needs its browser. Give it the goal, current context and
evidence, priorities, constraints and the existing private record location
when known. A product or settled positioning need not exist. Relay its
questions and the user's actual answers; its proposals are hypotheses until
the user decides. Marketer returns briefs, not started work.

The workflows and references below remain pointers to Marketer's advice, not
competing plans: [positioning](../../marketing/plan/positioning/SKILL.md),
[offer/channels](references/offer-channels.md), [funnel](references/funnel.md),
[campaign](../../marketing/plan/campaign/SKILL.md), [state](references/marketing-state.md).
Marketer writes its strategy record; relay user answers without turning
hypotheses into decisions.

Marketing remains resident-only. Follow "Execute" below; the job's acceptance is in the workflow that owns the deliverable.

## Execute

You run marketing work; Marketer advises. Keep one Marketer conversation per
job for strategy questions and reviews (`kind="inquiry"` for a bounded
question, `kind="work"` when it needs several turns or its browser), and pass
it the same goal, constraints and record location each time. Marketer starts
no Writer, Creator or service work; its briefs are inputs you release. You
execute this work, so its acceptance is your own, not a client check of
someone else's save; the kernel's `<QualityAssurance>` floor applies at every
step.

**Direction.** Unknown strategy goes to Marketer's Plan, not a spec-gap
loop. Relay its material questions and the user's actual answers; do not
choose commercial commitments for the user. Read Marketer's actual answer,
a strategy here or a review in `review-content`, and keep evidence, hypotheses,
unknowns and user decisions apart. A product need not already exist.
Approval of a proposal does not prove demand, and authorizes no paid
production or remote upload.

No Publish/P1 grant, publishing, scheduling, sending/test-send or sharing-link
generation belongs to a marketing job, even where a tool could do it;
"Boundaries" in [service drafts](../service-drafts/references/publish-ops.md) has the whole list. The user publishes; what
Chat's "A Substack release" does on a separate request is never a step
here. An outcome you do not know is handled as "Uncertainty and incidents"
there says. Results questions go to Marketer's
`analyze-outcomes` workflow ([analysis handoff](../../marketing/analyze/outcomes/SKILL.md)).
