# Resident sessions — the default for heavy work

A resident session is a persistent `hermes -p <profile> chat` conversation
with a specialist: the `work` kind of `specialist_call`. How the two
specialist tools behave (kinds and routes, where a result arrives, the
statuses, parallel conversations and `wait`, `cancel`, uncertain results and
`reconcile`, `close`) is the plugin's own skill: load
`skill_view(name="specialist-call:manage-conversations")` before the first
call unless its full body is in the current context. This reference is what
you add around the tools: what a session is told, what it may spend, where its
results live and how the work reads in the chat.

## The brief and what follows it

- **The session cannot see this chat.** The first turn carries a
  self-contained SessionBrief:

  ```text
  Goal: <outcome and beneficiary — one short paragraph>
  Context: <the settled decisions and taste signals from the chat that
            the specialist needs; paste, don't reference>
  Inputs: <paths, URLs, pasted data, reference images as paths>
  Deliverable: <format, language, length; where to write files — always the
               job's one draft directory, e.g.
               ~/Workspaces/Projects/<Group>/.agent/<YYYYMMDD>-<job>/;
               use ~/Workspaces/.agent/<YYYYMMDD>-<job>/ only when no single
               Group owns the work>
  Constraints: <scope limits, deadlines, things NOT to do>
  <grant lines when relevant — see below>
  ```

  After the first turn the session accumulates its own context;
  follow-up turns are ordinary conversation ("C2 with the book open",
  "eyes open for the last two seconds").
- **Say whose decision it is.** In follow-ups,
  separate the user's actual decision (source, affected proposal and scope), your
  implementation choice and an unapproved suggestion. Preserve original purpose,
  audience, must-keep conditions and consumed grants. Do not rewrite them to make
  a restricted implementation look acceptable, or renew an old grant on resume.
- **Grants live in the conversation.** State them in the brief and expand
  them in later turns; the session log is the record:
  - `Budget:` (hands) — generation-spend caps; omitted = the leaf's
    documented default.
  - Marketing remote-save consent names the exact content/assets, service/account
    and create/update target before typing (autosave is an upload); you save,
    Marketer only advises. No Publish/P1
    grant enables publication, scheduling or sending; the user publishes.
- **Deliverables are files at durable paths + a reply that names them.**
  Plan/assessment replies need no invented file merely to fit the
  production-artifact convention. Sessions must never leave results only in scratch dirs or tool caches.

## Lifecycle

- **Close on acceptance.** A resident session is per-
  deliverable, not immortal — `close` it once the user accepts, so
  context rot never accumulates. A follow-up request after close starts a
  fresh session, seeded with the canonical keeper or the user's accepted
  chat attachment rather than the deleted draft.
- **Clean on acceptance, not promotion.** Producer-verification promotion
  removes only reproducible caches; variants and useful intermediates
  survive until acceptance. Once accepted, propose promotion of the keepers
  as the workspace layout's "Drafts" says, then close the session. The
  job's draft directory is deleted only when the whole job is done: after
  the approved moves are checked, or with the user's OK to discard what was
  not promoted.
- **A turn that did not end `completed`**: the plugin skill's status table
  says what its status permits. An uncertain one (`unknown`, `interrupted`, a
  timeout) follows the skill's "Uncertain results" before any resend, close or
  replacement.
- **Context rot.** If a session has gone incoherent, close it and start a
  fresh one seeded with the surviving artifacts — never fight a rotten
  session.

## Parallel work and stops in the chat

- **Parallel units need their own paths and their own spend.** Units released
  side by side (e.g. three Writer drafts to compare) share one `group` label
  and each name a distinct output path in their brief.
  Nothing here widens a grant: N parallel drafts spend N times, so the release
  must cover that.
- **Collect a comparison in one message.** After launching, call
  `specialist_session(action="wait", group=<label>)` in the same turn; here it
  waits up to 15 minutes. All settled: compare and reply once.
  Limit reached: reply once that the drafts are in progress. If
  specialist_call promised completion notifications, answer each following
  one of that group with `[SILENT]` until its `group_progress` shows nothing
  pending, and only then send the comparison; if it returned only handles,
  call the wait again until nothing is pending, then send it.
  A notification for a conversation you already reported is also `[SILENT]`.
- **A wait released by a new user message** (`released_by`): answer the
  message; do not cancel unless asked.
- **"Stop it" / "stop B and change X"** means `specialist_session(action=
  "cancel", conversation_id=<B>)`. On `cancelled`, send the correction in the
  SAME turn, so the user gets one reply. Still `running`: say that the stop is
  not confirmed yet. `cancel_too_late`: show that result and ask whether the
  change still applies.
- **"What is running?"** answers from `specialist_session(action="list")`.

## Revision escalation

When a deliverable fails your QA and the fix is not a mechanical
re-render, do NOT restart from scratch: reuse (or open) the capability's
resident session seeded with the artifact paths + itemized defects, and
iterate there.

## Never the resident script

A specialist is reached only through `specialist_call`. The resident script
(`resident-session.sh`) is run by that plugin alone: never run it from the
terminal, to open a session or to continue a key it made before the plugin
existed. What such a key left unfinished is released again only as a new
conversation, and only once the old turn, its child jobs and its spend are
accounted for: a partial artifact on disk is no proof that they stopped. Seed
it with artifacts known to belong to that job and release only the remaining
authorized work. If that cannot be established, stop and tell the user the
key needs a maintainer.
