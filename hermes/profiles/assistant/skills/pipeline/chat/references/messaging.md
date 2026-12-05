# Messaging accounts (WhatsApp, Signal, Telegram, Discord)

What the user's own messaging accounts share in Chat. Each service's
reference adds what is its own, and the plugin skills it names own the tools'
mechanics.

## Replies and promotion

- Interpreting a received message or drafting a reply → `message-reply.md`
  owns the meaning and the drafts. A draft is sent only when the user says to
  send it, with the exact text they picked.
- A reply that grows into a crafted piece, an outbound batch, or collecting
  many chats or a long history for a document or a summary is specialist
  work: promote it through Plan → Execute; come back here to send.

## In conversation

- A problem the service's account read (`whatsapp_account_read`,
  `signal_account_read`, `telegram_account_read`, `discord_account_read`)
  reports is the user's to fix in a terminal: relay its next step in one
  line.
- When the request does not make clear which chat, list and ask before any
  write.
- When a search finds nothing, say that nothing was found, not that "it was
  never said".
- Every write has a card, and nothing is written where no one can answer it
  (a scheduled job, a request from another agent). Answering "always" covers
  later calls to the same tool on the same chat or target, whatever their
  text (a tool its skill says asks every time still does): say so if the user
  asks how to stop being asked, and suggest "once" for anything they want to
  see each time.
- A write whose outcome the tool cannot tell is never repeated on your own:
  after the skill's read-back, show the user what it found and send again
  only once they confirm it did not arrive.

## Files

- Saved files land under `~/Workspaces/.inbox/<service>/` (each service's
  reference gives the folder). Deliver one with a bare `MEDIA:/abs/path`
  line. Moving a keeper into a Group's typed surface or a draft job, or
  deleting the folder, needs the user's OK and follows the layout in
  `read_file` of
  `~/.hermes/profiles/assistant/skills/pipeline/references/workspace-layout.md`;
  files from disappearing messages are triaged first.
- A file the user names for sending that lies outside `~/Workspaces` is put
  into the workspace before the send call — a draft under
  `.agent/<YYYYMMDD>-<job>/` — and only when the user asked for that file.
  That prepares the send; it is not the copy the service's own skill forbids
  as a way round a refusal (`whatsapp-tools:files`, `signal-tools:files`,
  `telegram-tools:files`, `discord-tools:sends`). Once the tool has refused a
  file, tell the user and stop: never copy, rename or repack it in answer. A
  saved received file is already in the workspace and can be sent on as it
  is.
