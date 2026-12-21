---
name: gmail-draft
description: "Use to save an accepted email as an unsent Gmail draft, or to replace one, and to prove what the draft holds. How each Gmail tool is called is google-tools:gmail."
version: 2.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [gmail, mail, draft]
    category: technic
---

# Gmail draft

The `mail-message` workflow owns what the mail says and to whom. This skill
owns saving it as a Gmail draft and proving what was saved. How each call is
made is the plugin skill's: load `skill_view(name="google-tools:gmail")`
before the first call; it is not repeated here.

## Contract

- **Only a draft.** The save makes or replaces an unsent draft; sending is a
  separate request, under `account-operations`.
- **Only the accepted mail.** The subject and the body are the text the user
  accepted from your `mail-message` workflow; a wording change goes back
  through that workflow, never edited here.
- **Plain text.** The body is saved as written, without `html`.
- **Only in the person's turn.** The save is an external write: it runs in a
  turn the person started in a conversation with you, behind its card. In any
  other turn, hand over the text and say that the person approves the save in
  your own chat.

## Before saving

1. The user asked for the mail as a Gmail draft; the save asks through its
   card, as `account-operations` says for a write.
2. Which account when more than one is set up, and a new draft or the named
   one to replace. A replacement holds the whole draft again
   (`google-tools:gmail` "Drafts"), so every recipient, attachment and the
   reply link the user did not ask to change are taken from the draft as
   read; when one cannot be given again (an attachment with no file in the
   upload folders, a reply whose answered mail cannot be named), stop and
   ask.
3. What the `mail-message` workflow settled: the recipients, the subject, the
   attachments and, for a reply, the mail answered.

## Save

Create the draft, or replace the named one, with those and the accepted
body; record the `draft_id` it returns.

## Prove it saved

1. Read the saved draft and compare its subject, recipients, body and
   attachments with the accepted mail, and for a reply that the draft sits in
   the answered mail's thread.
2. A clipped body proves only what it shows, and what the read does not
   return is not proved: report both as unverified.
3. Report `draft-created`, `draft-replaced`, `save-uncertain` or `blocked`,
   with the `draft_id`, what was compared and what stays unverified.

## Recovery

After an error or a timeout, follow the plugin skill's drafts rules, and save
again only when the user says so, as `account-operations` says after an
uncertain outcome; when several drafts could be the one, stop and ask.
