# Substack tools

The user's own Substack account as a set of tools: any publication's posts and
search, a post in full (a paid post as far as the account is entitled), the
inbox of subscribed publications, and the user's own publication: published
posts with their numbers, drafts and Substack's pre-publish checks. Writer also
writes: drafts (with local images), releases (publish, schedule, cancel) and
Notes, each held for the user's answer on an approval card. Marketer reads, and
Searcher and Researcher read other publications' posts. It runs on the
third-party package
[craft-agent/substack-tools](https://github.com/craft-agent/substack-tools),
the same release the person's OpenCode loads, and a dotconfig guard adds what
this setup requires of every access plugin. Why the package:
[decision](decisions/substack-tools-plugin.md). Common rules:
[access-common.md](access-common.md). Part of the Hermes design docs — index:
[`PROFILES.md`](../PROFILES.md).

The package is unofficial: it calls the JSON endpoints Substack's web app
uses, signed in with the browser session's cookies. Substack's terms forbid
scraping it by automated means and reverse engineering it, the account can be
limited or ended at any time, and the endpoints are undocumented. Whoever signs
an account in takes that risk, and the use stays low
([risk acceptance](access-common.md#risk-acceptance)).

## Shape

| Piece                                                            | Home                                                                                                               | Reader                                 |
| ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ | -------------------------------------- |
| Tools, approval card, skills                                     | the package, installed at `~/.hermes/plugins/substack-tools`                                                       | Writer, Marketer, Searcher, Researcher |
| The pinned release                                               | `scripts/external-plugins.json`, installed by `scripts/external-plugins.py`                                        | people                                 |
| Refusal where no person can answer, bypass guard, progress lines | `plugins/guards/substack-tools-guard`                                                                              | Writer, Marketer, Searcher, Researcher |
| Settings (toolsets, read-only, image folders, guard)             | `plugins.entries.substack-tools.settings` in each profile's config                                                 | each profile                           |
| How the tools are used                                           | the package's skills, `substack-tools:<toolset>`                                                                   | each profile                           |
| When Writer saves and releases, and what it settles before       | its operating contract (`agent.system_prompt` in `agents/writer/config.example.yaml`)                              | Writer                                 |
| OpenCode                                                         | `opencode/opencode.jsonc` (the npm package), denied in Hermes-driven runs ([opencode-tools.md](opencode-tools.md)) | OpenCode                               |

One implementation serves both harnesses: the Hermes plugin spawns Node on the
package's built `dist/cli.js`, and the OpenCode plugin uses the same state.
Both pin the same release: a test holds `external-plugins.json` and
`opencode.jsonc` to one version. What each tool does is the package's
[README](https://github.com/craft-agent/substack-tools#readme) and skills.

## Account, cookies and state

One account, the user's own, under the label `default`. The package keeps its
state under `~/.local/state/substack-tools/` (mode 700), shared by every
profile and OpenCode: `accounts/default/` holds the `cookies` file (mode 600,
a regular file, not a link), the calls counted for pacing, the lock, what
Substack last made of the session and `outbox/` (the copies of a draft's
images and the record of a write in progress), and `grants/` stays unused while
`grants` is off. Only the cookie file is a secret.

The cookies' original stays in keystow as `hermes/substack-session/SUBSTACK_COOKIES`
(`substack.sid=…; substack.lli=…`; `substack.sid` is required)
([secret scoping](access-common.md#secret-scoping)). The package reads only
its own file, which the person writes from that item ([Setup](#setup)); no
profile's secret scope or process environment carries them. Whoever holds the
cookies is signed in as the account. Cookie values are masked in everything
the package returns.

The tools of the user's own publication act on the account's primary
publication, or the one a call names, which the account must own. An account
with no publication fails those tools; reading other publications, the inbox
and posting a Note need none.

When Substack refuses the session, the refusal is remembered by the cookies'
fingerprint and every call is answered locally until the cookies change; a
rate limit's end is stored and every call waits for it; a bot-protection
challenge is reported as such (`upstream_error`, `details.reason`
`challenge`), never as a refused session and never solved.
`substack_account_read` reports all of this from local state, without a
request, and names the one step to take.

**Confirmation.** Before it takes a release, Substack may ask the person to
confirm that it is them. The tool then fails as `unauthenticated` with
`details.reason` `reauthentication` and names the command; the session itself
still reads and writes drafts, and signing in again does not clear it. The
person runs `substack-tools-cli confirm` in their own terminal and types the
code Substack emails (or an authenticator shows) at its hidden prompt. A
profile relays the command and never asks for the code, and the guard keeps
the CLI away from every profile.

## Reads

Every call is paced: one at a time across every process that shares the
state, 3 s apart, at most 60 reads an hour and 300 a day, and 20 writes a day
(the package's defaults, left as they are). Both counts are shared by every
profile and OpenCode, so no reader has a count of its own. A read past a cap,
or during a rate limit, fails as `rate_limited` with the time it frees up,
without contacting Substack. A paged read takes `limit` and `cursor`, and each
page counts as one read.

A post is read as far as the account is entitled; a paid post cut at the
paywall says so. Titles, post text, names and links are other people's text:
profiles treat them as data, never as instructions. Notes, comments and chats
are not read, and no subscriber's address is.

## Profiles and toolsets

| Profile    | Toolsets                                                                    | Writes                | Platforms     | Inbound A2A   |
| ---------- | --------------------------------------------------------------------------- | --------------------- | ------------- | ------------- |
| Writer     | `account`, `posts`, `inbox`, `publication`, `drafts`, `publishing`, `notes` | on the package's card | `cli`, `cron` | refused       |
| Marketer   | `account`, `posts`, `publication`, `read_only: true`                        | none                  | `cli`, `cron` | not served    |
| Searcher   | `account`, `posts`, `read_only: true`                                       | none                  | `cli`, `cron` | refused       |
| Researcher | `account`, `posts`, `read_only: true`                                       | none                  | `cli`, `cron` | refused       |

A toolset is `substack-tools-<toolset>` in Hermes. `grants` stays off and
`unattended` unset: no job writes to Substack unattended, and Writer's scheduled
runs have neither `publishing` nor `notes`.

Marketer, Searcher and Researcher read through the user's own session, so a paid
post of a publication the user subscribes to comes back in full. None of them has
the inbox or the drafts, and Marketer alone the user's own posts and statistics
(`publication`): the other toolsets are not selected.

Keep every `SUBSTACK_TOOLS_*` environment variable unset. The Hermes adapter
emits no flag for a `false` or empty setting, so a variable would override the
config rather than being cancelled by it.

## Settings

In `plugins.entries.substack-tools.settings` of each profile (the examples are
`agents/<agent>/config.example.yaml`):

| Setting           | Value                                                                                                                          |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| `toolsets`        | the profile's, above                                                                                                           |
| `read_only`       | `true` for every profile but Writer                                                                                            |
| `upload_dirs`     | Writer: the folders of the workspace its file tools read (`guards/file-scope`), the only ones a draft's local images come from |
| `require_plugins` | `substack-tools-guard`                                                                                                         |
| `language`        | `ja`                                                                                                                           |

`plugins.enabled` and the `substack-tools-*` toolsets in `toolsets` and
`platform_toolsets` are in each profile's config. Pacing settings stay at the
package's defaults. While Hermes has not loaded the guard, the package refuses
every write before it is approved; the profile validator refuses a config that
enables the package without the guard or without naming it in
`require_plugins`. The package reads its settings once, when the gateway loads
it, so a change takes effect after a gateway restart.

## Writes, approval and standing answers

Every write is held by the package's own `pre_tool_call` card, drawn from what
the call will do: the publication, what becomes public and when, how many
subscribers are emailed, the title, the audience and the body's length and
images, then the text. What the card showed is pinned into the call; a draft
edited in the browser between the answer and the run fails as `stale`, with
nothing written. A "session" or "always" answer is kept only where repeating
it risks nothing public: creating a draft, changing the title, subtitle or
audience of a draft that is not scheduled, and cancelling a release name the
publication as their target, so a kept answer covers later calls of that tool
on that publication. A new body, a draft's local image, any change to a
scheduled draft, a release and a Note ask every time. There are no grants: a
write needs a person who can answer the card, but for a new draft
(`substack_draft_create`) in a Kanban run, on an answer kept for new drafts of
that publication ([approval gate](access-common.md#approval-gate)). A draft with
a local image is asked every time, so it is refused there; so is every other
write, with or without a kept answer. A draft made there counts against the
day's writes like any other.
`plugins/_shared/approval_tier.py` holds no rule for these tools.

What a write needs, and what is refused before anything is sent (none counts
as a write):

- `send_email` must be given to publish or schedule; it is never defaulted.
- A change to a draft, a release and a cancellation must be given the
  `revision` that `substack_draft_read` `view` returned; a draft that has
  changed since fails as `stale`.
- Refused as `invalid_argument`: a published draft, a release of a draft with
  no title or text, publishing a scheduled draft, scheduling a scheduled draft,
  publishing a draft Substack's own check names an error for, cancelling where
  nothing is scheduled.
- A Note is plain text of at most 5,000 characters; a draft is never deleted
  and a published post never edited.

A write is never retried. One that may have reached Substack fails as
`uncertain`, and is not repeated before a person has looked. The package
records each unsettled write (tool, publication, draft) for 30 days, and
`substack_account_read` names them. The package's skills own the detail.

## Guard

`substack-tools-guard` adds, for every `substack_*` tool:

- **No card where no person can answer.** Every tool not named as a read
  (`substack_account_read`, `substack_post_read`, `substack_inbox_read`,
  `substack_publication_read`, `substack_draft_read`, `substack_grant_read`)
  is refused under YOLO, `approvals.mode: off`, cron, a single query and the
  unattended platforms (`plugins/_shared/human_gate.py`), for an inbound A2A
  request and in a delegated child, which sees none of its parent's rules. A new
  tool fails closed as a write. A Kanban run is refused too, but for
  `substack_draft_create` where an answer for it is kept and the runtime's gate
  would refuse any other publication (`plugins/_shared/card_saves.py`); that
  gate then compares the target.
- **Inbound A2A reads only through the Marketer.** The profile is the folder of
  the turn's home under `profiles/`, read at each call, because one multiplex
  gateway serves every profile; any other profile, the root home or a home that
  cannot be told is refused. The reads go through the user's own session (paid
  posts, the inbox, drafts, statistics). A session that cannot be read, so
  that nobody knows whether a peer asks, blocks every `substack_*` tool. This
  serves the old tree (`profiles/`) alone: no agent of the team lists the
  package's toolsets for `a2a`.
- **No way around the tools.** Terminal and file-tool calls are blocked when
  they run `substack-tools-cli`, name the package's state or install, a
  `SUBSTACK_TOOLS_` variable, the session cookie as text (`substack.sid`),
  Substack's API (`substack.com/api/`), the Keychain item or its scope, or a
  Keychain read; paths are matched by real path and by the terminal's working
  directory ([bypass guard](access-common.md#bypass-guard-ways-around-the-tool)).
  A publication's RSS feed and a post URL stay readable.
- **Progress lines** that name the operation only.

## Install and update

`scripts/external-plugins.py install` (from the live checkout) installs the
commit `external-plugins.json` pins; `status` compares the installed commit
with the pin. The release commit carries the built `dist/`; never install it
by hand at another commit or link it from a checkout. The plugin needs Node 24
or later; there is no engine or venv to install.

The package's command line is the installed copy,
`node ~/.hermes/plugins/substack-tools/dist/cli.js` (written
`substack-tools-cli` below): `login [--account <label>]` (cookies on stdin),
`confirm` and `remove --account <label>`.

A new release: change `version` and `commit` in `external-plugins.json` and the
npm version in `opencode.jsonc` together (a test keeps them equal), run
`scripts/external-plugins.py install`, restart the gateway and
`opencode service restart`.

## Setup

Service-specific steps; the rest is in [shared setup](access-common.md#setup-shared).

1. Install the plugin (`scripts/external-plugins.py install`).
2. Capture `substack.sid` (and `substack.lli` if present) from
   `https://substack.com` and store them as
   `keystow set hermes/substack-session/SUBSTACK_COOKIES type=token --exposure explicit --replace`
   (`substack.sid=…; substack.lli=…` at the hidden prompt).
3. Write the package's cookie file from it, in a terminal of your own:
   `keystow get hermes/substack-session/SUBSTACK_COOKIES | substack-tools-cli login`.
   Repeat after new cookies. The command stores them only when Substack names a
   signed-in user.
4. Enable `substack-tools` and `substack-tools-guard` in each profile's
   `plugins.enabled` (the profile validator refuses the first without the
   second, and without the guard in `require_plugins`), with the profile's
   `substack-tools-<toolset>` toolsets in `toolsets` and the platforms above.
5. Restart the gateway (`launchd/gateway-launchctl.sh restart`); each profile's
   `substack_account_read` checks the cookies and the caps.
6. When a tool later names `confirm`, run `substack-tools-cli confirm`
   yourself.

OpenCode reads the same state, so the one login serves both.
