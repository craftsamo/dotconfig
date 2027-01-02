# Group Chat rooms

Hermes design docs — index: [`../../PROFILES.md`](../../PROFILES.md).

A room is a Group Chat the gateway runs: two to six agents and the person. It is
for several agents giving a view on one question in front of the person. They
answer one at a time, each reading the replies before it. It is not for handing
out work ([agents "Working together"](../../agents/README.md#working-together)).

## Setting one up

Pick the members, then set the room's own settings; `config.yaml` holds none of
them. The iOS app makes a room and has none of these settings: open the room in
the Webapp for them.

- **Purpose** (500 characters) and **notes** (4 KiB). Every member's turn prompt
  carries both. An edit applies from the next message.
- **Routing**: who takes a message that opens a thread and names nobody. Set
  `auto`.
  - `everyone` (the default): every member.
  - `lead`: one member you name picks, in a turn of its own.
  - `auto`: one short call to `auxiliary.group_router` picks from each member's
    roster description ([`ownership.yaml`](../../agents/ownership.yaml)), the
    purpose, the first 2000 characters of the notes, the last five messages and
    the new one. A call that fails or answers badly wakes everyone.

The call, like the limits below, reads the config of the profile that owns the
room. The root's config names the router's model.

## Using it

- `@name` asks that member; `@all` asks everyone.
- Only a message that opens a thread and names nobody is routed. A follow-up in
  a thread that names nobody goes to everyone, so name the member.
- The iOS app keeps a room in one thread, so there only the room's first message
  is routed: name the member in every later one.
- A member another one mentions gets a turn in the next round. A member that
  was not asked and has nothing to add stays silent.
- A member has one session for the whole room, so it remembers the threads it
  took a turn in. It gets a thread's messages only by taking a turn there: put
  what was decided into the notes.

## What a member can do

- Its tools are those of an app chat (its `cli` list,
  [mobile.md "Tools and approvals"](mobile.md#tools-and-approvals)) without
  `clarify`, plus the room's own. They are fixed at its first turn in the room,
  with its approval settings: after a changed list, make a new room. A new
  thread keeps the old one.
- A guard, not a list, keeps account and machine writes out: the turn is named
  a group chat's (`human_gate`'s `bot_room`), so a write to an account is
  refused, and where `person-turns` is enabled the terminal, the browser and
  file writes are shut ([plugins.md "Guards"](plugins.md#guards)). Make such a
  write in the owner's own chat.
- Still allowed: pictures, clips, listening and watching within a number a day
  ([plugins.md "Guards"](plugins.md#guards)). Engineer answers what it finds out, and a
  change of code goes on a card
  ([decision](../decisions/engineer-commissions-opencode.md)).

A member that a room on **another** gateway seats takes its `api_server` list
instead.

## Working folder

Give a room about one project that project's folder: its members on this
machine then start their turns there. The person picks it for the room
(`groups.workspace.set`; the desktop app has the control) while nothing in the
room is running. It loosens no guard. A room given no folder has none of its
own: each member works in its usual one.

## Limits

- One message gets up to 3 rounds and 10 replies
  (`hosted_rooms.discussion.max_rounds` / `max_messages`). At that cap,
  `Continue` grants as much again, up to five times.
- A member's turn stops after about 30 minutes (`agent.gateway_timeout`).
