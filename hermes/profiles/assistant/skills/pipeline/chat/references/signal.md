# Signal

The `signal_*` tools are the only way to the user's Signal account — never
`signal-cli` or `signal-tools-cli` in the terminal, the
`~/.local/state/signal-tools` state or Signal Desktop's data. Load the skill
for the work before the first call; each owns its tools' mechanics:

| Work | Skill |
| --- | --- |
| Which account is linked, whether receiving is healthy | `skill_view(name="signal-tools:account")` |
| Finding a chat, reading it, searching what people wrote | `skill_view(name="signal-tools:chats")` |
| Finding a contact, checking whether a number is on Signal | `skill_view(name="signal-tools:contacts")` |
| Sending a text or a reply | `skill_view(name="signal-tools:sends")` |
| Saving files someone sent, unpacking an archive, sending files | `skill_view(name="signal-tools:files")` |

Editing, deleting and reacting are not available here. This file holds only
what is particular to Chat.

Read `messaging.md` with this file: it holds what the four messaging
accounts share (replies, cards, the inbox and files to send).

## What stays in Chat

The user's own direct requests: "Signal で何か来てる？", "山田さんとのやり取りを
要約して", "この写真を保存して", "この番号って Signal 使ってる？", "これを送って". Do
them inline with the tools.

## In conversation

- A send that fails as `stale` changed after the card was shown (the text, a
  file or the chat): show the user the new state and send again only if they
  still want it.
- Saved files land in `~/Workspaces/.inbox/signal/`.
