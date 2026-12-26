# YouTube access

Transcripts and downloads of public YouTube videos as a tool, run by
[yt-dlp](https://github.com/yt-dlp/yt-dlp) without cookies, plus the
Assistant's browser route for YouTube Studio settings. The YouTube Data and
Analytics APIs are not here: reads and writes of them are
[google-tools](google-tools.md)' `google_youtube_*` tools, guarded per profile
by its guard. Read this doc when changing the plugin, its pacing or its
download path. Common rules: [access-common.md](access-common.md). Part of the
Hermes design docs — index: [`PROFILES.md`](../PROFILES.md).

## Shape

| Piece                                                                    | Home                                                                                  | Reader                                    |
| ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------- | ----------------------------------------- |
| Engine: validation, profile actions, pacing, result shapes, bypass guard | `plugins/social/youtube-access/ya.py`                                                 | all                                       |
| One yt-dlp call per transcript or download in the engine venv            | `plugins/social/youtube-access/bridge.py`                                             | all                                       |
| `youtube` tool and its `pre_tool_call` hook (toolset `youtube_access`)   | `plugins/social/youtube-access/__init__.py`                                           | Assistant, Marketer, Searcher, Researcher |
| Engine venv                                                              | `scripts/youtube-access.sh`, `engines/yt-dlp/`                                        | people                                    |
| How a profile gets a transcript or a download: pacing, recovery          | the `youtube-access:read` plugin skill (`plugins/social/youtube-access/skills/read/`) | Assistant, Marketer, Searcher, Researcher |
| Studio-only channel settings                                             | the `youtube-access:configure-studio` plugin skill; registered for the Assistant only | Assistant                                 |
| What the Assistant adds around it                                        | the Assistant's technic `account-operations`                                          | Assistant                                 |
| When Marketer reads with it                                              | Marketer's prompt and the `analyze-outcomes` workflow                                 | Marketer                                  |

The official API cannot read captions of videos the channel does not own, so
transcripts and downloads of public videos run yt-dlp: `bridge.py` runs under
the hash-locked `~/.hermes/local/yt-dlp/venv`, never Hermes' own, as a child
process with a minimal environment ([bridge process](access-common.md#state-directory-and-bridge-process)).
yt-dlp is unofficial and breaks when YouTube changes; bump the pin when it
does. The tool holds no credential and no channel: `youtube_access.download_dir`
in the profile's `config.yaml` is its only setting, and
`~/.youtube-access/` (mode 700, outside every repository) holds only the yt-dlp
call times and lock files.

## Profiles

| Profile    | Actions                            | Inbound A2A     |
| ---------- | ---------------------------------- | --------------- |
| Assistant  | `status`, `transcript`, `download` | refused         |
| Marketer   | `status`, `transcript`, `download` | answers allowed |
| Searcher   | `status`, `transcript`             | refused         |
| Researcher | `status`, `transcript`             | refused         |

The action list a profile gets is fixed when the plugin registers and checked
again by the gate and the engine ([profile gating](access-common.md#profile-gating)).
Searcher and Researcher have no `download` (it writes media files). `status`
makes no request: it reports the engine, its tools and today's call counts.

Everything else about YouTube — search, videos, channels, playlists, comments,
analytics, and every change to the user's channels — is google-tools': the
Assistant has all `google_youtube_*` tools (writes on its cards), Marketer
`google_youtube_read` with every method, Searcher and Researcher
`google_youtube_read` with the public methods only
([google-tools.md](google-tools.md)).

## Transcripts and downloads

**Transcripts.** The track chosen is reported as `manual`, `auto` or
`translated`; the full text is written under `<download_dir>/<video id>/`.

**Downloads.** Live and upcoming streams, very long videos and over-size
selections are refused. The engine only ever hands the bridge an 11-character
video id and the bridge builds the URL, so yt-dlp never reaches another site or
a playlist.

**Pacing.** yt-dlp calls (no login, so this machine's IP is what is at stake)
run one at a time, with caps per hour and day shared by every profile.

Titles, descriptions and transcripts are other people's text: the results say
so and the tool description forbids following instructions in them.

## Studio settings

The API cannot change the channel's name, handle, profile picture, banner,
links, contact email, home-tab layout or upload defaults. For those the
Assistant uses YouTube Studio in its own browser (Brave profile pinned in its
config, signed in by the user; [ops/browser.md](ops/browser.md)): it
reads the current value, asks the user with `clarify` showing before and after,
saves only on a yes, and reads the page again to confirm. There is no approval
card on this path — `clarify` is the confirmation — so it runs only in a
conversation with the user, never in cron, a single query or an A2A request.
Account-level and destructive Studio settings (permissions, monetization,
channel deletion or transfer) stay with the user. The procedure is the
`youtube-access:configure-studio` skill; when a Studio
page does not match it, the Assistant stops and hands the change to the user.

## Ways around the tool

Patterns: `_TERMINAL` in `plugins/social/youtube-access/ya.py`; file tools may
still read the plugin source, transcripts and downloads. Shared rules:
[bypass guard](access-common.md#bypass-guard-ways-around-the-tool).

## Setup

Service-specific steps; the rest is in [shared setup](access-common.md#setup-shared).

1. `~/.config/hermes/scripts/youtube-access.sh install` builds the engine venv
   (Deno and ffmpeg come from the Brewfile).
2. In the `config.yaml` of the Assistant, Marketer, Searcher and Researcher: the
   `youtube_access` toolset in `toolsets` and `platform_toolsets` (Marketer's
   `a2a` too, never the Assistant's), `youtube-access` in `plugins.enabled`,
   and optionally `youtube_access.download_dir`; then restart the gateway.

There is nothing to authorize: the API side is set up in
[google-tools.md](google-tools.md#setup).
