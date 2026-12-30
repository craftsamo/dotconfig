# What an agent writes as a skill waits for the person

Status: in force
Owner doc: [docs/ops/skills.md](../ops/skills.md) "Skills"

## Decision

- **The approval is on in every profile.** `skills.write_approval` is true in
  the root home and in every agent, and the validator refuses a configuration
  without it. A skill an agent writes, changes or deletes takes effect once the
  person has accepted it in that agent's chat. The work that wrote it is not
  held up.
- **Only `skill_manage` writes a home's skills.** The mandatory
  `skill-topology` guard refuses the file tools and a literal shell write
  there, which do not ask the approval.
- **One alert a day says what waits**, for every profile together. It is the
  text of a script, sent to the phone; no model writes it.
- **A skill that was accepted stays.** Hermes counts it as the person's, so the
  curator, which archives unused skills an agent made by itself, leaves it
  alone.
- **Memory is not held**, but for what the review after a conversation would
  correct or remove: Hermes keeps that waiting by itself, and the alert names it
  too.

## Why

- The request is the approval
  ([approvals-by-reversibility.md](approvals-by-reversibility.md)), and nobody
  requested this. After a turn with many tool calls Hermes reviews the
  conversation by itself, and the prompt of that review expects most to end in
  a skill update.
- A skill changes how the agent works in every later conversation, and nothing
  shows that it did. Unread, the directory fills with rules drawn from a single
  occurrence, often of a single project, and an agent emptied of its skills on
  purpose fills itself again.
- The answer can wait, which a card's cannot: no work stands still for it.
- Hermes announces nowhere what that review leaves waiting, so without the
  alert a write would wait in one of the homes until someone looked there.
- The Inbox takes the run of a model only. A model would spend a turn each day
  on repeating a list, and would read text that may come from a page another
  agent had opened. The alert's text stays readable in the app as well, and
  the answer is given in the writing agent's chat, not in reply to the alert.
- A memory entry is a line in a file of bounded size that the agent keeps
  correcting. Holding each one would ask the person about every conversation.

## Do not

- Turn the approval off in one profile to be rid of its alerts:
  `/skills approval off` writes that into the profile's configuration, and the
  validator fails. Reject what waits instead.
- Open `skills/learned/` to the file tools again to save an agent a step.
- Take the guard for a sandbox. A program run in a terminal can still write a
  skill, and that one is active at once.
