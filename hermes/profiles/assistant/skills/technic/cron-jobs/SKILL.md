---
name: cron-jobs
description: "Use when a request is recurring or deferred to a date, or a scheduled job is listed, changed or removed: which jobs you may change, a job a webhook fires, and the scripts a job runs."
version: 1.0.0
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

- Most recurring jobs belong on `assistant` (which hosts the gateway and
  runs cron continuously). The job body should reference the workspace skill
  it performs. Heavy work that a job starts runs in a resident specialist
  session like any other.
- Time-deferred one-off work ("do X on <date>") is a one-shot cron job, never
  a note in chat memory.
- Confirm the schedule with the user via `clarify` before registering, and
  give the job a short `name`: it becomes the job's directory.
- A job that writes to one of the user's accounts is scheduled only as
  `skill_view(name="account-operations")` "Writes and their cards" allows;
  otherwise schedule the read, or a reminder for the user.

## Where a job lives

A job you create is a directory `~/.hermes/profiles/assistant/cron.d/<name>/`
(`job.yaml`, and `run.sh` when it runs a script); the tool writes it and
derives the job from it. `list` shows every job, with a `managed` field on the
ones that have a directory:

- `source: local` — yours: `update`, `pause`, `resume`, `remove` work as
  before. `remove` deletes the directory with the job.
- `source: repo` — tracked in a repository (the directory is a link): the tool
  refuses to change it. Tell the user it is a tracked job; they change its
  `job.yaml` in the repository and run the installer.
- no `managed` — made before jobs had directories: it can be paused or
  removed, not updated. To change one, remove it and create it again.

A job keeps its name: to rename one, remove it and create it again.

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

A job's `script` (or `monitor`) is a path inside
`~/.hermes/profiles/assistant/scripts/`, and that directory is tracked
config. A script you write for one job is throwaway, so:

- Create it in `~/.hermes/profiles/assistant/scripts/adhoc/` (create the
  directory if missing). That subdirectory is ignored by Git.
- Reference it relative to `scripts/`: `adhoc/<name>.py` or
  `adhoc/<name>.sh` (`.sh` runs with bash, anything else with Hermes'
  Python). The job's `run.sh` is generated to run it; never edit `run.sh`.
- Keep its state outside `scripts/`, e.g.
  `~/.hermes/profiles/assistant/cron/<name>.json`.
- When you remove the job, delete its `adhoc/` script and state file too
  (the job's own directory goes with the job).
- Never put a new file directly in `scripts/`; the scripts there are
  maintained through the repository, not created by a job.
