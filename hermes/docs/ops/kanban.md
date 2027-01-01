# The Kanban board

Hermes design docs — index: [`../../PROFILES.md`](../../PROFILES.md).

Agents hand each other long work as cards on the board, so the chat that asked
stays free and several cards run side by side
([decision](../decisions/working-together.md)). A card's run is the agent it
names, with its own model, memory, tools and guards. Nobody watches it, so it
does nothing that needs an approval, but for what you allowed beforehand:
[a few saves](../access-common.md#approval-gate) of something new, a private
draft or a note in your own tracker, once you answered "always" on the approval
of such a save in the owner's own chat. An agent with the OpenCode tools also
drives its runs on a card, once you answered "always" on such a call, with a
number of new runs a day ([opencode-tools.md](../opencode-tools.md#guard)). An
"always" on one of these approvals counts for cards too, wherever you gave it:
answer "once" where a card must not make that save or call. Removing the entry
from the agent's `command_allowlist` takes it back.
Who may make a card and what a card says: [plugins.md "Guards"](plugins.md#guards).

## Limits

| Limit                           | Set in                                              |
| ------------------------------- | --------------------------------------------------- |
| 3 cards running at once         | root config, `kanban.max_in_progress`               |
| 1 an agent                      | root config, `kanban.max_in_progress_per_profile`   |
| the agents that take cards      | root config, `kanban.dispatch_profiles`             |
| 3 hours at most a card          | [`kanban-cards`](../../plugins/guards/kanban-cards) |
| 20 cards a day made by an agent | `kanban-cards`                                      |

`max_in_progress` counts every board. The cap per agent, and the lock that
keeps two running cards out of one folder, count one board, so there is one.

## Seeing the cards

- **Webapp**: the Kanban page. It is off until you turn it on under
  Capabilities ▸ Plugins, in each browser.
- **A chat**: ask an agent about the board.
- **Terminal**: `hermes kanban list`, then `hermes kanban show <id>`,
  `hermes kanban runs <id>` (its attempts) and `hermes kanban log <id>`.

## Stopping and resuming

```sh
hermes config set kanban.max_spawn 0    # start no card
hermes config unset kanban.max_spawn    # go on
```

The dispatcher reads it at its next tick, with no restart, and running cards go
on. Run it without `-p`: it writes the root `~/.hermes/config.yaml`; where that
is a link into an overlay, the line shows there as an uncommitted change. It
warns that it does not know the key; the dispatcher reads it.

To stop one running card:

- `hermes kanban archive <id>` ends its run at once and takes the card off the
  board. Its folder stays.
- `hermes kanban block <id> "why"` keeps the card. Its run ends some two
  minutes later.

Both are on the Webapp's card too.

## A card that waits

A card with a question is `blocked`, and its report starts a turn in the chat
that made it (a chat you archived gets a note). Answer there: the agent puts
your answer on the card and unblocks it. On the board, comment on the card and
set it to Ready. In a terminal,
`hermes kanban comment <id> "…"`, then `hermes kanban unblock <id>`. Either way
the card runs again in its folder, with the comments and its earlier attempts.

## A card held in `triage`

A card that is blocked a second time for the same kind of reason goes to
`triage` instead; two different questions are the same kind. The agent's
`kanban_unblock` is refused there, so you release it:

- on the Webapp, set its status to Ready; or
- `hermes kanban unblock <id>`, with that one id.

Comment first where it needs an answer. A released card that is blocked for that
kind of reason again goes straight back to `triage`.

## A card past its time

Its run is stopped and the card is tried once more; a second failure holds it as
`blocked`. `hermes kanban unblock <id>` gives it two more tries with the same
limit. Where the work needs longer, ask for a new card.

## A restart of the gateway

- A planned restart (`launchd/gateway-launchctl.sh restart`, `/restart`, a
  `hermes update`) waits for running cards as it does for chats, and ready cards
  still start while it waits. To have it sooner, set `max_spawn` to 0, and unset
  it afterwards.
- A gateway that is killed, or a machine that goes down, loses the run: the turn
  is not resumed. The card starts over in its folder, on what the run left
  there, or is held as `blocked` where such failures have added up.

## Files

- A card works in its own folder below the job's folder. What it made stays
  there.
- The board is `~/.hermes/kanban.db`, the runs' logs `~/.hermes/kanban/logs/`.
- A finished card stays on the board until it is archived
  (`hermes kanban archive <id>`).
