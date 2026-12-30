# A question is asked where it can be read

Status: in force for every agent
Owner doc: the kernels' `<UserInteraction>` or `<Intake>`, Engineer's contract;
[ops/plugins.md](../ops/plugins.md) for `guards/clarify-context`

## Decision

- **What the person must read first is the reply that ends the turn**: a plan, a
  draft, options that need explaining, a file. The question stands below it in
  plain words.
- **A question card stands alone.** `clarify` is for a question that its own text
  and choices say in full. It opens with what it is about, on a line of its own,
  and the guard refuses one that does not.
- **No agent relies on text beside a tool call** to show the person something.

`scripts/tests/test_question_cards.py` holds the agents' texts to it, and to the
tool of the pinned runtime.

## Why

- Two things surely reach the person: the final reply, and what a tool is
  called with. Newer Claude models hand much of what they write beside a tool
  call back as a thinking block, cut down to a summary
  ([progress updates](https://platform.claude.com/docs/en/build-with-claude/thinking/progress-updates)),
  and no documented setting makes it text. The model takes its outline for shown,
  and the person gets "shall I write from this outline?" alone.
- A question holds a text and choices, and the runtime drops any other argument
  without a word: a plan put into a field the tool does not have is lost, and
  nothing fails.
- A card shows plain text and closes after `agent.clarify_timeout`. A reply
  renders its formatting, carries files and waits.

## Rejected

- **A field for the matter, patched into the runtime.** It is one more patch in
  the runtime's gateway to carry over every re-pin, and an app that does not know
  the field can show it only on the card.
- **The whole plan on the card.** The person has a few minutes to read it, as
  plain text.
- **Telling the model more firmly to write beside the call, or refusing a call
  with no text beside it.** The model has written the text and cannot see that it
  was lost, so it repeats the call.
