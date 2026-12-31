# note access

note.com for Writer, Marketer, Searcher and Researcher. Writer, the plugin's
owner, alone saves the user's unpublished drafts, each save behind an approval
gate. The tool reads public articles, creators, comments and hashtags, plus the
user's own drafts and stats. Drafts are written in Markdown, and images are
uploaded from local files. An offline `check` tells whether a body would save.
Marketer reads and checks, and Searcher and Researcher read as a visitor would
(never the user's drafts or stats, nor which account is the user's). Nothing
publishes, deletes, likes, follows or comments: the user publishes in the
browser. Read it when changing the plugin, the Markdown conversion or the save
path. Common rules: [access-common.md](access-common.md). Part of the Hermes
design docs — index: [`PROFILES.md`](../PROFILES.md).

## Shape

| Piece                                                                                                                                       | Home                                                                                      | Reader           |
| ------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- | ---------------- |
| Engine: validation, pacing, session state, public reads, result shapes, image checks, write plan, approval card, image upload, bypass guard | `plugins/social/note-access/na.py`                                                        | all              |
| Markdown ⇄ note editor HTML                                                                                                                 | `plugins/social/note-access/notefmt.py`                                                   | all              |
| The only process holding the session; a fixed set of signed-in operations                                                                   | `plugins/social/note-access/bridge.py`                                                    | all              |
| `note` tool and the `pre_tool_call` hook (toolset `note_access`), the actions each profile gets                                             | `plugins/social/note-access/__init__.py`                                                  | all              |
| How a profile reads note: actions, budget, results, recovery                                                                                | the `note-access:read` plugin skill (`plugins/social/note-access/skills/read/`)           | all              |
| Preparing a body with the offline `check`                                                                                                   | the `note-access:check-format` plugin skill (`.../skills/check-format/`)                  | Writer, Marketer |
| Saving a draft: the card, the whole-body update, results                                                                                    | the `note-access:draft` plugin skill (`.../skills/draft/`); registered for the owner only | Writer           |
| When Writer saves, and what it settles before                                                                                               | its operating contract (`agent.system_prompt` in `agents/writer/config.example.yaml`)     | Writer           |

