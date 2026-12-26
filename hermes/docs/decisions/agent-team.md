# The profiles become a team of independent agents

Status: in force
Owner doc: agents/README.md

## Decision

- Every profile is an independent agent that owns one domain end to end. It
  takes requests directly in its own Bot Chat in Hermes Mobile, runs its own
  workflows and makes its own external-service writes behind its own approval
  cards. The owners per domain and the capability each one holds are in
  `agents/README.md` and `agents/ownership.yaml`.
- A write has exactly one owner. Another agent may read a service where its
  domain needs the evidence, but never writes there: it asks the owner, and the
  person answers the owner's card in the owner's chat.
- Agents work together through upstream's own mechanisms: `message_agent`
  between Bot Chats for a request answered within 30 minutes, a direct
  conversation with the owner for longer work, group chats for short
  discussions, and Kanban only for preparation that needs no approval.
  `specialist-call`, its resident runner and the Assistant's commissioning and
  mirror workflows are not carried over.
- The Assistant is the secretary: the person's own communication, records and
  money, and the split of a request that spans several domains. It accepts no
  other domain's work on the person's behalf.
- The team is rebuilt, not moved piece by piece: it is designed first, built
  beside the live setup without changing it, tried in a separate Hermes root,
  filled with the old profiles' state through an explicit map, and switched
  over at once. Every agent keeps its profile name (`engineer` is new) and
  starts from a fresh home; the old homes leave the root as the recovery point.
- Work memory is divided by domain, and every agent keeps a user-profile memory
  seeded from the Assistant's.

## Why

- Upstream treats a profile as an agent: an isolated home with its own chat,
  routines and memory, shown in one roster with teammates who message each
  other. A front door that relays every request duplicated each specialist's
  workflow on the Assistant (the commissioning and mirror shelves) and made the
  Assistant's prompt and skills carry every domain.
- An approval card belongs to the chat that raises it. A card raised inside
  another agent's request waits five minutes in a chat the person may not have
  open, `clarify` there reaches only a person attached to it, and a Kanban run
  can neither show a card nor ask. So the owner writes in a turn the person
  started in a conversation with it (its Bot Chat, another app chat or the
  CLI), where they read what they approve. The guards refuse a write in a turn
  an automatic door started (`human_gate.automatic_turn`: a bot-authored
  delivery, a group-chat member, a Kanban or cron run, a webhook or API-server
  run, inbound A2A). Known gap: a door the runtime adds later is not
  recognized and passes as a person's turn; the re-pin checklist
  ([AGENTS.md](../../AGENTS.md) "After `hermes update`") covers it, and every
  agent's kernel (its operating contract where it has none) carries the rule.
  The turns Hermes starts by itself in the agent's own chat are no door that
  check names. In the three the runtime marks (`kanban_wake`,
  `process_notification`, `delegation_result`) it finds nobody present, and a
  guarded write is refused; in the others (a delivered cron report, `/loop`,
  `/goal`, a heartbeat) a write still raises its card, which the person answers
  in that chat. The OpenCode writes go without that card, so their guard
  refuses all of these turns and lets through only the person's input and a
  run's own notice ([opencode-tools.md](../opencode-tools.md) "Guard"). The one
  exception to the rule: a write inside a mandate the person approved on its
  own card runs in the scheduled job it was made for (a scheduled reduce too),
  and no other automatic turn uses it.
- `message_agent` waits 30 minutes for the answer; after that the sender stops
  waiting and the reply stays in the recipient's chat. A production that runs
  longer is a conversation with its owner, whose reply reaches the phone from
  that chat.
- Two sets of agents in one root would share one roster and one Bot Mode
  switch, and the live gateway serves a new home within 30 seconds, so the new
  team is tried in its own root and switched over in one step that can be
  undone by moving the old homes back.
- Approvals, grants and mandates are never migrated on a cutover: what they
  authorized is approved again on the new owner's cards.

## Do not

- Give a second agent the write side of a capability that has an owner, or let
  an agent carry out another domain's write because the person asked it in the
  wrong chat: it hands the request to the owner.
- Bring back a relay that makes one agent the only way to reach another, or a
  transport of our own beside `message_agent`, group chats and Kanban.
- Make an external write in a turn another agent started, in a group-chat turn
  or in a Kanban run, even where the runtime could show a card there; only a
  turn the person started in a conversation with the agent writes.
- Name a profile kept in the private overlay in this repository; its row in the
  ownership table says only that the overlay sets it.
