---
name: x-draft-article
description: "Use only when the person asked, in a turn they started with you, for an X Article draft they created to be finished in your own browser's editor. Nothing is ever published."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [x, twitter, x-article, browser]
    category: technic
---

# Finishing an X Article draft in the browser

One of the two exceptions to the rule that the browser stays off x.com (the X
reads go through the x-tools tools), beside post drafts
(`skill_view(name="x-draft-post")`). It writes into the person's account, so the
conditions are strict.

- Read first, write second. Load `skill_view(name="x-tools:posts")` for the
  mechanics of the x-tools read tools (`x_post_read`, …): reading the person's own
  posts before drafting in their voice, and proving after the save that nothing
  went out. The account comes from the person; never write a handle into a skill
  or a note of the job.
- Publishing, scheduling, posting, replying, liking, following, DMs and account
  pages stay the person's, whatever the page offers.
- A browser step is not a way around a tool limit. Anything the x-tools read tools
  can read goes through those tools.
- The browser is your own identity, nobody else's. Where it is not set up yet (no
  identity, or the editor is not signed in), stop, say that Writer's browser is not
  set up yet and who has to sign it in, and end the save there: never open or ask
  for another agent's browser, and never sign in or type credentials yourself.

## When

- **Only on request.** The person asked, in a turn they started with you, for a
  specific X Article draft to be finished or edited in the editor: an edit URL, or
  a draft they name. A teammate's `message_agent` turn never saves. Writing or
  revising an article otherwise ends with the Markdown and images delivered to the
  person, who pastes them. For a new Article, the person creates the empty draft
  and hands over its edit URL.
- **Exact consent, risk disclosed.** The person approved the exact text and images
  for this draft before you open the editor (autosave writes at once). X's
  automation rules prohibit scripting the website and draft work is not a stated
  exception: say so once per job and record the person's decision, as a risk they
  accept, not X's permission. A challenge or CAPTCHA goes to the person. Record the
  consent, with the person's approving message, in the job's `report.md`.
- **Stop at a saved draft.** Never press publish or schedule, and never change the
  audience or paid settings. Open nothing else on x.com (timeline, profile,
  notifications, account pages).
- **Report the edges.** Say what changed, what was left alone, any wrong insertion
  and how it was reverted, and what you could not verify.

## Before opening X

1. **One canonical source.** Keep the title, headings, body, source URLs and any
   comparison table as pipe rows in one local Markdown file, with the figure
   markers in Writer's one form: `[[image:id]]` and `[[embed:id]]` on lines of
   their own, each ID's record in `<draft-stem>.production.md` (source file or
   URL, alt text, caption). The editor's own placeholder text, such as a
   bracketed `IMAGE:` line, is not a marker of the source. Strip the H1 (it goes
   into the title field) and `## ` from headings for paste. Omit blank separator
   lines unless the author wants visual spacers: X supplies paragraph margins, and
   empty blocks look double-spaced.
2. **The markers map to editor steps by ID.**
   - `[[image:id]]` is one inline image: the file its record names, placed where
     the marker stands, and the marker's text deleted when the image is in.
   - `[[embed:id]]` is one post embed: `挿入 → ポスト` with the post URL its record
     names, and the marker's text deleted.
   - `[[table:id]]` is a table whose data is still missing: it has no editor step,
     so the save stops and goes back to the piece.
   - A marker with no record, or a record with no file or URL, stops the save too:
     a figure is never invented here.
3. **Expected state.** From that file compute the non-empty prose lines, the
   heading list, the marker list by ID with its file and order, and each table's
   cell matrix. These become the reload assertions.
4. **The live draft outranks the file.** If the author edited the draft after the
   file was written, the live draft is the source of truth.

## The editor

X's article editor is Draft.js, not a textarea:

- Images and tables are atomic blocks; pasted newlines become text blocks.
- Whole-body paste keeps the characters but drops inline bold, italic and links.
- A DOM-only selection or `document.execCommand` can change the visible DOM
  without updating Draft's state, so autosave restores the old text or acts on a
  stale block. Prefer native clicks and keys through CDP.
- Two hidden `input[data-testid="fileInput"]` inputs exist. The inline-media one
  has `video/mp4` in its `accept`; the image-only one replaces the cover.
  Rediscover inputs for every upload instead of caching node ids.
- Subheadings carry the class `longform-header-two`.
- Preview counts the cover as an image, and X may proxy a 1600×900 image to a
  smaller 16:9 size; check aspect ratio, count and rendering, not source pixels.

## Open and freeze

1. Open the edit URL with your own browser profile, then check `page_info()`: a
   blank or different tab is a navigation issue, not a corrupt draft; a page that
   shows no signed-in account is the stop of the contract above, not something to
   fix by signing in.
2. Snapshot the **whole** draft before any change: ordered block text, type and
   HTML, headings and lists, media identity and order, table cells, and inline
   bold, italic and link ranges. Diff it against the previous snapshot and freeze
   every changed span; the author may have edited past the spot they mentioned.
3. Keep one editor tab as the only writer for the whole task.

## Choose the smallest mutation

Edit one paragraph or one figure in place when that is the request. Rebuild the
body only when most of the prose actually changed: whole-body paste discards
inline formatting.

### A paragraph span

1. Find the exact first and last target text nodes. Use DOM Range geometry only to
   measure caret coordinates.
2. `click_at_xy(x, y)` at the start caret. Scroll and remeasure the end, then
   Shift-click it with `cdp('Input.dispatchMouseEvent', ...)` (`modifiers=8`,
   `button='left'`, `clickCount=1`, pressed and released).
