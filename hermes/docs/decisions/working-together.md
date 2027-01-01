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
- **In a group chat one agent leads each request**, from its first answer to the
  result ([rooms.md](../ops/rooms.md)). It is the one that answers for what the
  result is for, not the one that makes its largest part.
- **The leader directs, and the others make.** It settles first whether what the
  plan rests on holds, and ends with what can be had there.
- **The person opens a group chat.** An agent names one, with who should be in it,
  for a question that several should weigh.
- **The person's yes is asked in the owner's own chat.** The asker says which
  agent that is, and what to ask it for.
- **Nothing is passed on from a teammate's turn.** The answer would come back in
  a later turn, and the asker would get only the word that somebody else was
  asked.
- **The root agent is asked for nothing**: it owns no work.
- **The `teamwork` plugin holds this**: one section in the prompt of every agent,
  another in its place for a group chat, and a guard that refuses a call from a
  teammate's turn or to the root agent.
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
- With nobody in charge of a group, each member makes its whole part at once: a
  film is finished before it is settled what it has to say, and nobody fits the
  parts together.
- Who speaks next in a group is the runtime's. A prompt that spells out steps is
  obeyed half, and goes stale.
- A leader left to itself has the material made before it knows whether its plan
  holds, makes itself what another member is there for, and stops with nothing to
  show where a step needs the person's yes.
- The section for a group chat holds for any request. Whose field a part is stands
  in the ownership table, and what an agent does in its field in its contract. A
  list of who does what for which request would be a third place, and the first to
  go stale.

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
- Repeat a rule of the sections in a contract, or say in one how to work in a group
  chat ([contracts-say-once.md](contracts-say-once.md)).
- Name an agent, a tool, a service or a kind of request in the section for a group
  chat.
