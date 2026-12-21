---
name: x-draft-post
description: "Use only when the person asked, in a turn they started with you, for an X post or thread to be saved as a draft in your own browser. Nothing is ever published."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [x, twitter, post-draft, browser]
    category: technic
---

# Saving an X post draft in the browser

One of the two exceptions to the rule that the browser stays off x.com (the X
reads go through the x-tools tools), beside the Article editor
(`skill_view(name="x-draft-article")`). It writes into the person's account, so
the conditions are strict.

- Read first, write second. Load `skill_view(name="x-tools:posts")` for the
  mechanics of the x-tools read tools (`x_post_read`, …): reading the person's own
  posts before drafting in their voice, and proving after the save that nothing
  went out. The account comes from the person; never write a handle into a skill
  or a note of the job, and never take the x-tools reading account (a separate
  sub-account) for the person's.
- Publishing, scheduling, posting, replying, liking, following, DMs and account
  pages stay the person's, whatever the page offers.
- A browser step is not a way around a tool limit. Anything the x-tools read
  tools can read goes through those tools.
- The browser is your own identity, nobody else's. Where it is not set up yet (no
  identity, or the composer shows no signed-in account), stop, say that Writer's
  browser is not set up yet and who has to sign it in, and end the save there:
  never open or ask for another agent's browser, and never sign in or type
  credentials yourself.

## When

- **Only on request, only approved text.** The person asked, in this conversation
  with you, for a post (or a thread) to be saved as a draft, and approved the exact
  text and media, the account and whether it is a new draft or a replacement of a
  named one. A teammate's `message_agent` turn never saves. Approval of an outline
  or a local file alone is not that consent. Opening the composer can autosave, so
  the consent comes first.
- **Disclose the account risk once per job.** X's
  [automation rules](https://help.x.com/en/rules-and-policies/x-automation)
  prohibit scripting the website, and per-post approval or work that stops at a
  draft is not a stated exception. Say so and record the person's decision; it is a risk they
  accept, not X's permission. A challenge or CAPTCHA goes to the person.
- **Stop at a saved draft.** Never press Post, Reply, schedule, or change the
  audience or who can reply. Open nothing else on x.com (timeline, profile,
  notifications, messages, account pages). A thread, a long post or media
  combinations need their own check of what the composer actually offers; do not
  assume them from an ordinary text draft.
- **Report the edges.** What was saved, where to find it, what was not verified.

## Before opening X

1. Keep the approved text, every media file (by its path and size, and a hash
   where a tool can give one: you have no terminal) and the target (new, or the
   named draft to replace) in the job's `report.md`, with the person's approving
   message.
2. For a replacement, open the draft list first and record the current text of the
   named draft: if it changed since the person approved, ask again.

## Save

1. Open the composer in your own browser profile and check `page_info()` shows the
   account the person named. Keep one composer tab as the only writer for the job;
   reselect it by target id before every action.
2. Enter only the approved text and media. Read back the whole text, line breaks,
   links and the attachment order before saving. A wording change goes back into
   the piece through its workflow, never edited here.
3. Find the composer's actual save-as-draft action (closing the composer offers it
   today; check the current UI rather than assuming). Never click an ambiguous
   button to find out what it does.
4. Record the draft as soon as it appears in the list; drafts have no stable public
   id, so keep enough of the text and attachment facts to match it unambiguously.
   Never add a marker to the text to make it findable.

## Prove it saved

1. Reload, open the account's draft list (not browser history) and open the same
   draft. Compare the whole text and every attachment with the approved version.
2. Check nothing went out: `x_post_read` with `method: "timeline"` and the handle
   the person gave shows no new post with this text. One that did is the incident
   below.
3. A local composer cache is not a server-side draft, and drafts may not follow the
   person to other devices or the app: say so. If server persistence cannot be told
   apart, report `save-uncertain`, not success.
4. Close every target you opened.

## Recovery

- After an error or a timeout, read the draft list before acting again; the save
  may already have landed. Never create a second draft to recover, and never
  delete one as cleanup. Report `save-uncertain` where the list cannot tell, and
  do not retry blindly.
- Several drafts match: stop and ask which one.
- An unexpected post, reply or other public effect is an incident: stop, report the
  URL and what you know, keep the evidence, and let the person decide. Never delete
  or repost silently.
