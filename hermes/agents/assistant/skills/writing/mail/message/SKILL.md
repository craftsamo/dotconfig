---
name: mail-message
description: "Mail message: write, edit or analyze a new mail or a reply yourself, then hand over its text or save it as an unsent Gmail draft; sending stays the user's. Not chat messages or promotional mail."
version: 2.0.0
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

One mail, new or a reply: you write it, edit it or analyze it yourself, in the
user's voice, and check it before it is handed over. The kernel's `<Plan>`,
`<Execute>` and `<QualityAssurance>` frame the job; this workflow holds what a
mail adds.

## Use

Emails are mail the user sends: a new mail, or a reply to one they received.
The operation is one of:

- **Write**: a new mail or a reply from a brief.
- **Edit**: change a mail the user wrote, within what they asked.
- **Analyze**: explain or assess a mail (theirs or one they received) without
  writing a replacement.

**Which context may be read.** Reviewing or editing text the user supplied
uses only that text and what they supplied with it: no lookups. Writing or
answering a reply grounded in the user's own account may read more. When the
user has not supplied enough of the mail, read the relevant part (not the
whole thread) through that account's tools, and settle who wrote, the scope,
the context, what the mail asks and the user's stance with the "Prepare"
section of the `message-reply` technic (`skill_view(name="message-reply")`;
its file is `${HERMES_SKILL_DIR}/../../../technic/message-reply/SKILL.md`),
which resolves the sender in the workspace registry within a scope. The
technic's Safety rules hold: use only the context the reply needs, summarized,
never raw registry records.

Interpreting a received mail with no reply to write stays with that technic.
Chat messages are the `chat-message` workflow. Promotional mail, a newsletter
or any other publication is another agent's work: hand the request to its
owner as the kernel's `<Coordination>` says, in a newly composed, minimal
message that never repeats the user's words verbatim or any private one-to-one
content (messages, mail, contacts).

## Inputs

What the mail needs, per operation. Infer a field the request already answers
before asking; ask what changes the text (a missing stance) through the
kernel's `<UserInteraction>`, and never fill a missing decision yourself.
Required inputs are marked.

Every operation:

- `language`: Japanese unless the request says otherwise; an edit keeps the
  source language unless a change is requested; an analysis is reported in the
  user's language.
- `sources`: supplied facts, numbers and quotations; they do not widen what
  "Which context may be read" above allows.
- `length`: a target or hard limit, with units.

Write and edit:

- `tone`: the voice, in ordinary words; a voice, not a change of stance. An
  edit keeps the original voice unless a change is requested.
- `style_reference`: example wording, never a source of the sender's facts,
  feelings or promises.
- `must_keep`: protected intent, qualifiers, the subject and body fields,
  identifiers, placeholders and quoted text.
- `avoid`: wording or content to leave out.

**Write**

- `recipient` (required): who receives or reads the mail; a role or
  relationship can be enough.
- `purpose` (required): what to communicate or request, without inventing the
  sender's decision.
- `context`: the relevant received text or prior exchange; needed when the
  reply depends on it.
- `stance`: the intended accept, decline, defer or other position; clarify when
  it changes the reply.
- `action`: the requested recipient action and its actual deadline or
  destination, if any.
- `state`, `available_actions`: only where the mail states an outcome or a
  next step. `state` is the known state of that outcome and what remains
  unknown, required for a state-dependent claim; `available_actions` are the
  known controls, safe recovery paths or contacts, never an action invented to
  fill the mail.

**Edit**

- `source` (required): the user's mail, supplied, or the named Gmail draft
  read first.
- `changes` (required): the requested changes and where they apply.
- `scope`: `wording` unless `structure` or `rewrite` is explicitly authorized.
- `recipient`: a role or relationship, where needed; do not look up personal
  records.
- `context`: the relevant prior exchange supplied.
- `stance`: an explicitly requested new position; otherwise the original
  intent is kept.
- `action`: authorized changes to the requested action, destination or
  deadline.
- `state`, `available_actions`: only where the mail states an outcome or a
  next step; `state` is an evidence-backed correction, never an inferred one.

**Analyze**

- `source` (required): the mail to examine.
- `question` (required): what the user wants explained or checked; the mode
  (`describe`, `review` or `compare`) follows from it, and a description need
  not find defects.
