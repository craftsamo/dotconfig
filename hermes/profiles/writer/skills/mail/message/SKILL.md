---
name: mail-message
description: >-
  Email, a new mail or a reply: holds the inputs and rules for writing, editing
  or analyzing one, with the kernel's procedure for the operation. Not chat
  messages or promotional mail.
version: 2.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, mail, message]
---

<ReadBeforeWork>

When executing this workflow as Writer, require the full `writer-pipeline`
kernel and this workflow in the current context. Load a missing kernel with
`skill_view(name="writer-pipeline")`; a past load or summary is not its body.
Re-evaluate the operation and the selected workflow on each turn and
before a scope-changing action. Reuse bodies still present; reading does not
restart a released unit, expand a grant or replace protected text.
If `skill_view` returns unchanged without the earlier body, use `read_file` on
`${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for the kernel, or the
canonical document under this workflow for its own instructions. Follow
`next_offset` to complete a truncated read; never evade dedup with alternate
paths or artificial ranges. If a required body remains unavailable, stop the
affected action and report it.
A Client reading this workflow for briefing does not execute this procedure or
inherit Writer's role.

</ReadBeforeWork>

# Email

Writer's workflow for one deliverable: an email, a new mail or a reply. It
holds the mail rules for every operation. The kernel's Write, Edit and Analyze
procedures apply; this workflow holds the email's inputs and rules for each
operation.
Apply "Emails" and the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not mail
craft.

## Inputs

What a message adds to the kernel's common inputs, per operation. The channel
is this workflow, so it is not an input. Required inputs are marked.

**Write**

- `recipient` (required): who receives or reads the message; a role or
  relationship can be enough.
- `purpose` (required): what to communicate or request, without inventing the
  sender's decision.
- `context`: the relevant received text or prior exchange; needed when the
  reply depends on it.
- `stance`: the intended accept, decline, defer or other position; clarify when
  it changes the reply.
- `action`: the requested recipient action and its actual deadline or
  destination, if any.
- `state`, `available_actions`: only where the message states an outcome or a
  next step. `state` is the known state of that outcome and what remains
  unknown, required for a state-dependent claim; `available_actions` are the
  known controls, safe recovery paths or contacts, never an action invented to
  fill the message.
- Kernel inputs, as they apply here: `sources` are supplied facts, not
  authority to inspect private registries; `style_reference` is not the
  sender's facts, feelings or promises; `must_keep` covers protected intent,
  qualifiers, identifiers, placeholders and quoted text; `tone` is a voice, not
  a change of stance.

**Edit**

- `recipient`: the recipient role or relationship, where needed; do not look up
  personal records.
- `context`: the relevant prior exchange supplied by the requester.
- `stance`: an explicitly requested new position; otherwise the original
  intent is kept.
- `action`: authorized changes to the requested action, destination or
  deadline.
- `state`, `available_actions`: only where the message states an outcome or a
  next step. `state` is an evidence-backed correction to the stated outcome,
  never an inferred one; `available_actions` are the known controls or
  recovery steps relevant to this edit.
- Kernel inputs, as they apply here: `must_keep` covers protected intent,
  qualifications, the subject and body fields, identifiers and placeholders;
  `tone` keeps the original voice unless a change is requested and does not
  authorize a new commitment; `sources` are the evidence for a factual
  correction or addition.

**Analyze**

- `context`: the relevant exchange; unavailable context limits conclusions.
- Kernel inputs, as they apply here: `focus` is one or more of stated intent,
  tone, ambiguity, commitments, state claims or action guidance; `criteria` are
  the known recipient, purpose, stance and constraints when evaluating fit;
  `sources` are supplied evidence for a state check, not permission to inspect
  registries or systems.

## Emails

Write the body as plain text. Do not assume Markdown or HTML will render:
emphasis, lists and links stay plain text, and a link is written as its full URL.

## Write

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
"next time" as a promise. Promotional mail is not this workflow's; Writer has
no workflow for it.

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

### Message rules

- Recipient and context: a role or relationship is enough to identify the
  recipient; do not require unnecessary personal details, resolve contacts or
  query private registries. Use only the provided relevant context.
- Stance: if a reply's accept, decline or commitment is undecided, ask rather
  than choosing it from the requested tone.
- Outcome and next step: confirm state and available actions only where the
  actual text needs them. If an outcome is unknown, retain that uncertainty. A
  timeout does not prove failure or non-delivery, and an available retry control
  does not prove repeating the action is safe. Do not invent a recovery path.
- Meaning: politeness or warmth must not add an apology, admission, agreement,
  deadline or promise on the sender's behalf. Preserve placeholders exactly
  when required. Do not insert a name, signature or personal experience merely
  to make the text complete.
- Private context: keep sensitive details and unnecessary private context out
  of both the text and the report.
- Fields: separate the actual subject and body from instructions and review
  notes, so a consumer cannot send them as message text. Do not hide review
  notes in HTML comments.
- Check: recipient, requested action and stance match the brief, with no
  unauthorized apology, agreement, promise or changed decision. Unknown
  completion or delivery stays unknown, with no unsupported retry-safety or
  recovery guarantee; a source description is not independent runtime
  verification. Placeholders and identifiers are preserved. Only necessary,
  authorized recipient context is included. The subject and body are
  distinguishable from production and QA notes.
- Report: the channel. Drafting never sends or edits a live message; the
  message was not sent.

## Edit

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

### Message rules

- Fields and stance: identify the editable fields and the protected stance. Do
  not change a refusal to a delay, a possibility to a promise, or uncertainty to
  a definite state for tone.
- Meaning: wording and tone edits do not reopen commitments, responsibility or
  decisions; a requested new stance is kept distinct from a style preference.
  Ask when a correction changes a consequential fact without evidence. Source
  quotations, variables, names and IDs stay exact unless their change is
  explicitly supported and requested. Do not import a style example's feelings,
  experiences, excuses or admissions.
- Outcome and next step: when the message states one, preserve the known and
  unknown parts. Shortening must not turn "result unknown" into "not sent" or
  add a retry that could duplicate an action. Do not verify a real transaction
  to resolve the uncertainty.
- Fields: compare the revision with the original, including untouched fields,
  and keep the body separate from field labels and review notes. Check
  source-backed wording, placeholders, links and qualifications. Use private
  context only as needed.
- Live message: do not send, recall or edit a live or already sent message.
- Check: a politeness edit does not introduce an apology, agreement or promise.
  Intent, negation, conditions, responsibility and uncertain results survive.
  New facts need evidence; an existing control does not establish retry safety.
  Identifiers, placeholders and the subject and body boundaries remain usable
  without sending metadata or notes. Known link text is not proof of a working
  endpoint. A text-only revision does not prove delivery or recipient reaction.
- Report: the channel and the changed fields. Do not imply that any message was
  sent or recalled.

## Analyze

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

### Message rules

- Context: missing context is not proof of intent, blame or a relationship. Do
  not query contacts or private registries.
- Expressed and inferred: separate explicitly expressed requests, commitments
  and uncertainty from possible implications or reader reactions. Do not claim
  to know how the recipient feels, diagnose the sender, or assign unstated
  motives.
- Outcome and next step: when the message states one, distinguish what it
  asserts from what supplied evidence establishes. A timeout does not prove
  non-delivery or retry safety. Do not test an action or inspect a real system.
- Quotation: do not quote private details beyond what the analysis needs or
  leak secrets into the report.
- Reply: do not compose an unsolicited reply, change a system or send anything.
- Check: a message's assertion is not independently verified state. Actual
  delivery, retry safety and recipient reactions remain unverified without
  corresponding evidence. The report needs no new greeting, apology, requested
  action or replacement reply; the original and supplied context remain
  unchanged, and the analysis grants no sending authority.
- Report: the channel. Do not deliver a replacement message or claim the
  recipient's actual reaction, successful delivery, a system diagnosis or a
  sent reply.
