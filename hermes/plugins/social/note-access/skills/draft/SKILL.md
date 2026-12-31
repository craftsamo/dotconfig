---
name: draft
description: "Use to save an unpublished draft to the user's note account, with images, or to update one: previewing the save card, writing, and reading the result."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [note, note-com, note_access, draft, save]
---

# Saving a note draft

How a finished text gets into note. Reading the user's drafts is in
`note-access:read`, and checking a body's format in
`note-access:check-format`; load both before saving.

## Contract

- **Only the tool, never the browser.** Save with `note`: no typing into
  editor.note.com, and no pasting a draft into the browser to get around a
  refusal.
- **Drafts only.** The tool saves unpublished drafts of the signed-in
  account. It cannot publish, delete, like, follow or comment, and cannot add
  a new embed, file, sound, stock chart or paid line. Those stay the user's,
  in the browser: say so.
- **The card is the one approval.** A draft is private until the user
  publishes it, and they read the whole of it in note's editor. The request
  to save is enough to start: agree nothing before the card.

## Actions

| Need | Action | Requests |
| --- | --- | --- |
| The card a save would show, without saving | `create_draft` / `update_draft` with `preview=true` | 1 |
| Saving | `create_draft` / `update_draft` | 3 + 2 per new image, +1 for a cover |

## Save

1. **Take the text as it is to stand.** Finish it first: what you send is what
   the draft holds. The card shows the draft, the title, the images and only
   the start of the text.
2. **An update replaces the whole title and body.** Read the draft with
   `draft`, edit that Markdown and send all of it back with `base` set to the
   read's `saved` time; a draft saved since is refused, so read it again and
   redo the edit. Keep every `[…](note-block:…)` line where it is: it is an
   embed, file or sound, and dropping the line removes it. `updatable: false`
   (published, scheduled, a paid area, or too long to read whole) means the
   user edits that draft in the browser.
3. **Preview, then save.** `preview=true` runs every check of the save and
   returns its card without saving. Then the same call without `preview`; its
   card (or a standing approval on the account) is the user's remote-save
   consent.
4. **Read the result.**
   - A denial or timeout on the card means nothing was saved. Never retry a
     denied save unchanged.
   - `not saved` means no draft changed. `changed after the approval card` or
     `changed while the images were uploading` means the draft, an image or
     the stored login changed meanwhile: read the draft again, then ask again.
   - `stopped part way` lists what was done: tell the user exactly that.
   - `UNCERTAIN` means read the draft before anything else; never create a
     second draft to recover.
   - On success give the user the `edit_url`. `verified: false` means the
     read-back differed: ask them to look before any further save.

A run where nobody answers a card (one that another agent, a group or a
schedule started, a single query) and a delegated child cannot save: the tool
refuses and says why. Hand over the finished draft, say that the user asks for
the save in this agent's own chat, and look for no other route.

The one exception is a Kanban run: there `create_draft` saves where the user
answered "always" to a new draft of the account beforehand. `update_draft` is
refused there always.

- A card may run again: look in its folder first, and save no draft twice.
- Before a save, note its title there; right after it, its `key` and
  `edit_url` (the `key` alone where it stopped part way).
- Where only the title stands, look among the drafts in note before saving.
- Where the tool refuses, leave the finished draft in the card's folder. Only
  where it says that the save has not been allowed does the summary say how the
  user allows it; report another refusal (an image, the day's requests, the
  login) as what it is.
