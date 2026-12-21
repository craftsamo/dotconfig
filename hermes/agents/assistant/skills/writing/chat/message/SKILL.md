---
name: chat-message
description: "Chat message: write, edit or analyze a chat reply or a new chat message yourself, then hand over copy-ready text, or send it through the account's tools when the user says so in their own chat with you. Not email or social posts."
version: 2.0.0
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

One chat message, usually a reply: you write it, edit it or analyze it
yourself, in the user's voice, and check it before it goes out. The kernel's
`<Plan>`, `<Execute>` and `<QualityAssurance>` frame the job; this workflow
holds what a chat message adds.

## Use

Chat messages are what the user sends in a chat (Telegram, Discord, WhatsApp,
Signal or another DM): a reply to one they received, or a new one. The
operation is one of:

- **Write**: a new message or a reply from a brief.
- **Edit**: change a message the user wrote, within what they asked.
- **Analyze**: explain or assess a message (theirs or one they received)
  without writing a replacement.

**Which context may be read.** Reviewing or editing text the user supplied
uses only that text and what they supplied with it: no lookups. Writing or
answering a reply grounded in the user's own account may read more. When the
user has not supplied enough of the exchange, read the relevant excerpt (not
the whole history) through that account's tools, and settle who wrote, the
scope, the context, what the message asks and the user's stance with the
"Prepare" section of the `message-reply` technic
(`skill_view(name="message-reply")`; its file is
`${HERMES_SKILL_DIR}/../../../technic/message-reply/SKILL.md`), which resolves
the sender in the workspace registry within a scope. The technic's Safety
rules hold: use only the context the reply needs, summarized, never raw
registry records.

Interpreting a received message with no reply to write stays with that
technic. A mail is the `mail-message` workflow. A social post, an article or
any other publication is another agent's work: hand the request to its owner
as the kernel's `<Coordination>` says, in a newly composed, minimal message
that never repeats the user's words verbatim or any private one-to-one content
(messages, mail, contacts).

## Inputs

What the message needs, per operation. Infer a field the request already
answers before asking; ask what changes the text (a missing stance, an
ambiguous referent) through the kernel's `<UserInteraction>`, and never fill a
missing decision yourself. Required inputs are marked.

Every operation:

- `language`: Japanese unless the request says otherwise; an edit keeps the
  source language unless a change is requested; an analysis is reported in the
  user's language.
- `sources`: supplied facts, numbers and quotations; they do not widen what
  "Which context may be read" above allows.
- `length`: a target or hard limit, with units, when the chat has one.

Write and edit:

- `tone`: the voice, in ordinary words; a voice, not a change of stance. An
  edit keeps the original voice unless a change is requested.
- `style_reference`: example wording, never a source of the sender's facts,
  feelings or promises.
- `must_keep`: protected intent, qualifiers, identifiers, placeholders, mentions
  and quoted text.
- `avoid`: wording or content to leave out.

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

**Edit**

- `source` (required): the user's text, supplied or read from where they name.
- `changes` (required): the requested changes and where they apply.
- `scope`: `wording` unless `structure` or `rewrite` is explicitly authorized.
- `recipient`: a role or relationship, where needed; do not look up personal
  records.
- `context`: the relevant prior exchange supplied.
- `stance`: an explicitly requested new position; otherwise the original
  intent is kept.
- `action`: authorized changes to the requested action, destination or
  deadline.
- `state`, `available_actions`: only where the message states an outcome or a
  next step; `state` is an evidence-backed correction, never an inferred one.

**Analyze**

- `source` (required): the message to examine.
- `question` (required): what the user wants explained or checked; the mode
  (`describe`, `review` or `compare`) follows from it, and a description need
  not find defects.
- `context`: the relevant exchange; unavailable context limits conclusions.
- `focus`: one or more of stated intent, tone, ambiguity, commitments, state
  claims or action guidance.
- `criteria`: the known recipient, purpose, stance and constraints when
  evaluating fit.

## Common rules

- Never invent claims, positions, experiences, decisions or commitments; a gap
  is not filled by fluent prose or a style example. An unknown owner, date or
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
  message text alone (never notes or labels). The tool is read-only: it reads,
  it never rewrites, and a `not_run` check or a refusal stays unverified in the
  report. Judge each finding as fix, keep with a reason or insufficient
  information, and stop by the skill's convergence rule.
- Match the requested language and distance without inventing emotions,
  agreement, availability or a reason for delay. Do not infer a personal
  relationship from a handle; what the registry says about the sender comes
  only from the scoped `message-reply` preparation, for a reply grounded in the
  user's account. Mentions or links must refer to supplied destinations, not
  guessed accounts.
- For custom chat syntax use the channel's own rules or plain text. Do not
  assume Markdown will render, or use invisible HTML comments for review notes.
- Private context: keep sensitive details and unnecessary private context out
  of both the text and the report.
- Fields: keep the message text separable from instructions and review notes,
  so it can be sent as written.

## Write

Use the supplied relevant exchange, or the excerpt read as "Which context may
be read" allows, and the sender's intended response. Resolve what a pronoun or shorthand refers to when the context supports it;
otherwise ask instead of assigning a meaning. A short answer need not become
an essay, and a long answer need not be split into an unsolicited sequence.

