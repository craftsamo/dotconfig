---
name: sheets-apps-script
description: "Use only when no google-tools Sheets write (`google_sheets_*`) can make a change the user wants in their sheet (an image inside a cell, say) and they agreed to a script for it: a bound Apps Script, written, authorized, run and cleaned up."
version: 2.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [google-sheets, apps-script, browser, consent, exception]
    category: technic
---

# Apps Script exception

Use only when no google-tools Sheets write (`google_sheets_*`) can make the
change (for example an image inside a cell) and the user has agreed for this
sheet. Tell the user first what the tool lacks, and report it afterwards as a
missing op.

Every step that saves or runs code, authorizes a scope or deletes a remote
project is an external write, and the browser shows no plugin card for it. It
is made only in a turn the person started with you, after they approve the
exact action in that chat (what is saved or run, which scope, which project),
never in a `message_agent`, group-chat, Kanban or cron turn: there, say what you
would do and that the person approves it in your own chat.

1. **Write the data with the tool first** and settle tab names and columns.
   The script addresses columns by position, so a later column change means
   running it again.
2. **Write the script as a file** in the job directory: small,
   single-purpose and idempotent. Start its doc comment with
   `@OnlyCurrentDoc`, so the consent screen asks only for "this spreadsheet",
   never Drive-wide access.
3. **Open the bound editor** from the sheet (Extensions → Apps Script) in the
   user's own browser profile. Put the code in through the editor's model
   (`monaco.editor.getModels()[0].setValue(...)`) rather than typing it, and
   save.
4. **Run it.** The first run asks for authorization. Read the scope text
   before approving and continue only if it names the one spreadsheet;
   broader scopes mean the header is missing, so fix it and run again. Never
   type a password or code into the consent flow; if a login page appears,
   load the login-recovery guide the skill index lists for this browser
   profile; if there is none, stop and ask the person.
5. **Verify** with `google_sheets_read`: the `format` method for what was
   set, `snapshot` for how it looks, `values` for values. Load
   `skill_view(name="google-tools:sheets")` for the mechanics.
6. **Clean up.** Close the editor and consent tabs. Tell the user that a
   script project stays bound to the sheet and which scope it holds. Delete
   it (script.google.com → the project whose "open spreadsheet" link has the
   sheet's id, never one picked by name → delete permanently) only after the
   user says so; deletion has no trash. What the script set stays in the
   sheet after the project is gone.
