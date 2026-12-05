# WhatsApp

The `whatsapp_*` tools are the only way to the user's WhatsApp accounts —
never `wacli` or the package's CLI in the terminal, the state directory, the
`~/.wacli` store, WhatsApp Desktop's data or WhatsApp Web. Load the skill for
the work before the first call; each owns its tools' mechanics:

| Work | Tools | Skill |
| --- | --- | --- |
| Which accounts are paired, whether the sync service is healthy | `whatsapp_account_read` | `skill_view(name="whatsapp-tools:account")` |
| Finding a chat, reading it, searching, older history | `whatsapp_chat_read`, `whatsapp_history_backfill` | `skill_view(name="whatsapp-tools:chats")` |
| Counting chats or replies over a period | `whatsapp_chat_read` | `skill_view(name="whatsapp-tools:count-activity")` |
| Finding a contact, checking whether a number is on WhatsApp | `whatsapp_contact_read` | `skill_view(name="whatsapp-tools:contacts")` |
| Sending a text or a reply | `whatsapp_message_send` | `skill_view(name="whatsapp-tools:sends")` |
| Saving received files, unpacking an archive, sending files | `whatsapp_file_save`, `whatsapp_file_send` | `skill_view(name="whatsapp-tools:files")` |
| Marking read, archiving, muting, pinning, reacting, editing or deleting the user's own message | `whatsapp_chat_mark`, `_archive`, `_mute`, `_pin`, `whatsapp_message_react`, `_edit`, `_delete` | `skill_view(name="whatsapp-tools:actions")` |

Grants are not available here. This file holds only what is particular to
Chat.

Read `messaging.md` with this file: it holds what the four messaging
accounts share (replies, cards, the inbox and files to send).

## Which account

Load `skill_view(name="whatsapp-accounts")` before choosing an account: it
names each account, what it is for and any account-specific technic to load.
Unsure which one a request means → ask; never search every account to guess.

## What stays in Chat

The user's own direct requests: "WhatsApp で何か来てる？", "このお店とのやり取りを
要約して", "この写真を保存して", "この番号って WhatsApp 使ってる？", "これを送って",
"このチャット既読にして". Do them inline with the tools.

## In conversation

- There are no send mandates: a send that repeats every day still asks each
  time.
- Actions only on the user's word, and only on the chat or the message they
  named.
- Saved files land in `~/Workspaces/.inbox/whatsapp/<account>/<chat>/<message>/`.
