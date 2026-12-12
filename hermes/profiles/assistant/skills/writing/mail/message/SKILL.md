---
name: mail-message
description: "Mail message: settle, commission and accept a new mail or a reply with Writer, then hand over its text or save it as a Gmail draft; sending stays the user's. Not chat messages or promotional mail."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["mail", "message", "writing"]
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

# Email

Writer type `message` (channel `email`) · QA `prose` · one mail, new or a
reply.

Every email job also requires the `writer-commissioning` technic: load
`skill_view(name="writer-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/writer-commissioning/SKILL.md`). It
holds what every writing job shares; this workflow holds what an email adds,
in Plan and in Execute.

## Use

Emails are mail the user sends: a new mail, or a reply to one they received;
revising or assessing a mail the user wrote is this workflow too, with an
edit or an analysis through Writer's `mail-message` workflow. Commission
Writer's `mail-message` workflow (write, edit or analyze) with
`channel: email`: Writer then applies its mail rules, which keep the body
plain text.

Before a reply, settle who wrote, the scope, the context, what the mail asks
and the user's stance with the "Prepare" section of the `message-reply`
technic (`skill_view(name="message-reply")`; its file is
`${HERMES_SKILL_DIR}/../../../technic/message-reply/SKILL.md`). The
technic's Safety rules hold for the brief too: Writer gets only the context
the reply needs, summarized, never raw registry records.

Interpreting a received mail with no reply to write stays with that technic
in Chat. Chat messages are the `chat-message` workflow. Promotional mail has
no Writer workflow: the Assistant writes it itself, following the section
"When no Writer workflow serves the deliverable" of `writer-commissioning`.

## Client decisions

Beyond what every writing job settles:

- **Recipients.** To, Cc and Bcc, settled with the user, never guessed from
  the mail read.
- **Subject.** Its own field, settled with the text; a reply needs none
  unless the user wants one.
- **The mail answered.** For a reply, the brief carries the part the reply
  needs, taken from what the user supplied, or read through its account's
  tools when that is not enough or the reply is saved in its thread; never
  the whole thread.
- **Signature.** Whether the mail ends with one, and its text, from the user;
  Writer invents none.
- **Attachments.** Only the files the user names.
- **Where it goes.** The text alone, or a Gmail draft: then which account
  when more than one is set up, and a new draft or a named existing one. For
  a named draft, Writer's edit starts from its text, read first, and the user
  settles what else changes; the rest stays as it is.

## Acceptance

Beyond the acceptance of `writer-commissioning`, a written or edited mail
comes back with the subject and the body as separate fields, the body in
plain text, and a reply answers the mail it names with the stance the user
settled; an analysis comes back as a report with no replacement mail.

## Hand off

A request for the text alone ends with copy-ready blocks. An email gets a
separate `text` block for the subject, then the body. Each block holds
exactly the text to paste, with no label, quote marks or notes inside; a long
mail becomes one file delivered by path.

When the user asked for a Gmail draft, save the accepted mail with the
`gmail-draft` technic (`skill_view(name="gmail-draft")`; its file is
`${HERMES_SKILL_DIR}/../../../technic/gmail-draft/SKILL.md`). Nothing is
sent: sending is a separate request, under `account-operations`' rule for
mail sent in the user's name.

An analysis ends with the accepted report and saves nothing.
