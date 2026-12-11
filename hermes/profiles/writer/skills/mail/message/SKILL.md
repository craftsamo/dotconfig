---
name: mail-message
description: >-
  Email, a new mail or a reply: holds the rules for writing, editing or
  analyzing one, read with the message leaf for the operation. Not chat
  messages or promotional mail.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, mail, message]
---

<ReadBeforeWork>

When executing a message leaf's mail rules as Writer, require the full
`writer-pipeline` kernel, this workflow and the leaf for the operation in the
current context. Load a missing kernel with
`skill_view(name="writer-pipeline")`; a past load or summary is not its body.
Re-evaluate the operation, subject and selected workflow on each turn and
before a scope-changing action. Reuse bodies still present; reading does not
restart a released unit, expand a grant or replace protected text.
If `skill_view` returns unchanged without the earlier body, use `read_file` on
`${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for the kernel, or the
canonical document under this workflow for its own instructions. Follow
`next_offset` to complete a truncated read; never evade dedup with alternate
paths or artificial ranges. If a required body remains unavailable, stop the
affected action and report it.
A Client reading a form, reference or workflow for briefing does not execute
this procedure or inherit Writer's role.

</ReadBeforeWork>

# Email

Writer's workflow for one deliverable: an email, a new mail or a reply. It
holds the mail rules for every operation. The leaf owns the form, Procedure,
QA and Report: `write-message` to draft, `edit-message` to revise,
`analyze-message` to evaluate. This workflow adds the mail rules and does not
repeat the leaf.
Apply "Emails" and the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not mail
craft.

## Emails

Write the body as plain text. Do not assume Markdown or HTML will render:
emphasis, lists and links stay plain text, and a link is written as its full URL.

## Write (`write-message`)

Use the actual recipient relationship, purpose and relevant thread context.
A reply must express the sender's chosen stance, not infer acceptance from
a request to sound friendly. Ask only when the missing stance changes the
reply. Names, signatures, dates and contact details come from supplied facts.

Separate the subject and body when a subject is requested or needed for the
new email. Answer the relevant question before adding necessary context or
a known next action. Do not paste the whole earlier thread, require ceremonial
greetings, or add promises, apologies and excuses to soften a refusal.

For example, with an explicit decision to decline an invitation and no reason
or future commitment supplied, a concise refusal is sufficient. Do not add
"next time" as a promise. Promotional mail belongs to Copy, not this channel.

### Craft decisions

Make the subject identify the purpose, then let the opening state the actual
sender stance. Add only context needed to understand that position. If a reply
is requested, specify what answer is needed and include only supplied timing;
otherwise stop without manufacturing a question. A refusal needs no excuse.
If the thread already identifies the invitation, avoid retelling its history.
Use a greeting only when the relationship or requested format benefits from it,
not as a condition of a complete message. Politeness must preserve the decision.

### Worked example

Fictional material: an organizer invited the sender to the 10 月 8 日の勉強会.
The sender declines, wants a polite concise reply with a subject, and supplies
no reason, apology, future commitment, name or signature. No reply is requested.
Draft subject: 「10 月 8 日の勉強会への参加について」
Draft body: 「10 月 8 日の勉強会への参加は辞退いたします。」
Why: the subject identifies the invitation and the body gives the decided
answer. There is no filler context because none is needed to interpret it.
The restrained ending neither reopens the decision nor creates a follow-up.

Retain: a direct refusal already clear in its thread can remain this short.
Counterexample: 「予定が合わないため、次回はぜひ参加します。」 invents both
an excuse and a next-time promise; it is not merely a warmer version.

QA evidence: compare the subject's event/date and the body's refusal with the
brief; quote any requested reply to show that it asks only the authorized thing.
If no reply is needed, record that purpose match, not a missing-action defect.

Sources: local adaptation of [natural-japanese v1.5.0 writing constitution](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md)
and [revision guide](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md):
concrete openings, bounded conclusions and preservation of supplied intention.
These are shared principles, not upstream email manuals; examples are local.

QA: subject/body are extractable without review notes; the decision, dates and
recipient are faithful to the brief. The file is a draft, not a sent email,
delivery confirmation or evidence that attachments reached the recipient.

## Edit (`edit-message`)

Preserve the reply's actual accept/decline/defer stance, conditions, dates and
commitments unless a change is explicitly requested. Do not turn a refusal
into a delay, or add "next time" to make a refusal sound warmer.

Keep quoted source, subject, body and signature boundaries intact. An optional
signature is not permission to invent a person's role or contact details.
Changing tone need not add an apology, reason or promise to follow up.

### Craft decisions

Use authorized changes to clarify the subject's purpose or bring the actual
sender stance forward; do not rebuild every email into the same sequence.
If structure is editable, put only necessary context after the answer and a
specific requested reply last, if any. A wording-only edit preserves field order.
Protect intent when trimming courtesy: a refusal remains a refusal, not a delay.
If the source already communicates the decision clearly, a no-op is valid.
Do not repair a perceived lack of warmth with an invented excuse or next-time promise.

### Worked example

Fictional material: subject 「勉強会への参加について」 is protected. The body is
「今回の勉強会につきましては、参加を辞退させていただきたく存じます。」
The request authorizes shortening the body while keeping a polite, definite
refusal. No reason, apology, future commitment or requested reply is supplied.
Revision body: 「今回の勉強会への参加は辞退いたします。」
Why: the revision removes the extended courtesy construction without changing
the sender's decision. The subject is returned unchanged in the complete draft.
No missing context needs to be invented to justify the refusal.

Retain: if the body already reads 「今回の勉強会への参加は辞退いたします。」,
return a no-op rather than a synonym swap. Counterexample: 「今回は難しいですが、
次回は参加します。」 adds a promise that the authorized edit does not permit.

QA evidence: quote the changed body alongside the request, compare the stance
before/after, and confirm the protected subject and untouched fields. A no-op
report states why the existing wording meets the request without new commitments.

Sources: local adaptation of [natural-japanese v1.5.0 writing constitution](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md)
and [revision guide](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md):
supported emphasis, preserved intention and selective rewriting with keep as default.
These are shared principles, not upstream email manuals; examples are local.

QA: each change matches the requested fields/scope; protected intent remains
the same. Review notes are not part of the sendable body. A revised draft is
not an edit to a previously sent email and needs renewed approval if changed.

## Analyze (`analyze-message`)

Identify what the text explicitly asks, accepts, declines, promises or leaves
open. Use the supplied thread context and quote the passages supporting a
reading. A polite formula is not proof of enthusiasm, intent to comply or blame.

Compare tone or clarity against the stated recipient/purpose when relevant;
do not require private relationship records for a bounded wording question.
Distinguish likely interpretations from facts about the sender or recipient.

### Craft decisions

Trace the subject's purpose to the actual sender stance in the opening, then
inspect whether context is necessary and any requested reply is specific.
If reviewing fit, quote the relevant words, compare supplied intent/evidence,
identify the mismatch and explain its possible consequence. Do not turn a
polite refusal into evidence of an excuse, hidden enthusiasm or a future promise.
If no reply is needed, its absence is not a defect. Keep conclusions conditional
on the available thread; analysis supplies no replacement email or new greeting.

### Worked example

Fictional material: subject 「勉強会への参加について」; body 「今回は参加を辞退します。
次回は必ず参加します。」 The supplied intent is a definite refusal with no future
commitment. The requester asks whether this draft preserves that stance.
Finding: quote 「次回は必ず参加します」 as the unsupported commitment; the brief
authorizes declining this invitation but supplies no next-time promise.
Consequence: the recipient could reasonably expect future attendance, so this
clause changes the commitment rather than merely softening the refusal.
Why: the finding joins exact wording to the supplied criterion and explains
the mismatch without asserting the recipient's actual feelings or drafting a reply.

Retain: 「今回は参加を辞退します。」 matches the supplied stance; identify that
supported passage rather than inventing an apology requirement.
Counterexample: calling the sender evasive from a short refusal invents motive;
describing a possible reading must not become a psychological verdict.

QA evidence: retain the minimal quote, the compared stance and the bounded
consequence in the report. If the intended stance is unavailable, describe the
expressed commitment without certifying a mismatch against an imaginary brief.

Sources: local adaptation of [natural-japanese v1.5.0 writing constitution](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md)
and [revision guide](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md):
concrete evidence, preserved intention and selective rather than blanket criticism.
These are shared principles, not upstream email manuals; examples are local.

QA: the report answers the question without diagnosing people or fabricating
a hidden motive. It needs no new email subject, greeting, apology or reply
body. Do not rewrite or send the email while explaining it.