For a reply, draft 1–3 variants (e.g. concise / warm / firm) in the user's
voice, reflecting the interpretation; a new message, or a request for one text,
needs one.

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
- Check: the reply answers the intended turn; recipient, requested action and
  stance match the brief, with no unauthorized apology, agreement, promise or
  changed decision. Unknown completion or delivery stays unknown. Placeholders
  and identifiers are preserved. Quoted context does not disclose unrelated
  private facts. Pair the reply's named topic with the relevant supplied turn
  and compare any action with the sender's request; where two readings remain
  possible, say what context is missing and do not claim to know the
  recipient's reaction.
- Report: the channel, and that the message was not sent unless it was.

## Edit

Read the complete source, the change request and the supplied preceding turn
to retain what the answer refers to. Identify the authorized scope and the
protected text; unspecified content is preserved. Apply only the requested
changes. Shortening may remove redundant wording but must preserve negation,
uncertainty, the requested action and any condition on availability.

Do not infer a closer relationship from a casual tone request or add emotions,
reactions, excuses or promises that were not authorized. Preserve exact
mentions, links and quoted text when protected. Channel conversion requires
actual destination constraints, not guessed Markdown support. A change that
needs a decision the user has not made stops there and asks.

### Craft decisions

Keep one contextual unit that answers the relevant turn and supports action
only when requested. If previous referents compete, name the one established
by supplied context; do not resolve ambiguity from a guess about intent.
Authorized changes may shorten repetition, not erase a condition or add a demand.
If a short informative reply already works, preserve it as a no-op; no greeting
is required. Protect intent and the original conversational distance rather than
standardizing every message into a formal request or cheerful acknowledgement.

For "does this work?" about the user's own draft, the draft is the `source`
and its `changes` are only what keeps it from working for the purpose and
stance the user settled. A draft that already works comes back unchanged, and
the answer is that it works.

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
- Check: compare the revision with the original in context, not only sentence
  by sentence; untouched content stays intact and the new tone does not change
  the response's intent. A politeness edit introduces no apology, agreement or
  promise. Intent, negation, conditions, responsibility and uncertain results
  survive; quote any retained condition or negation. New facts need evidence.
- Live message: never recall or edit a message already sent; deliver the
  revised text only.
- Report: the channel and the changed fields.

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
that fit without a defect; analysis never rewrites: it supplies no replacement
message.

### Worked example

Fictional material: prior turn 「会場は第 2 会議室、開始は 15 時でよいですか。」;
reply 「それで決まりました。」 The supplied intent confirms only the room, not
the time. The user asks whether the reply communicates that limited decision.
Finding: quote 「それで決まりました」 against the two topics in the prior turn.
Mismatch: the reply does not identify the venue-only scope supplied by the sender.
Consequence: a reader could take it as confirmation of both room and start time.
Why: the analysis identifies the referent problem and evidence boundary rather
than claiming the recipient actually misunderstood or composing a clearer reply.

Retain: if the preceding turn instead names only one venue, this short answer
can be adequate; no greeting or extra request is needed to make it polite.
Counterexample: saying 「それ」 definitely means the time chooses a referent that
the wording does not establish, even though the supplied intent is venue-only.

### Message rules

- Context: missing context is not proof of intent, blame or a relationship. Do
  not query contacts or private registries: an analysis of supplied text uses
  that text alone.
- Expressed and inferred: separate explicitly expressed requests, commitments
  and uncertainty from possible implications or reader reactions. Do not claim
  to know how the recipient feels, diagnose the sender, or assign unstated
  motives.
- Outcome and next step: when the message states one, distinguish what it
  asserts from what supplied evidence establishes. A timeout does not prove
  non-delivery or retry safety. Do not test an action or inspect a real system.
- Quotation: findings cite the actual turn, with the minimum quote; do not
  quote private details beyond what the analysis needs or leak secrets.
- Check: a message's assertion is not independently verified state. Delivery,
  retry safety and recipient reactions remain unverified without evidence. The
  report needs no new greeting, apology, requested action or replacement reply.
- Report: the channel and the findings, with interpretation marked as such.

## Quality check

Before the text goes to the user, read the whole candidate and check it
against the brief: scope, purpose, stance and sources. Report each applicable
criterion as checked, unmet or unverified, with the quote or comparison that
shows it, and never upgrade an unverified requirement to a pass. Rendering,
delivery and the recipient's reaction stay unverified unless real evidence
exists. This is your own review: the user approves the final text.

## Hand off

A written or edited message ends with copy-ready blocks, as "Copy-ready
output" below says, and with the interpretation first when it was a reply.
When the user asks "does this work?" about their own draft, answer that first
and give one revised version, or none when the draft already works.

An analysis ends with the report and sends nothing.

**Sending.** Show the final text and get the user's agreement first; send it
only when they tell you to send that text through that account, else the user
sends it. Which account when more than one is set up, and which chat, come
from the user. A WhatsApp, Signal, Discord or Telegram message goes through
that account's tools, under `skill_view(name="account-operations")` and the
kernel's `<Accounts>`: sending needs an account whose own tools can send there
and a turn the person started in a conversation with you, behind its card.
In a turn another agent's `message_agent` started, a group-chat turn or a
Kanban run, send nothing: hand over the text, say what you would send and
where, and that the person approves it in your own chat. Without an account
that can send, hand over the text alone.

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