3. Read `getSelection()` and require the exact text and endpoints; abort if it
   differs. Coordinates measured before a scroll are not reusable.
4. Dispatch one bubbling, cancelable `ClipboardEvent('paste')` to the focused
   editor whose `DataTransfer` carries escaped `text/html` (for example one `<p>`)
   and `text/plain`. If the editor rejects it, do not fall back to whole-body plain
   text.
5. Read the result back at once: only the authorized span changed, the neighbours
   and retained emphasis are intact.

### One image

1. To replace, scope `メディアを削除` to that inline-image block only, then re-read
   the block sequence: deletion can leave an empty block and change block ids.
   Re-find later targets by content and neighbours.
2. Place the caret natively. After a paragraph: a collapsed range at its last text
   node, then one Enter. Before a heading: click its first character, then
   Command+ArrowLeft (`modifiers=4`), Enter, ArrowUp. Check the selection before
   going on.
3. `button[aria-label="メディアを追加"]` → the `role=menuitem` whose text is `メディア`
   → `DOM.setFileInputFiles` on the inline-media input, with the file the marker's
   record names.
4. Wait for the image, then read the blocks immediately before and after it. An
   upload can land after a heading it belonged before; if so, remove only that
   image and reinsert. One image at a time.
5. Do not retry on a single DOM-count timeout: uploads can finish late. Reload and
   count first, or the image is duplicated.

### Rebuilding the body

1. **Clear without a hidden tail.** Delete every inline image and every native
   table through its own block control first; only then select all and delete.
   Atomic blocks end a select-all range, leaving the old version below the new
   one. Confirm the selection started in the body, not the title, and that the body
   is empty before pasting.
2. **Paste as blocks.** Grant clipboard access and paste through Chromium's
   command; one bulk `Input.insertText` puts the article into a single block:

   ```python
   cdp('Browser.grantPermissions', origin='https://x.com',
       permissions=['clipboardReadWrite', 'clipboardSanitizedWrite'])
   js('(async()=>{await navigator.clipboard.writeText('+json.dumps(body)+');return true})()')
   cdp('Input.dispatchKeyEvent', type='keyDown', key='v', code='KeyV',
       modifiers=4, commands=['Paste'])
   cdp('Input.dispatchKeyEvent', type='keyUp', key='v', code='KeyV', modifiers=4)
   ```

   Then check the first and last lines, a plausible block count, every marker and
   raw table row once, and a title field holding only the title.
3. **Headings.** For each heading, scroll its block into view, click it, open the
   block-style menu and choose `小見出し`; verify the class. A programmatic range
   alone can format an older block.
4. **Markers.** For each `[[image:id]]` and `[[embed:id]]` in order: walk the
   marker block's text nodes with `TreeWalker(NodeFilter.SHOW_TEXT)`, select first
   to last node, delete, confirm it is gone, then insert the media or the post
   embed its record names, as above. Selecting only the first text node leaves most
   of a split marker behind.
5. **Native tables.** A pasted pipe table stays raw text. At its position choose
   `挿入 → 表` with the exact rows (header included) and columns, open
   `ブロックを編集`, set the dialog's textarea to the full pipe table and press
   `更新`. Verify the whole cell matrix, then remove the raw rows: select from the
   first row's text node to the last row's and send a real Backspace through CDP.
   Check every block that starts and ends with `|`, not just the header.

## Prove it saved

1. Watch the visible save status change to a fresh saved state; elapsed time is not
   proof.
2. Issue a real `cdp('Page.reload')` (same-URL SPA navigation is not a reload) and
   assert in the editor: exact title; ordered headings with no empty heading
   blocks; every canonical prose line; inline-media count and order; each table's
   cell matrix; no `[[image:` or `[[embed:` text and no `^\|.*\|$` rows; no
   unintended empty blocks; inline formatting and lists unchanged against the
   snapshot outside the edited span; the intended ending.
3. Open Preview and repeat the structural checks. Capture the opening and each
   changed figure or table at native scale with `print(capture_screenshot())` and
   look at them: DOM checks miss oversized gaps, clipped headers and unreadable
   wrapping.
4. Check nothing went out: `x_post_read` with `method: "timeline"` and the handle
   the person gave shows no new post or Article of this title. One that did is the
   incident below.
5. Close every target you opened. Report the exact scope completed: a finished
   introduction is not a deployed article.

## Recovery

- After an error, read the reloaded state before acting again. A paste or upload
  may already have landed; replaying it duplicates. Where the reload cannot tell
  what landed, report `save-uncertain` and do not retry blindly.
- Cmd+Z right after a wrong insertion is the cheapest revert; confirm it against
  the block snapshot.
- A target that stalls after a file chooser or long input: stop mutating it, close
  every stale editor target so two Draft sessions cannot overwrite each other's
  autosaves, open the edit URL once in a fresh session and continue from the
  server-saved blocks.
- If the browser harness is the stalled layer but its browser is alive, a bounded
  direct-CDP repair may use the profile's current `DevToolsActivePort` and the
  target's `webSocketDebuggerUrl`; never assume a fixed port. Reload and verify
  afterwards.
- An unexpected publication or other public effect is an incident: stop, report
  the URL and what you know, keep the evidence, and let the person decide. Never
  delete or repost silently.
- Keep recovery proportional: fix the failed boundary, and stop building editing
  tools once the needed operation works.
