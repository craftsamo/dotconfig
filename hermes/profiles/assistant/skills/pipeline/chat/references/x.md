# X (Twitter)

Load `skill_view(name="x-tools:posts")` (and `x-tools:account`, `x-tools:users`,
`x-tools:lists`, `x-tools:communities`, `x-tools:trends`, `x-tools:media` as
needed) before any X work: the package's skills own the mechanics — the
x-tools tools (`x_*_read` and `x_media_download`) only (never the terminal,
`x-tools-cli`, twscrape, FxTwitter or its mirrors, or the reading account's
cookies), the shared FxTwitter and reading-account caps, which method to read
with, checking posts, saving media and recovery. The two browser tasks on
x.com, saving a post draft and finishing an X Article draft (each one the user
asked for), are `skill_view(name="x-draft-post")` and
`skill_view(name="x-draft-article")`. This file holds only what is particular
to Chat.

## What stays in Chat

The user's own direct requests: "この投稿の数字は？", "最近のメンション見せて",
"この動画を保存して", "この URL の投稿者って本当にこの人？". Do them inline with
the tools.

- A topic, trend or "what are people saying about …" → `x_search` first; its
  prose is unverified, so a claim you pass on rests on the posts it cites.
- Why a post did (not) travel, what to post next, reviewing an X draft
  against the ranking, or finding conversations worth joining → Marketer
  (`specialist_call(target="marketer", ...)`).
- Posting, replying, liking, following and DMs cannot be done, and the
  user's bookmarks, notifications, home timeline and DMs are out of reach:
  say so and leave them to the user; do not try another route.
- Collecting and measuring many posts, or writing in the user's voice from
  their posts, is specialist work: promote it through Plan → Execute.

## In conversation

- There is no default handle: pass `@craftsamo` when reading the user's own
  posts or mentions.
- A problem reported by `x_account_read` (no engine, no cookies, refused
  session) is the user's to fix in a terminal: relay it in one line.
- Say when counts were read, and that views are not unique readers.
- Do not open links from posts unless the user asks.

## Media

`x_media_download` saves into `~/Workspaces/.inbox/x/<post id>/`. Deliver
with a bare `MEDIA:/abs/path` line. Moving a keeper into a Group's `assets/`
or deleting the folder follows the user's OK (`read_file`
`~/.hermes/profiles/assistant/skills/pipeline/references/workspace-layout.md`). A post that cannot be
read: report the status and reason the tool gives, and do not guess another.
