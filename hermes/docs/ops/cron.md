# Cron — tracked jobs

Hermes design docs — index: [`../../PROFILES.md`](../../PROFILES.md).

A scheduled job that should outlive the machine it was typed on is a
**directory**, `agents/<agent>/cron.d/<name>/`, in the repository that owns it
(this one for a neutral job, an overlay for a personal one). Hermes' own store,
`~/.hermes/profiles/<profile>/cron/jobs.json`, is derived from those directories
by `scripts/cron-sync.py` and is never edited by hand or tracked (why:
[tracking.md "Cron"](tracking.md#cron)).

## A job directory

```
cron.d/<name>/
  job.yaml     what Hermes should do and when
  run.sh       the script, when the job has one (executable; honoured shebang)
```

The job's name is the directory name (`[a-z0-9][a-z0-9._-]*`); `job.yaml`
never repeats it. Nothing else lives in the directory. `job.yaml`:

| Key                          | Meaning                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ---------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `schedule`                   | A Hermes schedule: cron expression, `every monday 9am`, interval (`30m`), or an ISO timestamp for a one-shot. Never `in 30m` (it re-derives on every sync). A job fired only by a webhook ([webhook.md](webhook.md)) keeps `0 0 29 2 *`: a paused job cannot be fired, and a one-shot completes after its first run.                                                                                                                                                                                           |
| `mode`                       | `no_agent`: `run.sh` **is** the job; empty stdout is silent, non-empty stdout is delivered as Markdown (a `push` alert shows the start of the text and the Hermes app keeps the whole of it), a nonzero exit is a failure notice. `prompt`: a model turn with `prompt` / `skills`; `run.sh`, when present, runs first and its stdout joins the prompt. `monitor`: `run.sh` (or `monitor_url`) runs first and the model is woken only when its output changed since the last tick, with the diff in the prompt. |
| `prompt`, `skills`           | The model's instruction and the skills loaded before it (`prompt` and `monitor` only; one of them is required). A plugin skill is named `<plugin>:<skill>`; any other skill by its name.                                                                                                                                                                                                                                                                                                                       |
| `deliver`, `failure_deliver` | Hermes' delivery grammar (comma lists allowed): `inbox` (the app's Inbox: the run's own session, unread, continuable; agent jobs only), `push` (a phone alert), `local`. Default `local`. A `no_agent` manifest naming `inbox` in either field is refused (a script-only run writes no session to file).                                                                                                                                                                                                       |
| `repeat`                     | Fire this many times, then complete.                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `paused`                     | `true` creates or holds the job paused; `false` resumes one; absent leaves a hand pause alone.                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `monitor_url`                | `monitor` only, instead of `run.sh`: a URL Hermes fetches itself.                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| `workdir`                    | The script's working directory (absolute). On an agent job it also loads the profile's context files and `skills.auto_load`.                                                                                                                                                                                                                                                                                                                                                                                   |
| `attach_to_session`          | `prompt` / `monitor`: with a messaging chat target the delivery is mirrored into that chat's session (a thread-capable chat opens a thread for the run). No profile here serves a messaging chat, and an `inbox` delivery needs none: the run's own session is the item.                                                                                                                                                                                                                                       |
| `timezone`, `jitter_seconds` | The IANA zone the schedule is read in, instead of the profile's; how many seconds at most each cron slot starts late.                                                                                                                                                                                                                                                                                                                                                                                          |
| `catch_up`, `wrap_response`  | `true` / `false`: whether a run missed while the machine was off runs once on return (absent: it does, for a recurring job); whether the delivery carries Hermes' header and footer (absent: `cron.wrap_response`).                                                                                                                                                                                                                                                                                            |

Everything else a job record holds (run state, counters, output, who created
it) is Hermes' and is never written by the sync. The agent-only keys
(`context_from`, `enabled_toolsets`, `attach_to_session`) are
refused on a `no_agent` job.

### The script and its profile

Hermes runs only a script inside `<HERMES_HOME>/scripts/`, by real path, so
`run.sh` is reached through a wrapper cron-sync generates at
`scripts/cron/<name>.sh`. The wrapper exports the owning profile's home as
`HERMES_HOME` and execs `$HERMES_HOME/cron.d/<name>/run.sh` — the link, so
no checkout path is written anywhere and a moved checkout needs only the
installer's relink. A `run.sh` reads its profile from `$HERMES_HOME` and
finds code by its own real path (`cd "$(dirname "$0")" && pwd -P`, which
resolves the link into the repository, never into a profile). Changes to
`run.sh` apply at the next tick; nothing is copied.

## Gated runs

A fire that never wakes the model (a `prompt` job whose `run.sh` prints
`{"wakeAgent": false}`, or a `monitor` tick with nothing new) still leaves its
session behind: ended, with no messages and the end reason `cron_suppressed`,
plus a retry receipt in the store. The Hermes app lists each one among its
routine runs, so a gate that fires every few minutes buries the runs that said
something. A `no_agent` job beside it can delete those rows with Hermes' own
`hermes sessions prune --source cron --end-reason cron_suppressed --max-messages
0`; the live gateway carries out the delete, a row's receipt goes with it, and a
run with messages is never matched. The prune reads the store of the profile it
runs in, so each profile whose jobs gate needs such a job of its own.

## cron-sync

`bin/hermes-python hermes/scripts/cron-sync.py [--profile <p> | --home <dir>] [sync|validate|adopt|…]`
(`install.sh` runs `sync` for every profile at its end; the Hermes runtime's
own cron API does the writes, under its lock).

For each manifest the sync keeps exactly one job carrying
`managed: {manifest, source, synced_at}`:

- missing → created; definition fields differ (a manifest edit, or an edit of a
  repository's job in the app or with `hermes cron edit`) → rewritten to the
  manifest; `source` changed → restamped. The job id, counters and output
  survive.
- a job of the profile's own (`source: local`) that was changed outside its
  directory since the last sync → the directory follows it first. The app and
  `hermes cron` write the store alone, so without this the next sync would undo
  the person. A removed job takes its directory along, and so does a one-shot
  that the runtime cleared after its run, or after its time was missed. A new
  time or prompt is written into `job.yaml`, and a pause of the manifest that was
  lifted is dropped from it. Where `job.yaml` changed as well, it wins, field by
  field, and it always decides the mode and the scripts. A repository's job comes
  back when it is removed there: pause it instead.
- a store that was lost, damaged or put back to an older state is nobody's
  change → its jobs are made anew from the directories, or brought up to them.
  The sync tells the two apart by its own record beside the store
  (`cron/last-sync.json`), by the stamp in each job's marker, which an older
  copy of the job does not have, and by the job's output directory, which only a
  removal takes along; so it makes one for each job of the profile's own.
- the manifest is gone → the job is **paused** with reason
  `cron-sync: manifest removed` and listed as such by `hermes cron list`; its
  output and notepad stay. `--prune` removes such orphans instead. Restoring
  the directory resumes the job. A job that has already finished (a one-shot
  that ran) is the exception, here and for `paused: true`: the runtime refuses
  to pause it, so the sync prints a `SKIPPED` line, leaves it as it is and
  counts it as in sync.
- a job **without** the marker is never touched (the Assistant's own jobs,
  anything created by hand). One that shares a manifest's name is a
  **conflict**: the sync reports it and skips that manifest until
  `cron-sync --profile <p> adopt <name>` stamps the marker on the existing
  job (its history continues) — never automatically.
- a manifest that fails validation, or that the runtime refuses (a one-shot
  whose time is past), is reported by name and its job, if any, is left as it
  was: a typo never pauses a running job, and never stops the others.

`--check` prints what a sync would do and exits 1 when anything is pending or
broken, writing nothing; `verify-work-continuity.py` runs it so a cutover
starts from a store that matches its links. `validate` loads every manifest
and touches no job.

## Public, private, local

The three places a job can come from differ only in **where the directory
is**; cron-sync and Hermes see one `cron.d/`:

| Job                                                         | Directory                              | Arrives in `~/.hermes/profiles/<p>/cron.d/` as |
| ----------------------------------------------------------- | -------------------------------------- | ---------------------------------------------- |
| neutral, tracked here                                       | `hermes/agents/<p>/cron.d/<name>/`     | a link (`install.sh`)                          |
| personal, tracked in the private overlay                    | its `hermes/agents/<p>/cron.d/<name>/` | a link (the overlay's `install.sh`)            |
| the profile's own (a reminder it was asked for, a one-shot) | written by the profile                 | a real directory (`source: local`)             |

To promote a local job into a repository, copy the directory into the
repository, delete the real one, run `install.sh`. The link takes its place,
the job is restamped `repo`, nothing else changes. Until the real directory is
deleted, `install.sh` warns that it will not overwrite it — that warning is the
signal.

A profile adds or removes its own jobs through `cronjob_manage`: the
`guards/cron-manifests` plugin replaces the built-in one
under the same name and schema ([plugins.md "Guards"](plugins.md#guards)), so
`create` writes the directory and derives the job, `update` rewrites it,
`remove` deletes it with the job, and a repository's job is refused with a
message that names the repository. Delivery follows the runtime's own create:
an agent job made from an app chat with `deliver` omitted or `origin` is
written as `inbox` (the agent's Bot Chat keeps `origin`), and `inbox` on a
script-only job is refused on `create` and `update` with the runtime's text.
A script the agent names (a path under the profile's `scripts/`, as the
runtime takes it) is run from a generated `run.sh`. The same is possible by hand with `cron-sync add` / `remove` (the
`add` spec is JSON on stdin); nothing ever writes `jobs.json` directly. The
runtime clears a one-shot some days after it fired, and the next sync its
directory; `cron-sync prune-completed` clears both at once.

A profile whose configuration sets the plugin's `person_only` makes and changes
no job in a turn another party or Hermes itself started
([plugins.md "Guards"](plugins.md#guards) says how the turn is told, and what
passes). A job outlives its turn, so a teammate's request or another job's
report must not leave one behind.

## Cutover from hand-registered jobs

A job that was created with `hermes cron create` before its manifest existed
is adopted, not recreated: back up `jobs.json`, run `install.sh` (the sync
reports the conflict), `cron-sync --profile <p> adopt <name>` for each, run
`install.sh` again (the definitions are brought to the manifests). Hermes
reads `jobs.json` on every tick, so no gateway restart is needed for the jobs
themselves.