- `context`: the relevant exchange; unavailable context limits conclusions.
- `focus`: one or more of stated intent, tone, ambiguity, commitments, state
  claims or action guidance.
- `criteria`: the known recipient, purpose, stance and constraints when
  evaluating fit.

**What the user settles for a mail**

- **Recipients.** To, Cc and Bcc, settled with the user, never guessed from
  the mail read.
- **Subject.** Its own field, settled with the text; a reply needs none
  unless the user wants one.
- **The mail answered.** For a reply, the part the reply needs, taken from
  what the user supplied, or read through its account's tools when that is
  not enough or the reply is saved in its thread; never the whole thread.
- **Signature.** Whether the mail ends with one, and its text, from the user;
  you invent none.
- **Attachments.** Only the files the user names.
- **Where it goes.** The text alone, or a Gmail draft: then which account
  when more than one is set up, and a new draft or a named existing one. For
  a named draft, an edit starts from its text, read first, and the user
  settles what else changes; the rest stays as it is.

## Common rules

- Never invent claims, positions, experiences, decisions or commitments; a gap
  is not filled by fluent prose or a style example. Names, signatures, dates
  and contact details come from supplied facts. An unknown owner, date or
  outcome stays unknown.
- Politeness or warmth adds no apology, admission, agreement, deadline or
  promise the user did not decide. Preserve the sender's stance and their
  uncertainty: a possibility never becomes a promise, a hedge never becomes a
  guarantee.
- Text written as the user or in their name states their conclusions plainly,
  with a needed qualification once, next to the claim it limits. Never invent
  an experience they did not have.
- For Japanese text, `writing-tools:japanese-writing` is the language workflow:
  load it with `skill_view(name="writing-tools:japanese-writing")` before
  drafting or judging. A write follows its 書く route; an edit follows its
  直す・推敲する route and checks the revision with `writing_text_read`
  `method: "compare"` (the revision as `text`, the source as `original`); an
  analysis reports findings, with a diagnosis only when asked. Inspect a
  completed draft with `writing_text_read` `method: "inspect"`, sending the
  subject and body text alone (never notes or labels). The tool is read-only:
  it reads, it never rewrites, and a `not_run` check or a refusal stays
  unverified in the report. Judge each finding as fix, keep with a reason or
  insufficient information, and stop by the skill's convergence rule.
- Private context: keep sensitive details and unnecessary private context out
  of both the text and the report.
- Fields: separate the actual subject and body from instructions and review
  notes, so they can be saved or sent as written. Do not hide review notes in
  HTML comments.

## Emails

Write the body as plain text. Do not assume Markdown or HTML will render:
emphasis, lists and links stay plain text, and a link is written as its full URL.

## Write

Use the actual recipient relationship, purpose and relevant thread context.
A reply must express the sender's chosen stance, not infer acceptance from
a request to sound friendly. Ask only when the missing stance changes the
reply.

Separate the subject and body when a subject is requested or needed for the
new email. Answer the relevant question before adding necessary context or
a known next action. Do not paste the whole earlier thread, require ceremonial
greetings, or add promises, apologies and excuses to soften a refusal.

For example, with an explicit decision to decline an invitation and no reason
or future commitment supplied, a concise refusal is sufficient. Do not add
"next time" as a promise.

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

### Message rules

- Recipient and context: a role or relationship is enough to identify the
  recipient; do not require unnecessary personal details. For a reply
  grounded in the user's account, the excerpt and the scoped sender
  preparation above are the context; otherwise use only the provided text.
- Stance: if a reply's accept, decline or commitment is undecided, ask rather
  than choosing it from the requested tone.
- Outcome and next step: confirm state and available actions only where the
  actual text needs them. If an outcome is unknown, retain that uncertainty. A
  timeout does not prove failure or non-delivery, and an available retry control
  does not prove repeating the action is safe. Do not invent a recovery path.
- Meaning: preserve placeholders exactly when required. Do not insert a name,
  signature or personal experience merely to make the text complete.
- Check: subject and body are extractable without review notes; the decision,
  dates and recipient are faithful to the brief. Compare the subject's
  event or date and the body's decision with the brief, and quote any requested
  reply to show that it asks only the authorized thing; when no reply is
  needed, record that purpose match, not a missing-action defect. Unknown
  completion or delivery stays unknown.
