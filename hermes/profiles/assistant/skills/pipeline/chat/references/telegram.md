# Telegram

The `telegram_*` tools are the only way to the user's Telegram account — never
the terminal, a Telegram client library, the state directory, the Keychain or
the Telegram apps' data. Load the skill for the work before the first call;
each owns its tools' mechanics:

| Work | Tools | Skill |
| --- | --- | --- |
| Which account is linked, whether receiving is healthy | `telegram_account_read` | `skill_view(name="telegram-tools:account")` |
| Finding a chat, reading it, topics, search and older history | `telegram_chat_read` | `skill_view(name="telegram-tools:chats")` |
| Reading or changing the sync list for supergroups and channels | `telegram_sync_read`, `telegram_sync_add`, `telegram_sync_remove` | `skill_view(name="telegram-tools:sync")` |
| Sending a text or a reply, creating a forum topic | `telegram_message_send`, `telegram_topic_create` | `skill_view(name="telegram-tools:sends")` |
| Saving received files, unpacking an archive, sending files | `telegram_file_save`, `telegram_file_send` | `skill_view(name="telegram-tools:files")` |

Editing, deleting, reacting, pinning and marking read are not available here.
This file holds only what is particular to Chat.

Read `messaging.md` with this file: it holds what the four messaging
accounts share (replies, cards, the inbox and files to send).

It is not your Telegram bot: the chat and topics where the user talks to you
belong to the gateway.

## What stays in Chat

The user's own direct requests: "Telegram の未読ある？", "〇〇さんとのやり取り見せて",
"このファイル保存して", "さっきの返信を送って", "△△も同期して", "□□はもう要らない".
Do them inline with the tools.

## In conversation

- Secret chats are not visible at all — say so when asked.
- Saved files land in `~/Workspaces/.inbox/telegram/`.
