# YouTube access

Transcripts and downloads of public YouTube videos as a tool, run by
[yt-dlp](https://github.com/yt-dlp/yt-dlp) without cookies. The YouTube Data and
Analytics APIs are not here: reads and writes of them are
[google-tools](google-tools.md)' `google_youtube_*` tools, guarded per profile
by its guard. Read this doc when changing the plugin, its pacing or its
download path. Common rules: [access-common.md](access-common.md). Part of the
Hermes design docs — index: [`PROFILES.md`](../PROFILES.md).

## Shape

| Piece                                                                 | Home                                                                                  | Reader                                  |
| --------------------------------------------------------------------- | ------------------------------------------------------------------------------------- | --------------------------------------- |
| Engine: validation, pacing, result shapes, bypass guard               | `plugins/social/youtube-access/ya.py`                                                 | all                                     |
| One yt-dlp call per transcript or download in the engine venv         | `plugins/social/youtube-access/bridge.py`                                             | all                                     |
| `youtube` tool, its `pre_tool_call` hook and the actions of a profile | `plugins/social/youtube-access/__init__.py`                                           | Marketer, Creator, Searcher, Researcher |
| Engine venv                                                           | `scripts/youtube-access.sh`, `engines/yt-dlp/`                                        | people                                  |
| How a profile gets a transcript or a download: pacing, recovery       | the `youtube-access:read` plugin skill (`plugins/social/youtube-access/skills/read/`) | Marketer, Creator, Searcher, Researcher |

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

| Profile    | Actions                            |
| ---------- | ---------------------------------- |
| Marketer   | `status`, `transcript`, `download` |
| Creator    | `status`, `transcript`, `download` |
| Searcher   | `status`, `transcript`             |
| Researcher | `status`, `transcript`             |

Marketer is the plugin's owner
(`plugins.entries.social/youtube-access.settings.owner: marketer`,
[owner](ops/plugins.md#owner-of-a-single-writer-plugin)), and the owner has every
action. The other three are the plugin's readers, whoever the owner is; with no
owner named they alone have the tool. The action list a profile gets is fixed
when the plugin registers and checked again by the gate and the engine
([profile gating](access-common.md#profile-gating)). Searcher and Researcher have
no `download` (it writes media files). `status` makes no request: it reports the
engine, its tools and today's call counts. Nothing for an inbound A2A request, the
reads included.

Everything else about YouTube — search, videos, channels, playlists, comments,
analytics, and every change to the user's channels — is google-tools': Marketer
has all `google_youtube_*` tools (writes on its cards), Searcher and Researcher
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

## Ways around the tool

Patterns: `_TERMINAL` in `plugins/social/youtube-access/ya.py`; file tools may
still read the plugin source, transcripts and downloads. Shared rules:
[bypass guard](access-common.md#bypass-guard-ways-around-the-tool).

## Setup

Service-specific steps; the rest is in [shared setup](access-common.md#setup-shared).

1. `~/.config/hermes/scripts/youtube-access.sh install` builds the engine venv
   (Deno and ffmpeg come from the Brewfile).
2. In the `config.yaml` of Marketer, Creator, Searcher and Researcher: the
   `youtube_access` toolset in `toolsets` and `platform_toolsets`,
   `youtube-access` in `plugins.enabled`, the owner in the plugin's
   `settings.owner`, and optionally `youtube_access.download_dir`; then restart
   the gateway.

There is nothing to authorize: the API side is set up in
[google-tools.md](google-tools.md#setup).
