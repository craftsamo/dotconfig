# The strategy record and what to keep

This file defines records; never store actual task, account or reader data in this
skill or either config repository. A one-off question can remain in the
conversation. Do not scan unrelated workspaces or manufacture an existing fact
ledger.

## Where the record lives

A strategy job keeps its files in its Group's `.agent/<YYYYMMDD>-<job>/` under
Workspaces, or in `~/Workspaces/.agent/` when no single Group owns the work. Before
opening a job, list the Group's `.agent/` for a record of the same work and continue
it in place: one job, one record, never a second. Existing projects may already have
positioning.md, offers.md, channels.md, facts.md, non-goals.md, decisions.md, kpi.md
and experiments.md. Reuse those in place; no schema conversion or eight-empty-file
ceremony is required. A small job can keep the necessary sections in one file. Write
only inside that record location, and never overwrite source material: a revision is
a new file beside the one it revises.

Everything under a `.agent/` directory is a draft, never canon. Promotion into canon
(the Group's `docs/`) is the Assistant's: when the person approves a strategy for it,
ask the Assistant with `message_agent`, and never move or delete a draft yourself.

You maintain the strategy record; the person decides commitments. Writer keeps its
own save receipts for the drafts it saves, and each media agent keeps its own
records of what it made.

## What to retain

- Goal, priorities and non-goals; the person's actual decisions and their scope and
  date.
- Evidence: assertion, source or locator, date, scope, uncertainty and relevance.
  Separate observed facts, reported statements, interpretations and hypotheses.
  Recheck facts when prices, products, policies or source conditions change.
- Proposals and experiments: hypothesis, action, constraints, observations,
  decision and reasons. Record unknowns explicitly and retain rejected options.
- The briefs you sent to Writer and the media agents (the decided claims with their
  evidence, the terms, destination and format), the artifacts that came back (text
  and file path, paths and the owner's own checks) and the verified draft or channel
  state: a draft Writer saved is recorded from its receipt, and a published piece or
  a channel change only from an observed result, never inferred from an approval.
- Measurements: source, time, period, definition, denominator and availability
  state. Keep personal identifiers and private reader messages to the minimum needed.

Model-generated text is not a user decision; preserve the approving message and its
scope when you record one.

Old records from before this structure (draft lifecycles, approvals, Publish/P1
grants) stay unchanged as history. They authorize nothing now: what they covered is
approved again on the owner's own card.

## Before the conversation ends

- Decisions, evidence and observations from this conversation go into the record
  when one exists or was agreed.
- A durable cross-task fact (a platform behavior you verified, a recurring
  constraint without private detail) goes into memory. Task state, manuscripts,
  account records, reader data and approvals never do.
- A reusable procedure goes into a learned skill under the normal policy, with
  its conditions and no private data. Never promote an unverified pattern into
  a mandatory marketing rule.
