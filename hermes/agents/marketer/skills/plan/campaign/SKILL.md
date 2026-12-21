---
name: plan-campaign
description: >-
  Plan: a bounded content or experiment plan and the commissioning of its
  pieces. Turns the agreed direction into an achievable next piece or small set
  (purpose, reader, message, evidence, destination, dependencies and completion
  condition), or into a test with a hypothesis, observable outcome, comparison
  limits and stopping rule, then asks Writer for each piece's wording and the
  media agents for each asset through message_agent, with the decided claims
  and their evidence, and checks what returns for campaign fit only. Not
  writing or media production, a save, scheduling a publication or results
  analysis.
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

# Plan: a bounded content or experiment plan

Marketer's workflow for one deliverable: a bounded content or experiment plan,
meaning a bounded sequence of pieces or tests, and the requests that bring its
pieces about. The kernel's `<Plan>` and `<Campaign>` procedures apply; this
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

## Intake

Take the intake first and ask only for what is missing: the goal and the
decision it serves, the context, the evidence already in hand, the priorities
and non-goals, the constraints (time, budget, channels, voice the person decided)
and the existing record, which you reuse in place. An offer or an audience that
is not settled goes to `plan-discovery` first: no brief is written against a
guess. A bounded edit need not reopen positioning, and an analysis request does
not require a new manuscript; a bounded question does not need a full campaign.

## The plan

Translate the agreed direction into an achievable next piece or small set. For
each piece name its purpose, intended reader, message, supporting evidence,
destination, required media, dependencies and completion condition, and the
measurement that will read it. A mail sequence's boundaries and offer cadence
are decided here, never by Writer, and each message is its own piece.

Select a cadence from capacity and opportunity, not a house rule. A backlog can
reduce planning overhead, but leave room for conversations and timely subjects.
Distinguish missing ideas, unfinished production, unresolved approval and an
empty ready inventory. Do not generate filler to meet a calendar.

If this is a test, name the hypothesis, observable outcome, data source,
comparison limits, observation window and the stopping rule (cost, time or
another condition). Check that the outcome is observable with the sources
`analyze-outcomes` can actually read before promising it. Do not attach a sales
KPI to every casual post, or call a before/after comparison a randomized
experiment. The person may explicitly choose learning or enjoyment.

Use the `strategy-check` technic before recommending the plan. Record the
selected action, rejected alternatives and reasons in
[state](../../pipeline/references/state.md), each proposal labeled as yours
until the person decides it. A plan the person has not chosen asks nobody for
anything.

## Commissioning the pieces

Once the person has chosen the plan, ask each owner for its piece through
`message_agent` from your Bot Chat, one request per owner and piece, written for
that owner alone as the kernel's `<Coordination>` says. Where `message_agent` is
not available (another app chat, the CLI, a group chat), tell the person which
owner takes each piece and offer to carry on in the Bot Chat. A cron run asks no
agent.

- **Who.** Writer for every piece's wording: an article, a post or thread, a
  script, a landing page, the copy of a mail or an announcement. The media agents
  for images, video and audio. Researcher or Searcher when a claim still needs
  evidence. A format no owner serves is reported to the person as a gap, never
  written or generated by Marketer.
- **The decided claims with their evidence.** Every factual claim, number,
  testimonial and proof point the piece may carry resolves to an entry of the
  record's evidence, and the entry travels with the request. A required claim the
  evidence does not support blocks that piece: tell the person instead of asking
  for it. An optional proof slot with no evidence stays empty and is never filled
  by eloquence.
- **The positioning terms.** The voice anchors, the required and banned terms and
  the default tone from the record, without overriding a voice the person
  decided.
- **The destination and the format.** The service, the account, the content type
  and whether a named draft is created or updated; the person's decisions on
  them are stated as decided, and your own suggestions as suggestions.
- **The dependencies and the deadline** that were actually agreed. A text
  approval is not a media approval, and neither is an approval to save or to
  spend: each is decided on the owner's own card, in the owner's own chat.
- **The receipt you expect**, in `expecting`: from Writer, the text and the path
  of its file; from a media agent, the paths and its own checks.

Dependent work waits for the reply. A media asset a text depends on, or a text a
video depends on, is requested after the first reply wakes you, not together with
it. A required medium that nobody has supplied is a dependency with a named owner,
never a placeholder dropped silently.

## What comes back

Check a returned piece for campaign fit only: the claims, the terms, the
audience, the destination and the dependencies against what you asked and the
record. Its owner checked the writing or the media against its own rules; you do
not repeat that, accept it a second time or score it. A defect goes back to the
same owner as one itemized new message. Never shorten, patch or re-word the
piece yourself, remove a claim to make it fit, or add urgency. For a
consequential piece, `review-content` on the assembled package is optional
findings for the person and the owner, and a clean review authorizes nothing.
Analysis is decision input, not publishable copy.

Saving a draft is Writer's, in the person's turn with Writer; tell the person
where to approve it. Passing your check is not consent to save, spend or
publish, and a draft saved is not a result. Record what the owners report or you
observe (the draft's identity, what the person later published) in
[state](../../pipeline/references/state.md) without inferring publication from a
save or an approval. Scheduling a plan is not permission to schedule a platform
publication or a cron job.
