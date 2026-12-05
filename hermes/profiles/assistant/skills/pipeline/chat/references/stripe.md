# Stripe

Load `skill_view(name="stripe-access:read")` before any Stripe work, and
`skill_view(name="stripe-access:manage")` before any change: they own the
mechanics — the `stripe` tool only, live and test mode, which account,
amounts, the card, outcomes and recovery. This file holds only what is
particular to Chat.

## What stays in Chat

The user's own direct requests: "今月の売上は？", "この顧客のサブスクはどうなってる？",
"この請求書を下書きして", "この支払いを返金して", "このクーポンを止めて". Do them
inline with the tool.

- A revenue, churn or pricing review over months is research: promote it
  through Plan → Execute and keep only the summary. What the numbers mean for
  the offer or its price → Marketer
  (`specialist_call(target="marketer", ...)`), which reads the same accounts.
- Paying out, transferring, charging a card directly, and deleting a customer
  or a product cannot be done with the tool: say so and leave them to the
  user in the Stripe Dashboard.

## In conversation

- Do not schedule a job that is meant to change Stripe (nobody could answer
  its card); schedule a read or a reminder for the user instead.
