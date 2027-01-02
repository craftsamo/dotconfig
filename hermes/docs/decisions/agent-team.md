# Hermes runs a team of independent agents

Status: in force
Owner doc: agents/README.md

## Decision

- Every profile is an independent agent that owns one domain end to end. It
  takes requests directly in its own Bot Chat in Hermes Mobile, does the work
  itself and makes its own external-service writes behind its own approval
  cards. The owners per domain and the capability each one holds are in
  `agents/README.md` and `agents/ownership.yaml`.
- A write has exactly one owner. Another agent may read a service where its
  domain needs the evidence, but never writes there: it says which agent does,
  and the person asks for the write in the owner's chat and answers its card
  there.
- Agents work together through upstream's own mechanisms: `message_agent`
  between Bot Chats for a request answered within 30 minutes, a card of the
  Kanban board for longer work that waits for no approval, and group chats for a
  request that several build together ([working-together.md](working-together.md)).
- The Assistant is the secretary: the person's own communication, records and
  money, and the split of a request that spans several domains. It accepts no
  other domain's work on the person's behalf.
- A change of the team is tried in a separate Hermes root, beside the live setup
  without changing it.
- Work memory is divided by domain, and every agent keeps a user-profile memory
  of its own.

## Why

- Upstream treats a profile as an agent: an isolated home with its own chat,
  routines and memory, shown in one roster with teammates who message each
  other. One agent that relays every request to the others was tried: it held a
  copy of each one's procedure, and its prompt and skills carried every domain.
- An approval card belongs to the chat that raises it. A card raised inside
  another agent's request waits five minutes in a chat the person may not have
  open, `clarify` there reaches only a person attached to it, and a Kanban run
  can neither show a card nor ask. So the owner writes in a turn the person
  started in a conversation with it (its Bot Chat, another app chat or the
  CLI), where they read what they approve. The guards refuse a write in a turn
  an automatic door started (`human_gate.automatic_turn`: a bot-authored
  delivery or a `hermes chat -q` that a command of another turn ran, a
  group-chat member, a Kanban or cron run, the report of a card, a webhook or
  API-server run, inbound A2A). Known gap: a door the runtime adds later is not
  recognized and passes as a person's turn; the re-pin checklist
  ([AGENTS.md](../../AGENTS.md) "After `hermes update`") covers it, and every
  agent's operating contract carries the rule.
  Of the turns Hermes starts by itself in the agent's own chat, one is a door
  that check names: a card's report (`kanban_wake`), whose text another agent
  wrote. The rest are none. In the two others the runtime marks
  (`process_notification`, `delegation_result`) it finds nobody present, and a
  guarded write is refused; in the others (a delivered cron report, `/loop`,
  `/goal`, a heartbeat) a write still raises its card, which the person answers
  in that chat, or runs on an answer they kept for its target
  ([approval-tiers.md](approval-tiers.md), and a package's own rule, such as
  [Substack's](../substack-tools.md#writes-approval-and-standing-answers)). Three
  exceptions to the rule. A write inside a mandate the person approved on its own card
  runs in the scheduled job it was made for (a scheduled reduce too), and no other
  automatic turn uses it. Engineer sends a branch of its own with its pull request
  to the person's own repositories whoever asked: nothing lands by it, the tool reads
  what leaves, and a number a day holds it
  ([engineer-works-itself.md](engineer-works-itself.md)). And an agent makes
  [a few saves](../access-common.md#approval-gate) in a Kanban run that no other door
  started, itself and not through a delegated child, where the person answered "always"
  for such a save on its approval in their own chat with it: each makes something new
  that the person goes on with, a private draft or a note in their own tracker
  (`plugins/_shared/card_saves.py`, a table in code, since an agent may edit its own
  settings). Beside these saves, an agent with the OpenCode tools starts, goes on
  with, answers and stops runs of OpenCode in a Kanban run or a cron run, where the
  person answered "always" for such a call, with a number of new runs a day
  ([opencode-tools-plugin.md](opencode-tools-plugin.md)).
- `message_agent` waits 30 minutes for the answer; after that the sender stops
  waiting and the reply stays in the recipient's chat. A production that runs
  longer is a card, whose report starts a turn in the chat that made it.
- Two sets of agents in one root would share one roster and one Bot Mode
  switch, and the live gateway serves a new home within 30 seconds, so a change
  of the team is tried in its own root.
- An approval, a grant or a mandate belongs to the agent whose card made it:
  another agent asks on a card of its own.

## Do not

- Give a second agent the write side of a capability that has an owner, or let
  an agent carry out another domain's write because the person asked it in the
  wrong chat: it names the owner, and what to ask it for.
- Make one agent the only way to reach another by relaying through it, or add a
  transport of our own beside `message_agent`, group chats and Kanban.
- Make any other external write in a turn another agent started, in a group-chat turn
  or in a Kanban run, even where the runtime could show a card there; only a
  turn the person started in a conversation with the agent writes. The exceptions
  above stand, a Kanban run's OpenCode runs beside its saves included, and the
  table of saves takes no entry that rewrites, deletes, publishes, schedules or
  sends.
- Name a profile that an overlay adds; its row in the ownership table here says
  only that an overlay sets it.
