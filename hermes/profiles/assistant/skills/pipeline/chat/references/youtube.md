# YouTube

Two tools reach YouTube, each for its own part:

- **The `google_youtube_*` tools** (google-tools): what the tools support of
  the YouTube API, a channel's reads and changes alike. Load
  `skill_view(name="google-tools:youtube")` first; it owns the mechanics and
  says what is not offered. Its account rules are in `references/google.md`.
- **The `youtube` tool** (youtube-access): only a video's transcript and
  downloading a video or its audio, which google-tools does not offer. Load
  `skill_view(name="youtube-access:read")` first. Never the terminal, yt-dlp
  or the upstream `youtube-content` helper.

YouTube Studio in the browser is only for the channel settings neither tool
changes (name, handle, picture, banner, links, home tab, upload defaults):
`skill_view(name="youtube-access:configure-studio")`. This file holds only
what is particular to Chat.

Choose the route per operation, as above; a request that needs both (the
week's analytics and a transcript) uses each tool for its own part. Each
plugin skill governs only its part: `google-tools:youtube`'s "do not look for
another route" and `youtube-access:read`'s "only the `youtube` tool" do not
forbid the transcript, download and Studio routes named here, which are
intended, not fallbacks. Never use `youtube` for what `google_youtube_*` does,
and never answer "not offered" for a transcript or a download.

## What stays in Chat

The user's own direct requests: "この動画の字幕を要約して", "先週の再生数は？",
"このタイトルに変えて", "チャンネルの説明を英語でも出して", "このコメントを非表示に",
"ハンドルを変えたい". Do them inline with the tool above (or Studio).

Channel strategy, what to make next, or why a video did (not) travel →
Marketer (`specialist_call(target="marketer", ...)`), which reads the same
channels and analytics. Producing a video, thumbnail or caption file is
creation: promote it through Plan → Execute, then come back here to upload
or set it.

## In conversation

- Long text (a description, keywords, a translation): show the final text in
  chat and get the user's agreement first; the card cuts it.
- A Studio change: one `clarify` per setting, before → after in full.
- Report what changed from the tool result (or the page read back), not
  from what was sent.

Writes need the user present, as `references/google.md` "Approvals" says;
that holds for Studio settings too.
