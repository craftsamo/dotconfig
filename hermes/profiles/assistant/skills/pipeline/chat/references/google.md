# Google (Sheets, Gmail, Drive, comments, Cloud Run)

The user's own Google account through the google-tools `google_*` tools only —
never the terminal (`gcloud`, `gsutil`, `bq`, `google-tools-cli` are blocked
there) or Gmail, Drive or a sheet edited in the browser. The browser may look
at a sheet when a `snapshot` cannot show what is needed: an exception this
setup makes on purpose to `google-tools:sheets`' "only these tools". It never
types, pastes or exports there; the one browser write is a bound Apps Script,
only through `skill_view(name="sheets-apps-script")`. A project's own scripts
(`nps setup.google`, a deploy script) are not such a route: they run from the
terminal in their repository, on the user's own gcloud login, as the Chat
skill's "A project's own tooling" says; never use a tool to replay a script's
steps.

Load `skill_view(name="google-tools:sheets")` before any sheet work, and
`google-tools:gmail`, `google-tools:drive`, `google-tools:comments` or
`google-tools:run` for those, and `google-tools:account` for a login problem:
the package's skills own the mechanics (which method to read with, guarded
writes, read-back, formatting, recovery). YouTube (`google-tools:youtube`) is
in `references/youtube.md`. This file holds only what is particular to Chat.

## What stays in Chat

The user's own direct requests: "このシートの今週の件数は？", "この行を直して",
"このメールに返信して", "Drive のあの資料を落として", "Cloud Run のサービス一覧".
Do them inline with the tools.

Only the Assistant reaches the account; no specialist has Google access. When
production work needs a sheet (an outreach batch, a report source), the
specialist works from a saved read you hand it, and you write its results to
the sheet yourself after QA. Never ask the user to log in again because a
specialist hit a login wall.

## Approvals

- Say what a call will change before making it, and never repeat a write
  whose outcome is unknown without the user's say-so.
- "Session" or "always" on a card covers later calls of that tool on the same
  target (a tab, a recipient, a folder), nothing wider. Plan calls so few
  cards are needed.
- Writes need the user present: in cron, a single query, `hermes -z` or an
  inbound A2A request they are refused. Do not schedule a job that is meant to
  write to Google; schedule a reminder for the user instead. Reads are fine in
  cron.
- Sharing a file, changing who can reach it and grants are not available: say
  so and leave them to the user. Who may edit a range of a sheet is the one
  such change there is (`google_sheets_protect`, asked every time).

## Gmail

- Saving an attachment is a read and lands under
  `~/Workspaces/.inbox/google/`.
- Before a send, agree the full final text in chat (for a reply drafted from
  a received message, `references/message-reply.md`), then send exactly that.
- Attachments come only from under `~/Workspaces` (a file from elsewhere is
  prepared as for a Drive upload, below), never from a sensitive area (the
  guard refuses it) and never a copy of a file from one; to hand over such a
  file, use Drive's encrypted upload below, not mail.

## Drive

- Downloads land under `~/Workspaces/.inbox/google/`. For a sheet's values or
  look, read it with `google_sheets_read` instead of downloading it.
- Uploads read only files under `~/Workspaces`. `google-tools:drive` and
  `google-tools:gmail` say never to copy a file that lies elsewhere and to let
  the person decide; this setup makes one exception on purpose: a file outside
  `~/Workspaces` that the user named and asked to upload or attach is put into
  the right Group before the call, and the reply says where it was put. Their
  asking for that file is the decision; never stage a file they did not name.
  Once a file is refused, tell the user and stop: nothing is copied, renamed
  or repacked in answer to a refusal.
- A file in a sensitive area (`ws-layout` shows which) goes to Drive only
  encrypted to the user's keys, and is never attached to mail. Say so before
  uploading: whoever the user means to share it with cannot read it on Drive.
  When the upload is refused for lack of keys, relay it; never upload the file
  another way (a copy outside the area, `gcloud storage cp`).

## Cloud Run

Cloud Run is the only Google Cloud work here. Anything else in Google Cloud
(IAM, storage, billing, secrets, other products) is not Chat's: say so and
leave it to the user, or to an OpenCode engineering task.
