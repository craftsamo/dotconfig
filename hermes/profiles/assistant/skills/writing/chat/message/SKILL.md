---
name: chat-message
description: "Chat message: settle, commission and accept a chat reply or a new chat message with Writer, then hand over copy-ready text, or send it when the user says so. Not email or social posts."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["chat", "message", "writing"]
---

<ReadBeforeWork>

Re-evaluate the workflow when the request, mode or deliverable changes, including within a turn.
Reuse full-body instructions only while present in the current context, not a past load or summary.
When the kernel body is missing, load:

```text
skill_view(name="assistant-pipeline")
```

These dependencies also apply to direct entry. Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md`.
Recover this workflow and its own references from ${HERMES_SKILL_DIR} likewise.
Follow next_offset until the whole required document is available; do not invent alternate paths or ranges to evade dedup.
If the required instructions remain missing, stop the affected action and report it, never infer a pass.

</ReadBeforeWork>

# Chat

Writer type `message` (channel `chat`) · QA `prose` · one chat message,
usually a reply.

Every chat job also requires the `writer-commissioning` technic: load
`skill_view(name="writer-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/writer-commissioning/SKILL.md`). It
holds what every writing job shares; this workflow holds what a chat message
adds, in Plan and in Execute.

## Use

Chat messages are what the user sends in a chat (Telegram, Discord,
WhatsApp, Signal or another DM): a reply to one they received, or a new one;
revising or assessing a chat message the user wrote is this workflow too,
with an edit or an analysis through Writer's `chat-message` workflow.
Commission it (write, edit or analyze) with `channel: chat`: Writer then
applies its chat rules.

Before a reply, settle who wrote, the scope, the context, what the message
asks and the user's stance with the "Prepare" section of the `message-reply`
technic (`skill_view(name="message-reply")`; its file is
`${HERMES_SKILL_DIR}/../../../technic/message-reply/SKILL.md`). The
technic's Safety rules hold for the brief too: Writer gets only the context
the reply needs, summarized, never raw registry records.

Interpreting a received message with no reply to write stays with that
technic in Chat. A mail is the `mail-message` workflow and an X post the
`x-post` workflow; any other social post has no Writer workflow, so the
Assistant writes it itself, following the section "When no Writer workflow
serves the deliverable" of `writer-commissioning`.

## Client decisions

Beyond what every writing job settles:

- **The message answered.** For a reply, the brief carries the part of the
  exchange the reply needs, taken from what the user supplied, or read
  through its account's tools when that is not enough; never the whole
  history.
- **Variants.** For a reply, Writer drafts 1–3 variants (e.g. concise /
  warm / firm) in the user's voice, reflecting the interpretation.
- **The user's own draft.** For "does this work?" about a draft the user
  wrote, Writer edits it: the draft is the edit's `source`, and its `changes`
  are only what keeps the draft from working for the purpose and stance the
  user settled. A draft that already works comes back unchanged.
- **Where it goes.** The text alone, for the user to send, or sent by you
  when the user says so, a reply or a new message alike: then which account
  when more than one is set up, and which chat. Sending needs an account
  whose own tools can send there; without one, the text alone.

## Acceptance

Beyond the acceptance of `writer-commissioning`, a written or edited message
comes back as exactly the text to send, one per variant, and a reply answers
the message it names with the stance the user settled; an analysis comes
back as a report with no replacement message.

## Hand off

A written or edited message ends with copy-ready blocks, as "Copy-ready
output" below says. When the user asks "does this work?" about their own
draft, answer that first and give one revised version. When Writer's edit
left the draft unchanged, the answer is that it works, with no revised
version.

**Never send on your own.** The user approves the final text; send it only
when they tell you to send that text through that account, else the user
sends it. A WhatsApp, Signal, Discord or Telegram reply the user tells you
to send goes through that account's tools, under
`skill_view(name="account-operations")`.

An analysis ends with the accepted report and sends nothing.

## Copy-ready output

The user copies a reply straight into another app, so each variant must copy
cleanly with one tap:

- Put every variant in its own fenced block tagged `text`, holding exactly
  the text to send — no label, quote marks, notes or placeholders inside.
  Label it on the line above (`**A — concise**`) and add any one-line note
  below the block.
- Keep the message's own line breaks, emoji and punctuation; no Markdown
  inside the block (it would be pasted literally).
- If the text itself contains three backticks, fence it with four.
- Put the interpretation first, the variants after it, and nothing between a
  label and its block.
- Keep variants short enough to fit the reply; a long reply becomes one file
  delivered by path instead.

````markdown
**A — concise**

```text
Thanks, Alex. Understood — let's keep the page live until Friday and talk about the plan on Monday.
```

**B — warm**

```text
Thanks for the update, Alex, and no worries at all. Let's keep the page live until Friday; I'd love to hear what you think we should change on Monday.
```
````
