---
name: cron-jobs
description: "Use when a request is recurring or deferred to a date, or a scheduled job is listed, changed or removed: which jobs you may change, a job a webhook fires, and the scripts a job runs."
version: 2.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [cron, schedule, recurring, reminder, jobs]
    category: technic
---

# Scheduled jobs

For "every morning do X", "weekly digest of Y", register a cron job
inline with `cronjob_manage`:

- A job here is one of your own domain: a reminder, a report on the user's
  records, mail or money. The job body should reference the workspace skill it
  performs. A job for another domain (a repository check, a channel report, a
  trading rule) belongs to that domain's owner and its cron: tell the user
  where to ask for it, as the kernel's `<Coordination>` says.
- Time-deferred one-off work ("do X on <date>") is a one-shot cron job, never
  a note in chat memory.
- Confirm the schedule with the user via `clarify` before registering, and
  give the job a short `name`: it becomes the job's directory.
- **A scheduled run makes no external write.** A job, agent or script-only,
  never sends, saves a Gmail draft, writes to Drive or Sheets, touches Stripe
  or changes any remote record, whatever a plugin skill says about scheduled
  writes. It reads, reports or reminds, and delivers so the person continues
  in your own chat, where the write happens behind its card
  (`skill_view(name="account-operations")` "Writes and their cards"). Schedule
  the read or a reminder, never the write.

## Where a job lives

A job you create is a directory `cron.d/<name>/` in your own home (`job.yaml`,
and `run.sh` when it runs a script); the tool writes it and derives the job
from it. `list` shows every job, with a `managed` field on the ones that have
a directory:

- `source: local` — yours: `update`, `pause`, `resume`, `remove` work as
  before. `remove` deletes the directory with the job.
- `source: repo` — tracked in a repository (the directory is a link): the tool
  refuses to change it. Tell the user it is a tracked job; they change its
  `job.yaml` in the repository and run the installer. A tracked job of yours
  lives at `hermes/agents/assistant/cron.d/<name>/` until the switch to the
  agent team, and in the profile's own `cron.d/` after it.
- no `managed` — made before jobs had directories: it can be paused or
  removed, not updated. To change one, remove it and create it again.

A job keeps its name: to rename one, remove it and create it again. A job
worth keeping beyond this machine's own home is promoted into a repository by
the person: copy the directory there, delete the real one, run the installer.

## Where a job's result goes

Choose `deliver` by what the user needs to do with the result:

- A report they read, and can continue as a chat, in the Hermes app: `inbox`.
  The run's own session is filed into the app's Inbox, unread. A job made from
  an app chat that leaves `deliver` out, or says `origin`, already gets it,
  except from the agent's Bot Chat, which keeps what it was given.
  Agent jobs only: a script-only job (`no_agent`) writes no session, so the
  tool refuses `inbox` for one (also in `failure_deliver`).
- A phone alert with the result and nothing to continue: `push`. It is the
  only way a script-only job reaches the phone.
- A failure alert: `failure_deliver: push`.
- `local` keeps the output in the job's own record.

An agent run that ends with something to say already raises a phone alert
through the app, whatever its `deliver` (`inbox`, `local`); a run
that ends silent raises none. So an agent job needs `push` only when the alert
itself is the result, and `inbox,push` adds no second alert for a finished
run. A script-only run raises no alert unless it names `push`, and neither
does a run that fails before the agent answers: name `failure_deliver: push`
when a failure must reach the phone.

## A job a webhook fires

Webhooks are not yours to register: a route that fires a job is a tracked
`webhook.d/` directory in a repository, and the job it names keeps a schedule
that never comes round (`0 0 29 2 *`), never `paused` (an event cannot fire a
paused job). The fired job delivers to `inbox`, so each event is its own
unread item the user can continue as a chat.

## Job scripts you write

A job's `script` (or `monitor`) is a path inside the `scripts/` directory of
your own home, and that directory is tracked config. A script you write for
one job is throwaway, so:

- Create it in `scripts/adhoc/` of your home (create the directory if
  missing). That subdirectory is ignored by Git.
- Reference it relative to `scripts/`: `adhoc/<name>.py` or
  `adhoc/<name>.sh` (`.sh` runs with bash, anything else with Hermes'
  Python). The job's `run.sh` is generated to run it; never edit `run.sh`.
- Keep its state outside `scripts/`, e.g. `cron/<name>.json` in your home.
- When you remove the job, delete its `adhoc/` script and state file too
  (the job's own directory goes with the job).
- Never put a new file directly in `scripts/`; the scripts there are
  maintained through the repository, not created by a job.
