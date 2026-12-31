# Google tools

The Assistant's access to the user's own Google account: spreadsheets, Gmail,
Drive files and their comments, Cloud Run services and jobs, and YouTube
channels, through an
OAuth client the user created. Reads run unasked; every change waits for the
user's answer on an approval card. It runs on the third-party package
[craft-agent/google-tools](https://github.com/craft-agent/google-tools), the
same release the person's OpenCode loads, and a dotconfig guard adds what this
setup requires of every access plugin. Why the package and what was given up
for it: [decision](decisions/google-tools-plugin.md). Common rules:
[access-common.md](access-common.md). Part of the Hermes design docs — index:
[`PROFILES.md`](../PROFILES.md).

## Shape

| Piece                                                                                   | Home                                                                                                               | Reader    |
| --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ | --------- |
| Tools, approval card, skills                                                            | the package, installed at `~/.hermes/plugins/google-tools`                                                         | Assistant |
| The pinned release                                                                      | `scripts/external-plugins.json`, installed by `scripts/external-plugins.py`                                        | people    |
| Refusal where no person can answer, sensitive-file checks, bypass guard, progress lines | `plugins/guards/google-tools-guard`                                                                                | Assistant |
| Settings (toolsets, folders, encryption, guard)                                         | `plugins.entries.google-tools.settings` in the Assistant's config                                                  | Assistant |
| How the tools are used                                                                  | the package's skills, `google-tools:<toolset>`                                                                     | Assistant |
| What the Assistant adds around a call                                                   | its operating contract (`agents/assistant/config.example.yaml`)                                                    | Assistant |
| OpenCode                                                                                | `opencode/opencode.jsonc` (the npm package), denied in Hermes-driven runs ([opencode-tools.md](opencode-tools.md)) | OpenCode  |

One implementation serves both harnesses: the Hermes plugin spawns Node on the
package's built `dist/cli.js`, which calls Google's APIs itself. Each toolset has
one agent that writes with it ([`ownership.yaml`](../agents/ownership.yaml)): the
Assistant for Sheets, Gmail, Drive and comments, the Engineer for Cloud Run, the
Marketer for YouTube. The Searcher and the Researcher read YouTube with
`google_youtube_read`, judged per profile by the guard ([Guard](#guard)). All five
hold `google_account_read`, which lists every label in the shared state (address,
scopes, toolsets; never a token), so that they can pick one with the scopes they
need. No other profile holds a Google account.

## Toolsets

Each agent's settings turn on its own toolsets: `account`, `sheets`, `gmail`,
`drive` and `comments` for the Assistant, `account` and `run` (Cloud Run) for the
Engineer, `account` and `youtube` for the Marketer, the Searcher and the
Researcher. `grants` stays off: no job writes to Google unattended. The toolsets
sit in the agent's `cli` list (which a Hermes app chat uses) and in its list for a
scheduled run, the Assistant's in its `api_server` list too; there, and in a group
chat ([rooms.md](ops/rooms.md#what-a-member-can-do)), the guard leaves
only their reads. Never in `a2a`. What each tool
does, and the scopes each toolset asks for, is the package's README. Two limits to
know here: Drive writes reach only files the tools created or opened
(`drive.file`) and never change sharing, and Cloud Run is the only Google Cloud
work an agent does, through `google_run_*`.

The browser stays off the account but for what the person asks the Assistant to
have done there, on purpose beside the package's "only these tools": a look at
how a sheet renders, or Apps Script.

`youtube` is the package's opt-in toolset (`google-tools-youtube`, skill
`google-tools:youtube`): `google_youtube_read` and 17 write tools. The
Marketer uses it for YouTube searches, reads, analytics and every channel
change; Searcher and Researcher read through `google_youtube_read` alone. The
[youtube-access](youtube-access.md) tool is only for transcripts and downloads,
which this toolset does not offer.
Uploads and new playlists are always private; changing a video's privacy and
rejecting a comment ask every time. It reads with `youtube.readonly` and
`yt-analytics.readonly` and writes with `youtube.force-ssl`; comment and caption
reads need that write scope too, so a `--read-only` label cannot read them. One
label is one channel (a brand account's channel is picked on Google's chooser).
Google counts about 100 searches and 10,000 units a day per Cloud project, and
the tools do not count them. `youtube_upload_max_gib` (1-256, default 2) caps an
upload.

Keep every `GOOGLE_TOOLS_*` environment variable unset: the Hermes adapter
emits no flag for a `false` or empty setting, so a variable would override the
config rather than being cancelled by it.

## Account and state

The user logs in with their own Desktop OAuth client (the package ships none).
The client's project must have the Cloud Run Admin API, the YouTube Data API v3
and the YouTube Analytics API enabled, and its publishing status must be **In
production**: a client left in Testing gets refresh tokens that die after 7
days. Login, adding a toolset to a label and removal are the user's own
commands (never the Assistant's; the guard blocks the CLI). Adding `youtube` to
a label means logging in again with the whole toolset list, since a Desktop
client cannot add scopes.

The refresh token lives in the package's state directory,
`~/.local/state/google-tools/accounts/<label>/credentials.json` (mode 600),
shared by Hermes and OpenCode. It is not in the Keychain and not in the
gateway's process environment: the package reads its own file, so no profile's
secret scope or process env carries it. The guard keeps the terminal and file
tools out of that directory.

## Settings

In `plugins.entries.google-tools.settings` of the Assistant (the example is
`profiles/assistant/config.example.yaml`):

| Setting           | Value                                                       |
| ----------------- | ----------------------------------------------------------- |
| `toolsets`        | the Assistant's five above                                  |
| `download_dir`    | `~/Workspaces/.inbox/google`                                |
| `upload_dirs`     | `~/Workspaces`, the only place files are sent from          |
| `encrypt_dirs`    | the sensitive areas, set per machine (empty in the example) |
| `age_recipients`  | the age public keys, set per machine (empty in the example) |
| `require_plugins` | `google-tools-guard`                                        |
| `language`        | `ja`                                                        |

`plugins.enabled` and `platform_toolsets` are set in the same config. While
Hermes has not loaded the guard, the package refuses every write before it is
approved; the profile validator refuses a config that enables the package
without the guard or without naming it in `require_plugins`.

The package reads its settings once, when the gateway loads it, so a change
takes effect only after a gateway restart. The guard judges a sensitive upload
by `encrypt_dirs` and `age_recipients` as they were at that load too, and
refuses one the current config covers but the loaded one does not, asking for
the restart.

## Approval and standing answers

Every write is held by the package's own `pre_tool_call` card, drawn from what
the call will do and fitted to the surface; what the card showed is pinned into
the call. A "session" or "always" answer covers that tool on the same target (a
tab, a recipient, a folder); a call whose target the package cannot tell asks
once, and a Gmail send asks every time. There are no grants: a write needs a
person who can answer the card, but for a new Gmail draft
(`google_gmail_draft_create`) in a Kanban run, on an answer kept for new drafts
of that account ([approval gate](access-common.md#approval-gate)). That one
answer covers a draft to anybody from the account, a reply in a thread
included. Sending, changing and deleting a draft and every other write stay
refused there, with or without a kept answer, and the check on
[sensitive attachments](#sensitive-files-and-encryption) holds there too.
`plugins/_shared/approval_tier.py` holds no rule for these tools.

## Sensitive files and encryption

The package encrypts an upload with age only when the file lies under
`encrypt_dirs`, to the keys in `age_recipients`, named `.age`; it never
encrypts a mail attachment and never decrypts. Hermes holds no secret key and
never decrypts: the user runs `age -d` with the identity they keep. Which
Workspaces areas are sensitive is the layout's
([workspace-layout.md](workspace-layout.md)); `encrypt_dirs` must list them.
The guard refuses a `google_drive_upload` of a file in a sensitive area unless
`encrypt_dirs` covers it and `age_recipients` names a key, and any Gmail
attachment from a sensitive area. It also refuses a file sent to YouTube
(`path` of `google_youtube_video_upload`, `_caption_add`, `_caption_update`,
`_thumbnail_set` and `_watermark_set`) from a sensitive area whatever
`encrypt_dirs` says, since YouTube takes the file as it is and could not show
an encrypted one; a file outside the Workspaces root is left to the package's
`upload_dirs`. Files are judged by real path, case and
Unicode form folded; a layout or configuration that cannot be read refuses the
call. Other ways out (a terminal `cp`, a file the Assistant reads and pastes)
are not covered ([decision](decisions/drive-upload-encryption.md)).

## Guard

`google-tools-guard` adds, for every `google_*` tool:

- **No card where no person can answer.** Every tool not named as a read
  (`google_account_read`, `google_sheets_read`, `google_gmail_read`,
  `google_drive_read`, `google_comments_read`, `google_run_read`,
  `google_youtube_read`, `google_grant_read`) is refused under YOLO, `approvals.mode: off`, cron, a
  single query and the unattended platforms (`plugins/_shared/human_gate.py`),
  for an inbound A2A request and in a delegated child, which sees none of its
  parent's rules. A new tool fails closed as a write. A Kanban run is refused
  too, but for `google_gmail_draft_create` where an answer for it is kept and
  the runtime's gate would refuse any other account
  (`plugins/_shared/card_saves.py`); that gate then compares the target, and the
  sensitive-file checks run as anywhere.
- **`google_youtube_read` by profile.** The reads above stay open, but this one
  is judged by the profile of the turn's home (the folder under `profiles/`,
  read at each call, because one multiplex gateway serves every profile). The
  Assistant and the Marketer read every method; the Searcher and the Researcher,
  and any profile the table does not name (the root home, or a home that cannot
  be told), read public YouTube only: `search`, `videos`, `channels`, `playlist`
  and `comments`, where `comments` with a `held` argument other than `false`
  (the channel's own review queue) is refused. `my_channel`, `my_videos`,
  `captions` and `analytics` are the channel's own and are refused them, as is a
  missing or unknown `method`. An inbound A2A request reads it only through the
  Marketer, in its own home. A check that fails blocks the call.
- **The sensitive-file checks** above.
- **No way around the tools.** Terminal and file-tool calls are blocked when
  they run `google-tools-cli`, `gcloud`, `gsutil` or `bq` directly (a
  project's own scripts still run in their repository), name the package's
  state or install, a `GOOGLE_TOOLS_*` variable, an OAuth token's shape, a
  Keychain read, the user's own gcloud login, the age identity, or the
  runtime's upstream Google Workspace scripts and their token files; paths are
  matched by real path and by the terminal's working directory
  ([bypass guard](access-common.md#bypass-guard-ways-around-the-tool)).
- **Progress lines** that name the operation only.

## What the retired google-access plugin had that is gone

The in-house plugin it replaced is removed. Gone:

- The general `gcloud` tool and the gcloud mandates. Cloud Run goes through
  `google_run_*`; other Google Cloud work is the user's own or an OpenCode
  engineering task.
- `decrypt_to`. Hermes never decrypts.
- Drive writes beyond `drive.file`, and any sharing change.
- Apps Script through the tool: the person asks for it in the browser.

New: Gmail drafts, labels and trash; Drive copy, move, rename, trash and
folders; comments as their own toolset; Cloud Run.

## Install and update

`scripts/external-plugins.py install` (from the live checkout) installs the
commit `external-plugins.json` pins; `status` compares the installed commit
with the pin. Never install it by hand at another commit or link it from a
checkout.

A new release: change `version` and `commit` in `external-plugins.json` and the
npm version in `opencode.jsonc` together (a test keeps them equal), run
`scripts/external-plugins.py install`, restart the gateway and
`opencode service restart`.

## Setup

1. In the user's Google Cloud project, enable the Sheets, Gmail, Drive,
   Cloud Run Admin, YouTube Data v3 and YouTube Analytics APIs; set the consent screen to **In production**; create
   a Desktop client and download its JSON.
2. Install the plugin (above) and its Node runtime.
3. Enable `google-tools` and `google-tools-guard` in the Assistant's
   `plugins.enabled`, with the `google-tools-*` toolsets in `toolsets` and the
   platform lists above; set `encrypt_dirs` and `age_recipients` in its config.
   For the Engineer, enable the same two plugins with `google-tools-account` and
   `google-tools-run` in `toolsets` and its platform lists. For the Marketer,
   the Searcher and the Researcher, enable the same two plugins with
   `google-tools-account` and `google-tools-youtube` in `toolsets` and their
   platform lists; their example configs already carry the settings, read-only
   and with `google-tools:youtube` hidden for the two that only read.
4. The user logs in:
   `node ~/.hermes/plugins/google-tools/dist/cli.js login --account <label> --toolsets account,sheets,gmail,drive,comments,run,youtube --client <desktop-client.json>`.
5. Restart the gateway (`launchd/gateway-launchctl.sh restart`);
   `google_account_read` lists the label.

OpenCode reads the same state, so the one login serves both. It loads the
`youtube` toolset too, but sets no `upload_dirs`, so the YouTube tools that send
a local file cannot read one there.
