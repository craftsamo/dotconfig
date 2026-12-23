---
name: x-channel
description: >-
  What a recommendation about X must know and how to read X: the difference
  between a Post, a thread and an Article, the automation rules against
  scripting the website, the x-tools reads and what their public counts cannot
  show. A Marketer workflow loads it when the work concerns X; never selected
  alone.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: technic
    tags: [marketing, platform, x]
---

# X: posts, threads and Articles

## What a recommendation must know

An ordinary Post, a thread and an X Article are different destinations with
different reach and length; do not treat an Article as an automatic substitute
for a post or assume long-post entitlements. Writer owns the text and hands it to
the person as a file; the person pastes and publishes it. Marketer only reads X,
with the x-tools, and never writes there. Ranking facts, review lenses and
discovery live in `x-ranking`.

The [automation rules](https://help.x.com/en/rules-and-policies/x-automation)
prohibit non-API automation such as scripting the website; per-post approval or
draft-only work is not a stated exception (reviewed 2026-09-10). So no plan
relies on drafts saved or posts made through a browser. Recheck material policy
changes rather than promising compliance.

## Reading

Use the x-tools read tools for X: `x_post_read` (`view` for public counts of up
to 50 posts, `timeline` for the account the request names, `conversation`,
`thread`, `search`, `quotes`, `mentions`), `x_user_read` (`view` for a profile),
`x_list_read`, `x_community_read`, `x_trend_read`, and `x_account_read`. Reads
try FxTwitter first and fall back to the reading account (paced and capped, the
budget shared with the other agents that read through x-tools); there is no
stored history of past counts, so record `read_at` with each observation. The
mechanics (methods, budgets, failures) live in `skill_view(name="x-tools:posts")`
(and `x-tools:users`, `x-tools:account`, `x-tools:lists`, `x-tools:communities`,
`x-tools:trends` as needed).
x.com is never read in the browser. The account's own analytics, which no tool
reads, come from the person: values, a screenshot or an export, with the account,
the period and when they were read, recorded as supplied by the person.

Published content is read-only for result collection. Record only metrics the
tools actually expose; likes and views do not establish unique readers, link
clicks or revenue attribution.

## Sources and status

Reviewed 2026-09-10 (automation rules) and 2026-11-01 (ranking, in
`x-ranking`). Recheck before a recommendation depends on them.
