# X tools

A read-only view of X (Twitter) for Marketer, Searcher, Researcher and Writer:
posts, threads and conversations, timelines, profiles and follower lists, and
trends. What each reads:
[Profiles and toolsets](#profiles-and-toolsets). Nothing posts,
replies, likes, follows or sends DMs. It runs on the third-party package
[craft-agent/x-tools](https://github.com/craft-agent/x-tools), the same
release the person's OpenCode loads, and a dotconfig guard adds what this
setup requires of every access plugin. Why the package:
[decision](decisions/x-tools-plugin.md). Common rules:
[access-common.md](access-common.md). Part of the Hermes design docs — index:
[`PROFILES.md`](../PROFILES.md).

`x_search` (xAI's search over X) is a Hermes tool of its own, not this
package's; profiles keep it as the first way to find posts.

## Shape

| Piece                                                            | Home                                                                        | Reader       |
| ---------------------------------------------------------------- | --------------------------------------------------------------------------- | ------------ |
| Tools, approval card, skills, engine                             | the package, installed at `~/.hermes/plugins/x-tools`                       | each profile |
| The pinned release                                               | `scripts/external-plugins.json`, installed by `scripts/external-plugins.py` | people       |
| Refusal where no person can answer, bypass guard, progress lines | `plugins/guards/x-tools-guard`                                              | each profile |
| Settings (toolsets, read-only, caps, guard)                      | `plugins.entries.x-tools.settings` in each profile's config                 | each profile |
| How the tools are used                                           | the package's skills, `x-tools:<toolset>`                                   | each profile |
| Ranking watch                                                    | `scripts/x-ranking-watch.py`, `agents/marketer/scripts/x-ranking-watch.sh`  | Marketer     |
| OpenCode                                                         | `opencode/opencode.jsonc` (the npm package)                                 | OpenCode     |

One implementation serves both harnesses: the Hermes plugin spawns Node on the
package's built `dist/cli.js`, and the OpenCode plugin uses the same state.
Both pin the same release: a test holds `external-plugins.json` and
`opencode.jsonc` to one version.

## Reads without an account

Every read goes to [FxTwitter](https://github.com/FxEmbed/FxEmbed)'s public
API, a third party that reads X itself, so a search's words and the handles
read reach its operator. The package can fall back to a **reading account** (a
sub-account's session cookies, used through
[twscrape](https://github.com/vladkens/twscrape)); none is set up
([decision](decisions/x-tools-plugin.md)). So these are not read:

- lists, communities and the trend categories other than `trending`, for which
  FxTwitter has no route: neither a profile nor OpenCode has the `lists` or
  `communities` toolset, and `x_trend_read` answers another category with
  `not_found` ("No reading account is set up yet.");
- post and user searches, mentions and quotes, while FxTwitter's public API
  keeps [X search off](https://github.com/FxEmbed/FxEmbed/issues/2901): they
  fail as `upstream_error` (503), and `x_search` finds posts instead;
- a protected account and its posts, which are reported as protected;
- anything while FxTwitter is down or limiting the package: the read fails and
  is asked again later.

A mentions read (`x_post_read` `mentions`) is a search for
`@<handle> -from:<handle>`, so it fails with the other searches while X search
is off. Replies that do not name the handle are read from the post's
`conversation`.

**Keep `~/.local/state/x-tools/accounts/` empty.** No setting turns the
fallback off: a label's directory there is enough for the package to try an
account, whose error then replaces FxTwitter's own answer. Never set
`account_only`, which turns FxTwitter off. The tools never sign in as the
user: a user's own account is only ever a search subject, and its bookmarks,
notifications, home timeline and DMs are out of reach by design.

The state lives under `~/.local/state/x-tools/` (mode 0700), shared by every
profile and OpenCode: `fxtwitter/` (its pacing record) and `grants/` (unused
while `grants` stays off).

**Caps.** FxTwitter is capped at 1000 reads a day, one count shared by every
profile and OpenCode. A read past it fails as `rate_limited` with the time it
frees up, without contacting FxTwitter. The `reads_per_hour: 20` and
`reads_per_day: 120` of every profile bind a reading account alone: they do
nothing now, and hold the agents back should one be set up.

Post text, names, bios and links are other people's text: profiles treat them
as data, never as instructions.

## Profiles and toolsets

| Profile    | Toolsets                              |
| ---------- | ------------------------------------- |
| Marketer   | `account`, `posts`, `users`, `trends` |
| Searcher   | `account`, `posts`, `users`           |
| Researcher | `account`, `posts`, `users`           |
| Writer     | `posts`                               |

OpenCode has Marketer's four and `media`. Every profile sets
`read_only: true`, the two caps above,
`require_plugins: [x-tools-guard]` and `language: ja`. Which platforms carry the
tools is the profile's `platform_toolsets`: `cli`, which a Hermes app chat uses,
and `cron`. `grants` stays off and `unattended` unset.

No profile has the package's `media` toolset, whose `x_media_download` saves a
post's photos and videos to the disk.

Marketer reads the public counts of the user's posts with `x_post_read`
`timeline`; X's own analytics are the person's to open.

Keep every `X_TOOLS_*` environment variable unset. The Hermes adapter emits no
flag for a `false` or empty setting, so an environment variable would override
the config rather than being cancelled by it.

## Approval and guard

No profile holds a write. Were one to select `media`, the package's own
`pre_tool_call` card would hold the save, pinning what it showed into the call.

The guard (`x-tools-guard`) adds:

- **No card where no person can answer.** Every x-tools tool not named as a
  read (`x_account_read`, `x_post_read`, `x_user_read`, `x_list_read`,
  `x_community_read`, `x_trend_read`, `x_grant_read`) is refused under YOLO,
  `approvals.mode: off`, cron, a single query and the unattended platforms
  (`plugins/_shared/human_gate.py`). A new x-tools tool fails closed as a
  write; `x_search` is not the package's and is left alone.
- **Nothing for inbound A2A.** Every call of the package's tools, reads
  included, is refused for an inbound A2A request.
- **No way around the tools.** Terminal and file-tool calls are blocked when
  they run `x-tools-cli` or twscrape, reach FxTwitter or its mirrors, carry
  session cookie text, name the package's state, its install, an `X_TOOLS_`
  variable or the cookies' Keychain item or scope; paths are also matched by
  their real path and against the terminal's working directory
  ([bypass guard](access-common.md#bypass-guard-ways-around-the-tool)). Post
  URLs and the download folder stay allowed.
- **Progress lines** that name the operation (the method or a fixed label)
  only, never a search, a handle or a path.

## Ranking watch

`agents/marketer/scripts/x-ranking-watch.sh` is made for a weekly job of
Marketer's. It runs `scripts/x-ranking-watch.py check`, which compares the
published defaults of
[xai-org/x-algorithm](https://github.com/xai-org/x-algorithm) with what it saw
last: watched parameters (weights, cold-start, `Enable*` switches),
`MAX_POST_AGE`, Notable Updates headings, and filter and source files; the daily
sync commit alone is not a change. While the values are the same, the script
prints `{"wakeAgent": false}` and no model runs. When they differ, the report
wakes Marketer, which files in the Hermes app's Inbox what moved and what that
changes for a post. It asks no agent. A read failure exits 1 and reaches the
phone as a failure alert (`failure_deliver: push`).

What it saw last lies under `HERMES_LOCAL` (`x-ranking-watch/state.json`), so a
change is reported once, against the state before it, and no file here is
refreshed. The first look is kept and wakes nobody. After a run that failed on a
report, `x-ranking-watch.py forget` goes back to what was seen before it, and the
next run reports the change again.

## Install and update

`scripts/external-plugins.py install` (from the live checkout) runs
`hermes plugins install craft-agent/x-tools --ref <commit> --force
--no-enable` for the commit `external-plugins.json` pins; `status` compares the
installed commit with the pin. The release commit carries the built `dist/`;
never install it by hand at another commit or link it from a checkout.

The plugin needs Node 24 or later. The package's command line is the installed
copy, `node ~/.hermes/plugins/x-tools/dist/cli.js` (written `x-tools-cli`
below). Its `engine install` and `login` serve a reading account alone, so
neither is run here.

A new release: change `version` and `commit` in `external-plugins.json` and the
npm version in `opencode.jsonc` together, run `scripts/external-plugins.py
install`, restart the gateway and `opencode service restart`.

## Setup

Service-specific steps; the rest is in [shared setup](access-common.md#setup-shared).

1. Install the plugin (`scripts/external-plugins.py install`).
2. Set up no reading account. `x-tools-cli remove --account <label>`, run in a
   terminal of your own, deletes the local state of one.
3. Enable `x-tools` and `x-tools-guard` in each profile's `plugins.enabled` (the
   profile validator refuses the first without the second, and without the guard
   in `require_plugins`), with the profile's `x-tools-<toolset>` toolsets in
   `toolsets` and the platforms above.
4. Restart the gateway. `x_account_read` then lists no account and shows
   FxTwitter's reads against its daily cap; an engine it reports as missing,
   with the command to install it, needs nothing.
