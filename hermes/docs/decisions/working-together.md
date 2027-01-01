# An agent finishes alone, and asks a teammate for one thing

Status: in force for every agent of the team
Owner doc: [agents/README.md](../../agents/README.md) "Working together"

## Decision

- **An agent's own tools and own helpers come first.** A second opinion is no
  reason to ask another agent.
- **A teammate is asked for one thing** that only it can make or reach, and that
  comes back within 30 minutes.
- **What another agent has to make goes on a card** of the Kanban board when it
  runs past 30 minutes or takes several steps
  ([kanban.md](../ops/kanban.md)).
- **A change of code goes on a card, whatever it takes:** it is made in a run
  that takes its time and is checked afterwards, and the asker need not wait for
  it.
- **A question for several agents goes to a group chat**, which the person opens
  ([rooms.md](../ops/rooms.md)). The agent says who should be in it. Work is not
  handed out there.
- **The person's yes is asked in the owner's own chat.** The asker says which
  agent that is, and what to ask it for.
- **Nothing is passed on from a teammate's turn.** The answer would come back in
  a later turn, and the asker would get only the word that somebody else was
  asked.
- **The root agent is asked for nothing**: it owns no work.
- **The `teamwork` plugin holds this**: one section in the prompt of every agent,
  and a guard that refuses a call from a teammate's turn or to the root agent.
- **The `kanban-cards` plugin holds the cards**: a section of its own, and a
  guard on who makes a card and what it says
  ([plugins.md](../ops/plugins.md#guards)).

## Why

- The rules are the same for every agent. The contracts are at their length
  limit, and seven copies of a line come to differ.
- A guard stands beside the text because a refused message comes back with what
  to do instead, while a lost answer comes with nothing.
- A card outlasts the asker's turn: its chat stays free, the work goes on when
  the chat is closed, and several cards run side by side.

## Known limit

A turn that a finished background command starts names no asker. There the guard
does not see that a teammate stands behind it, and only the text covers it.

## Do not

- Run a helper as another agent: it would get that agent's logins without its
  contract or memory, and only the tools both have.
- Build a transport of our own beside `message_agent`.
- Put on a card what needs an approval, but for
  [the few saves](../access-common.md#approval-gate) and the
  [runs of OpenCode](../opencode-tools.md#guard) the person allowed beforehand:
  nobody watches its run.
- Give the root agent a card.
- Use the runtime's review and attachments: a review is a card of its own, and a
  file lies in the card's folder, since most agents cannot open the board's.
- Repeat a rule of the section in a contract
  ([contracts-say-once.md](contracts-say-once.md)).