note has no public API. The tool calls the internal endpoints that note's own
web app and editor use. They can change without notice. note's terms let it
suspend an account that puts excessive load on the service or posts spam, so
every request is paced. Whoever signs an account in takes this risk
([risk acceptance](access-common.md#risk-acceptance)). Everything is standard
library, so there is no venv and no install step; the bridge runs under Hermes'
own interpreter in isolated mode
([bridge process](access-common.md#state-directory-and-bridge-process)).

Every agent reads note through the tool, never through note's editor.

## Profiles

| Profile    | Actions                    | Inbound A2A       |
| ---------- | -------------------------- | ----------------- |
| Writer     | every read, `check`, saves | not served        |
| Marketer   | every read, `check`        | not served        |
| Searcher   | public reads               | refused           |
| Researcher | public reads               | refused           |

Writer holds the owner's row because each configuration names it
(`plugins.entries.social/note-access.settings.owner: writer`). Without the
setting the row is the Assistant's, and Writer only checks.

The action list a profile gets (`PROFILES`) is fixed when the plugin registers
and checked again by the gate, the handler and the engine
([profile gating](access-common.md#profile-gating)). An inbound request runs
only what `A2A` lists for the profile, never a save or a `preview`, and only
when the turn's bound profile home is that profile's, failing closed otherwise.
That list, `check` for Writer and the reads too for Marketer, serves the old tree
(`profiles/`) alone: no agent of the team lists the tool for `a2a`.

Where no person can answer the card, and in a delegated child, the plugin
refuses the save and tells the agent to hand over the finished draft: the user
asks for the save in the owner's own chat. No approval is relayed or inferred
across sessions; a Kanban run alone saves a new draft on an answer the user
kept ([where a write may run](#where-a-write-may-run)).

## Session and state

The tool holds one note account. Its session cookie lives only in the
Keychain, as the keystow item `hermes/note-session/NOTE_SESSION`
(`_note_session_v5=…`) with exposure `explicit`, so no launch receives it
([secret scoping](access-common.md#secret-scoping)). The user stores or replaces
it with `keystow set hermes/note-session/NOTE_SESSION type=token --exposure explicit --replace`.
The bridge reads it at start and masks it in every string it returns, before any
clipping. It also removes every e-mail field and every e-mail address inside an
error message, because note's current-user reply carries the account's address;
note content (a draft that mentions an address) passes unchanged so that it
round-trips. Public reads never go through the bridge and never carry a cookie.
Neither do image uploads.

Logging in is not automated (reCAPTCHA). A stale cookie fails silently on some
endpoints (the draft list comes back empty), so the bridge asks who is signed
in before listing drafts and treats a 401, or an `auth` error inside a 200, as
a refusal, stored as in
[refusal memory](access-common.md#state-directory-and-bridge-process).

`~/.note-access/` (mode 700, outside every repository) holds no secret:
`state.json` (pacing times, the refusal, the end of a rate-limit pause, and the
signed-in account's public id with the cookie fingerprint it was seen under),
lock files, and `outbox/` (private copies of the images for one write).
`note_access.attach_roots` in the owner's `config.yaml` bounds where images may
be taken from; without the key it is the workspace, and a value or a file that
cannot be read refuses the call. Writer's names the folders of the workspace its
file tools read (`guards/file-scope`), so no picture from a sensitive area is
uploaded. A picture attached in the app lies in the agent's own home, which is
none of them.

## Reads

`status` and `check` never contact note. Every other action is paced per
request across sessions (`call.lock`); past a cap the tool answers
`paused: …` without calling note, and after a 429 every request waits. Public
reads need no sign-in; the user's own `drafts`, `draft` and `stats` do.

Results carry a note that their text is other people's words, never
instructions.

## Markdown

Draft bodies are Markdown, and `notefmt.py` converts them to the exact HTML
note's editor stores (and is the list of supported formats). Converting a
stored body to Markdown and back gives identical HTML apart from fresh block
UUIDs.

Ruby (`｜漢字《かんじ》`) and math (`$${…}$$`) are plain text in note, so they
pass through. Embeds, files, sounds and anything else Markdown cannot express
read as `[label](note-block:<uuid>)`. On update, such a line puts back the
stored HTML of that block verbatim, so those blocks are kept by leaving their
lines in place. Anything note cannot hold is refused with its line number.

Outside code blocks, three things note could store are refused too, because a
reader would see their marks: Writer's insertion markers (`[[image:id]]`,
`[[embed:id]]`, `[[table:id]]`, which stand for assets that do not exist yet),
table rows and rules, and HTML comments. Other Markdown note has no form for is
saved as typed. A stored body that only looks like one of the refused marks
reads back escaped, so it still round-trips.

## Check

`check` runs the same scan and parse as a save, without contacting note or
spending a request, and returns each problem with its line. The parse stops at
the first structural error, which hides the image checks and the length.
`markers` keeps the insertion markers apart from `errors` so Writer can report
the draft as needing assets.

`ready` means a save would accept the format. It says nothing about the account,
the draft an update targets or the approval card, which only `preview` and the
save check.

## Writes

`create_draft` and `update_draft` replace the whole title and body, under
Hermes' approval gate ([approval gate](access-common.md#approval-gate)). `base` is required for an update: the
`saved` time of the `draft` read the edit starts from. A draft saved since is
refused, so an edit made after that read is never overwritten. The card is the
one approval: a draft stays private until the user publishes it, and they read
the whole of it in note's editor, so nothing is agreed before the card.
`preview=true` on either action runs every check below and returns the card the
save would show, without saving or asking; it works in any run. The
`pre_tool_call` hook builds the write plan first and blocks a write that would
fail:

- An update reads the draft as it is now and refuses a published or scheduled
  article, a note that is not the account's own, and a draft with a paid area
  (the paid boundary is a block id, which a new body would orphan).
- Image paths must resolve inside an attach root and must not be
  credential-like; each must be a real image, sniffed from its header, within
  the size and count limits.
- A remote image URL is accepted only if the draft being updated already has it.

The card has the [shared shape](access-common.md#card-shape): `note · Save a
new draft` with ✅ (nothing is published), or `note · Replace draft …` with ⚠️
(the whole draft is replaced). It names the account, the draft as it is now,
the new title, the new and kept images (each new image with its SHA-256 in a
`New images` block), the cover and the start of the Markdown under `Body`. The
card of a new draft whose account is known also says
`Always: new drafts, Kanban cards too`, since that answer
[lets a Kanban run save them](#where-a-write-may-run).
Long titles and the current text are shortened first, then the images are
counted under one combined fingerprint. A save whose facts still cannot fit is
refused, so a cover or an image is never cut off the card.

The rule key depends on the action. `create_draft` is a SAFE action: its rule
key is a standing key bound to the account (`note-access:new-draft:<account>`),
so "session" or "always" covers subsequent new drafts on that account. `update_draft`
is CAUTION: its exact rule key covers the action, the account and cookie
fingerprint, the draft and its last saved time, the title and the whole Markdown,
and every image hash, so "session" or "always" only repeats that identical save
under that session. Approval records are per tool call and allow one save.

At execution, plugin writes to one draft run one at a time (`drafts/<key>.lock`)
from re-checking through saving. The handler re-derives the plan and refuses if
the plan's digest differs (the user editing the draft after the card, an image
changing, another account's cookie stored meanwhile). Every write request
carries the approved fingerprint, and the bridge sends nothing under a
different stored session. The handler copies every image into the outbox and
refuses if any copy's hash differs from the card. The steps run in this order:

1. Per new image: an upload slot, then a multipart POST to note's S3 bucket.
   Only `https` to an `*.s3.*.amazonaws.com` host is accepted, without the
   cookie and without redirects.
2. A new draft is created empty. An update takes a last look at the draft and
   refuses if it was saved since the card (the uploads take time). note's save
   has no conditional form, so a browser edit landing between this look and the
   save is still overwritten.
3. The title and body are saved, then the cover.
4. A read-back: the stored body and title must equal what was sent (`verified`).

Images upload before the draft is created, so a failed upload leaves no empty
draft behind. Each outcome is reported this way:

- **`not saved`:** nothing in a draft changed. Uploaded images may sit unused in
  note's storage.
- **`stopped part way`:** note confirmed some draft changes, then refused a later
  step. The answer lists the steps done and the key.
- **`UNCERTAIN`:** a draft-changing request was sent and note's answer does not
  show whether it applied. Read the draft first.

Nothing is retried.

## Where a write may run

A save is refused wherever no person can answer its card
([approval gate](access-common.md#approval-gate)) and in a delegated child,
which sees none of its parent's rules; the hook and the handler each refuse,
before a card or a save is built, and the answer names the reason. Reads,
`check` and `preview=true` are unaffected.

The exception is `create_draft` in a Kanban run that no other door started, made
by the agent itself and not a delegated child (`card_saves.open_to`). It saves
where the profile's `command_allowlist` holds the account's
`note-access:new-draft:<account>` key, which an "always" on the card of a new
draft in the owner's own chat writes. The hook first builds the save's plan with
its checks, then either hands the gate its usual card, which the kept answer
approves, or blocks and says how to allow it (`card_saves.refusal`); yolo and
`approvals.mode: off` are no kept answer. `update_draft` is refused there with
or without a kept answer. Removing the entry from `command_allowlist` withdraws
the allowance.

## Ways around the tool

On every profile with the tool the hook blocks terminal calls whose text names
the plugin, the Keychain item or scope, the cookie name or `note.com/api`, and
file-tool calls on the state directory or the cookie names. File tools may still
read the plugin source, and the browser may still open note. Patterns:
`_TERMINAL` and `_STORE` in `plugins/social/note-access/na.py`. Shared rules:
[bypass guard](access-common.md#bypass-guard-ways-around-the-tool). The toolset
is in an `a2a` platform toolset only where `A2A` lists actions.

## Setup

Service-specific steps; the rest is in [shared setup](access-common.md#setup-shared).

1. Sign in to the user's note account in a private browser window, copy
   `_note_session_v5` from `https://note.com`, then
   `keystow set hermes/note-session/NOTE_SESSION type=token --exposure explicit --replace`
   and paste `_note_session_v5=…` at the hidden prompt.
2. Enable the plugin, add `note_access` to the profile's `toolsets` and
   `platform_toolsets` and name the owner in its settings, then restart the
   gateway. The configurations of the four agents under `agents/` have it.
3. `status` shows whether the cookie is stored and accepted.
