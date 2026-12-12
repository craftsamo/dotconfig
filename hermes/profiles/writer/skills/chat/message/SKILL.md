---
name: chat-message
description: >-
  Chat message, usually a reply: holds the inputs and rules for writing,
  editing or analyzing one, with the kernel's procedure for the operation. Not
  email or social posts.
version: 2.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, chat, message]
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

# Chat

Writer's workflow for one deliverable: a chat message, usually a reply. It
holds the chat rules for every operation. The kernel's Write, Edit and Analyze
procedures apply; this workflow holds the chat message's inputs and rules for
each operation.
Apply the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not chat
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

## Write

Use only the supplied relevant exchange and the sender's intended response.
Resolve what a pronoun or shorthand refers to when the context supports it;
otherwise ask instead of assigning a meaning. A short answer need not become
an essay, and a long answer need not be split into an unsolicited sequence.

Keep the reply's purpose visible. Match the requested language and distance
without inventing emotions, agreement, availability or a reason for delay.
Do not infer a personal relationship from a handle or consult contact records.
Mentions or links must refer to supplied destinations, not guessed accounts.

For custom chat syntax use the provided channel rules or plain text. Do not
assume Markdown will render, or use invisible HTML comments for review notes.

### Craft decisions

Build one contextual unit the recipient can understand and, if requested, act
on: name the topic, give the answer, then the specific request if there is one.
If several previous referents make 「それ」 ambiguous, name the supported one.
Do not repeat a noun merely to lengthen an already clear adjacent reply.
Keep short informative replies short; no greeting or demand is required.
If there are independent tasks, separate them only within the released scope;
do not scatter a condition and its action across disconnected messages.

### Worked example

Fictional material: colleagues discussed both a venue and a meeting time.
The sender has decided on the venue only: 第 2 会議室. The purpose is to tell
the colleague that decision in one sentence; no action or time is supplied.
Draft: 「会場は第 2 会議室に決まりました。」
Why: naming the venue resolves which topic was decided, while the short
sentence conveys the complete update without inventing a meeting time.
The decision is informative; a command would add work the sender never asked for.

Retain: if the immediately preceding question names one venue, an unambiguous
short answer can stay short rather than repeating the whole exchange.
Counterexample: 「それでお願いします。予約もお願いします。」 leaves the
referent unclear and adds an unauthorized reservation request in this example.

QA evidence: pair the reply's named topic with the relevant supplied turn and
compare any action with the sender's request. State missing context when two
readings remain possible; do not claim to know the recipient's reaction.

Sources: local adaptation of [natural-japanese v1.5.0 writing constitution](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md)
and [revision guide](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md):
concrete grounding, useful emphasis and selective wording rather than expansion.
These are shared principles, not upstream chat manuals; examples are local.

QA: the reply answers the intended turn and preserves stance. Quoted context
does not disclose unrelated private facts. A warm rewrite cannot add a promise
to take action, and drafting never sends or edits a live chat message.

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

Use the original and supplied preceding turn to retain what the answer refers
to. Shortening may remove redundant wording but must preserve negation,
uncertainty, the requested action and any condition on availability.

Do not infer a closer relationship from a casual tone request or add emotions,
reactions, excuses or promises that were not authorized. Preserve exact
mentions, links and quoted text when protected. Channel conversion requires
actual destination constraints, not guessed Markdown support.

### Craft decisions

Keep one contextual unit that answers the relevant turn and supports action
only when requested. If previous referents compete, name the one established
by supplied context; do not resolve ambiguity from a guess about intent.
Authorized changes may shorten repetition, not erase a condition or add a demand.
If a short informative reply already works, preserve it as a no-op; no greeting
is required. Protect intent and the original conversational distance rather than
standardizing every message into a formal request or cheerful acknowledgement.

### Worked example

Fictional material: the prior exchange discusses both a room and a meeting time.
The source is 「それで決まりました。」 The sender confirms that only the venue
is decided, 第 2 会議室, and authorizes replacing the unclear referent. No action
is requested, and the time is not decided. All other meaning must remain intact.
Revision: 「会場は第 2 会議室に決まりました。」
Why: the named topic and supplied room remove ambiguity without claiming that
the time is settled or asking the colleague to reserve anything.
The edit fixes one reading problem rather than expanding the conversation.

Retain: when the prior turn has only one clear referent, 「それで決まりました。」
can be a no-op. Counterexample: 「第 2 会議室を予約しておきます。」 changes a venue
decision into the sender's commitment to act, not just a clearer reference.

QA evidence: compare the replaced referent against the supplied turn and the
authorized clarification. Quote any retained condition or negation; confirm that
no extra action or greeting was inserted merely to make the revision longer.

Sources: local adaptation of [natural-japanese v1.5.0 writing constitution](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md)
and [revision guide](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md):
concrete grounding and selective edits that preserve supplied intention.
These are shared principles, not upstream chat manuals; examples are local.

QA: compare the revision in context, not only sentence by sentence. Untouched
content stays intact and the new tone does not change the response's intent.
Do not send, recall or edit a live message; deliver the revised text only.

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

Explain the words and their possible contextual reading. Flag missing context
when pronouns, shorthand or timing change the interpretation; do not recover
an imaginary conversation or resolve a sender through private records.

State what is explicitly expressed separately from possible emotional tone or
implied expectations. A short answer alone does not prove anger, rejection or
intimacy. A description need not propose a better response.

### Craft decisions

Ask whether the text forms one contextual unit the recipient can understand
and, if requested, act on. If previous referents compete, quote the shorthand
and name the competing topics only from supplied turns, not imagined history.
For a review, connect quote, evidence, mismatch and possible consequence; missing
context can leave ambiguity unresolved rather than establish a wrong answer.
A short informative reply needs no demand or greeting. Description can explain
that fit without a defect; analysis must not supply a replacement response.

### Worked example

Fictional material: prior turn 「会場は第 2 会議室、開始は 15 時でよいですか。」;
reply 「それで決まりました。」 The supplied intent confirms only the room, not
the time. The requester asks whether the reply communicates that limited decision.
Finding: quote 「それで決まりました」 against the two topics in the prior turn.
Mismatch: the reply does not identify the venue-only scope supplied by the sender.
Consequence: a reader could take it as confirmation of both room and start time.
Why: the analysis identifies the referent problem and evidence boundary rather
than claiming the recipient actually misunderstood or composing a clearer reply.

Retain: if the preceding turn instead names only one venue, this short answer
can be adequate; no greeting or extra request is needed to make it polite.
Counterexample: saying 「それ」 definitely means the time chooses a referent that
the wording does not establish, even though the supplied intent is venue-only.

QA evidence: include the minimum relevant turns, state the intended scope and
show which interpretation the words permit. Where context is missing, label the
limit instead of inventing earlier messages or claiming the sender is angry.

Sources: local adaptation of [natural-japanese v1.5.0 writing constitution](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md)
and [revision guide](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md):
concrete grounding, bounded interpretation and selective attention to real issues.
These are shared principles, not upstream chat manuals; examples are local.

QA: findings cite the actual turn and distinguish interpretation from certainty.
Comparisons use both supplied messages. The report does not draft a response,
change a message or assert the recipient's actual reaction.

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
