---
name: chat-message
description: >-
  Chat message, usually a reply: holds the rules for writing, editing or
  analyzing one, read with the message leaf for the operation. Not email or
  social posts.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, chat, message]
---

<ReadBeforeWork>

When executing a message leaf's chat rules as Writer, require the full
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

# Chat

Writer's workflow for one deliverable: a chat message, usually a reply. It
holds the chat rules for every operation. The leaf owns the form, Procedure,
QA and Report: `write-message` to draft, `edit-message` to revise,
`analyze-message` to evaluate. This workflow adds the chat rules and does not
repeat the leaf.
Apply the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not chat
craft.

## Write (`write-message`)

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

## Edit (`edit-message`)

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

## Analyze (`analyze-message`)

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
