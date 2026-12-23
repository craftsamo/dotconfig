---
name: analyze-outcomes
description: >-
  Analyze: collect and interpret measured outcomes, then recommend the next
  decision from comparable evidence. Starts from the question and the named
  account, content and period, keeps measured zero, not measured, failed
  retrieval and non-comparable apart, reads a weak result through reach,
  relevance, trust, offer fit, friction and measurement failure, and ends in
  the few actions worth taking. Not artifact review, content creation or
  automatic changes.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: marketing
    tags: [marketing, analyze, outcomes]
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

# Analyze: collect and interpret outcomes

Marketer's workflow for one deliverable: collected and interpreted results with
a recommended next decision. The kernel's `<Analyze>` procedure applies; this
workflow holds what this deliverable adds.

Read shared [state](../../pipeline/references/state.md) for the strategy
record. For a named service, also require its technic: X `x-channel`, Substack
`substack-channel`, note `note-channel`, Zenn `zenn-channel`. X result analysis
and X conversation discovery also require `x-ranking`. Load each with
`skill_view(name="<name>")` unless its full body is in the current context. If
`skill_view` returns unchanged without the earlier body, recover it with
`read_file` on `${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md`, following
`next_offset`. Instruction reads do not authorize browser work. Any actual
browser page follows [browsing](../../pipeline/references/browsing.md).

Start with the question and the named account/content/period, not every metric
an interface exposes. Resolve permission to inspect authenticated information;
general marketing advice is not permission to read every account.
Prefer the tools, which need no browser; use
[browsing](../../pipeline/references/browsing.md) only for a public page no tool
reaches. A dashboard no tool reads (Zenn's, X's own analytics) comes from the
person: ask for the values, a screenshot or an export, with the account, the
period and when they were read, and record them as supplied by the person.
Analysis changes nothing on any service: do not change settings, export/sharing
permissions or start a recurring collector as part of reading results. A change
the numbers point to is the person's decision, and on the YouTube channel it is
the `operate-youtube` workflow, never a step of the reading.

Choose an available source: permitted public observation/search, an
authorized tool, or values, a screenshot or an export the person supplies.
Read the selected platform technic.

- X: `x_post_read` (`timeline` for the account the request names, or `view` for
  specific posts) and `x_user_read` (`view`). There is no stored history: counts
  are public at the read time, so record `read_at` and compare posts read at a
  similar age (small samples stay inconclusive); the `x-ranking` technic lists
  what public counts cannot show.
- note: the `note` tool's `stats` (state its period) and public reads.
- Substack: `substack_publication_read` `published` (per-post numbers) and
  `stats` (subscribers, open rate), recorded with the period they were read.
- YouTube, the channel you operate: `google_youtube_read` `analytics` (views,
  watch time, average view duration, subscribers gained/lost, by day, video,
  country, traffic source…) and `my_videos`; `account` names the label (one
  channel), required when several exist (pick from `google_account_read` `list`,
  the labels whose toolsets include `youtube`; when several do, `my_channel` on
  each tells which channel it is, and a request that names no channel is asked
  about, not guessed). Record the period, and note that the newest two or three
  days are not final and impressions/click-through rate are not exposed there.
  Other channels' public counts come from `videos` / `channels`, and their
  captions' text from `youtube(action="transcript")`; searches share a small
  daily budget (about 100 a day per Cloud project, shared with everything that
  uses it; `rate_limited` is a budget stop), so search only for a stated
  question.

Tool reads are paced and capped, and the budget is shared with the other agents
that read through the same tool: ask for what the question needs, never loop or
poll. If a dashboard or metric is unavailable, report that; do not silently
install a tool, buy access or fabricate clicks, unique readers, retention or
attribution from visible reactions.

For each observation retain source/locator, account/content identity, retrieval
time, period/time zone, metric definition, value/unit and relevant denominator.
Keep native counts separate from derived calculations. Distinguish:

- measured zero;
- not measured or not exposed by the service;
- retrieval failed;
- observed but not comparable with the requested period/definition.

Check identities and duplicates before aggregating. Do not add subscriber counts
across services and call them unique people. Email opens can be distorted by
privacy/proxy behavior; a click is not a purchase, and no visible reply is not
proof nobody read. Preserve these limits in the record.

When the question is why a result is weak, read it through the lenses of the
journey, as part of this same procedure and not a second one: reach (did the
right people see it), relevance (was it about their situation), trust (did they
have a reason to believe it), offer fit (does what is offered answer the need),
friction (what stood between interest and the next step) and measurement failure
(is the number itself broken or non-comparable). Name the lens the evidence
supports and the one it cannot reach; do not presume every poor result is a funnel
leak, and a relationship or learning goal has no mandatory sales funnel to leak
from.

Minimize personal data. Prefer counts and necessary redacted excerpts; do not
send private reader/customer records to Researcher or external analysis
services without scoped consent. Record in [state](../../pipeline/references/state.md).
Collection itself makes no success verdict.