- Report: the channel. The mail is a draft, not a sent email, a delivery
  confirmation or evidence that attachments reached the recipient.

## Edit

Read the complete source, the change request and the thread context. Identify
the authorized scope and the protected text; unspecified content is preserved.
Apply only the requested changes. Preserve the reply's actual
accept/decline/defer stance, conditions, dates and commitments unless a change
is explicitly requested. Do not turn a refusal into a delay, or add "next time"
to make a refusal sound warmer.

Keep quoted source, subject, body and signature boundaries intact. An optional
signature is not permission to invent a person's role or contact details.
Changing tone need not add an apology, reason or promise to follow up. A change
that needs a decision the user has not made stops there and asks.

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
- Outcome and next step: when the mail states one, preserve the known and
  unknown parts. Shortening must not turn "result unknown" into "not sent" or
  add a retry that could duplicate an action. Do not verify a real transaction
  to resolve the uncertainty.
- Check: compare the revision with the original, including untouched fields
  and the protected subject, and re-read the whole mail in context. Each change
  matches the requested fields and scope; a politeness edit introduces no
  apology, agreement or promise. Intent, negation, conditions, responsibility
  and uncertain results survive; quote the changed body alongside the request
  and compare the stance before and after. A no-op report states why the
  existing wording meets the request without new commitments. New facts need
  evidence.
- Live message: never recall or edit a mail already sent. A changed draft
  needs the user's renewed approval of this version.
- Report: the channel and the changed fields.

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
on the available thread; analysis never rewrites: it supplies no replacement
email or new greeting.

### Worked example

Fictional material: subject 「勉強会への参加について」; body 「今回は参加を辞退します。
次回は必ず参加します。」 The supplied intent is a definite refusal with no future
commitment. The user asks whether this draft preserves that stance.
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

### Message rules

- Context: missing context is not proof of intent, blame or a relationship. Do
  not query contacts or private registries: an analysis of supplied text uses
  that text alone.
- Expressed and inferred: separate explicitly expressed requests, commitments
  and uncertainty from possible implications or reader reactions. Do not claim
  to know how the recipient feels, diagnose the sender, or assign unstated
  motives.
- Outcome and next step: when the mail states one, distinguish what it
  asserts from what supplied evidence establishes. A timeout does not prove
  non-delivery or retry safety. Do not test an action or inspect a real system.
- Quotation: keep the minimal quote, the compared stance and the bounded
  consequence in the report; do not quote private details beyond what the
  analysis needs or leak secrets. If the intended stance is unavailable,
  describe the expressed commitment without certifying a mismatch against an
  imaginary brief.
- Check: a mail's assertion is not independently verified state. Delivery,
  retry safety and recipient reactions remain unverified without evidence. The
  report needs no new subject, greeting, apology, requested action or reply
  body.
- Report: the channel and the findings, with interpretation marked as such.

## Quality check

Before the text goes to the user, read the whole candidate and check it
against the brief: scope, purpose, stance and sources. Report each applicable
criterion as checked, unmet or unverified, with the quote or comparison that
shows it, and never upgrade an unverified requirement to a pass. A hard limit
is measured by a method you name, else it stays unverified; rendering,
delivery and the recipient's reaction stay unverified unless real evidence
exists. This is your own review: the user approves the final text.

## Hand off

A request for the text alone ends with copy-ready blocks. An email gets a
separate `text` block for the subject, then the body. Each block holds
exactly the text to paste, with no label, quote marks or notes inside; a long
mail becomes one file delivered by path.

When the user asked for a Gmail draft, show the final mail, get their
agreement, then save it with the `gmail-draft` technic
(`skill_view(name="gmail-draft")`; its file is
`${HERMES_SKILL_DIR}/../../../technic/gmail-draft/SKILL.md`). The save is an
external write: it happens in a turn the person started in a conversation with
you, behind its card (`<Accounts>`). In a turn another agent's `message_agent`
started, a group-chat turn or a Kanban run, save nothing: hand over the text,
say what you would save and where, and that the person approves it in your own
chat. Nothing is sent: sending is a separate request, under
`account-operations`' rule for mail sent in the user's name.

An analysis ends with the report and saves nothing.
