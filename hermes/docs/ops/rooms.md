# Group Chat rooms

Hermes design docs — index: [`../../PROFILES.md`](../../PROFILES.md).

A room is a Group Chat the gateway runs: two to six agents and the person. In a
new room one agent leads each request: it answers first, asks the others for the
parts it lacks, gets the turn back with their answers, and ends with the result.
They speak one at a time, each reading the replies before it.

## Setting one up

Pick the members. Every new room, one made in the iOS app too, starts with `auto`
routing (`hosted_rooms.routing` in the root's config). What else a room can have
is its own, and the iOS app offers none of it: open the room in the Webapp.

- **Purpose** (500 characters) and **notes** (4 KiB). Every member's turn prompt
  carries both. An edit applies from the next message.
- **Routing**: who takes a message that names nobody.
  - `auto`: the member that fits leads it ("Who speaks").
  - `everyone`: every member answers, in the order they were picked.
  - `lead`: one member you name picks who answers, for a message that opens a
    thread.

## Who speaks

- **With `auto` routing, a message that names nobody gets a leader**, a later one
  in the same thread too. One short call to `auxiliary.group_router` names the
  member that answers for what the request is for, from each member's roster
  description ([`ownership.yaml`](../../agents/ownership.yaml)), the purpose, the
  first 2000 characters of the notes, the last five messages and the new one. So
  a role is sharpened in that table, never in the call. A greeting or a question
  to all wakes everyone, and so does a call that fails or answers badly.
- **`@name` makes that member the leader**, under any routing. Several names, or
  `@all`, ask each of them for an answer of its own, with nobody in charge.
- **The leader asks by naming members.** They answer one after the other, in the
  order it named them, and the turn goes back to it. It is told who gave no
  answer.
- **A member that was asked calls nobody**, whoever it names.
- **The request ends with the leader's message that names nobody**, or with Stop.
- **Until then it keeps its leader**, with `auto` routing. What you add to its
  thread goes there, once the running turn is done. Members you name with `@`
  answer first, then the leader goes on. Name the one at work, and the reply it is
  on is dropped for its answer to you. Under another routing, what you add takes
  the place of the open request.
- The phone's app writes all your messages into one thread. In the browser and the
  desktop app a message starts a thread of its own unless it is a reply: it waits
  until the open request has ended, and gets a leader of its own.
- A member has one session for the whole room, so it remembers the threads it
  took a turn in. It gets a thread's messages only by taking a turn there: put
  what was decided into the notes.

The order is the runtime's, by a local patch
([README](../../README.md#runtime-dependency-local-patches)) that
`hosted_rooms.discussion.led` switches on, so no prompt has to hold it. Without
that setting only a message that opens a thread is routed, the members it goes to
answer in the order they were picked, and whoever a member names gets a turn in
the next round. How to lead a request and how to answer is told to every agent
once, by a section of `orchestration/teamwork` for group chats
([decision](../decisions/working-together.md)).

The call, like the limits below, reads the config of the profile that owns the
room. The root's config names the router's model.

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
  ([plugins.md "Guards"](plugins.md#guards)) and Engineer's pull request
  ([decision](../decisions/engineer-works-itself.md)).

A member that a room on **another** gateway seats takes its `api_server` list
instead.

## Files

What a member delivers becomes an attachment of its message, as a file you upload
is one (`hosted_rooms.member_files`, a local patch). In the browser a picture shows
in the chat, and a film, a sound or a document is a button that saves it.

- It is the file as it was then: a later change of it comes with a later message.
- A file may have 15 MB, a message 25 MB and eight files. The agents know the
  first number, and deliver a version that fits beside a larger original.
- One that is too large, gone or not the member's to deliver stays a path in the
  text, with a line that says why it is not attached. What it may deliver is the
  same as in its own chat.
- A room holds 512 MiB, your own files included, and all rooms together 2 GiB,
  until they are disbanded. Where nothing more is attached, start a new room, or
  disband old ones.
- The other members are handed no bytes: they read the path the text keeps.
- A member on another gateway attaches nothing.

## Working folder

Give a room about one project that project's folder: its members on this
machine then start their turns there. The person picks it for the room
(`groups.workspace.set`; the desktop app has the control) while nothing in the
room is running. It loosens no guard. A room given no folder has none of its
own: each member works in its usual one.

## Limits

- One message gets up to 11 rounds and 20 replies
  (`hosted_rooms.discussion.max_rounds` / `max_messages`). The leader speaks in
  every other round, so it can ask up to five times. It is told when its last turn
  has come. Where it asks again even then, the room pauses, and `Continue` grants as
  much again, up to five times.
- A member's turn stops after about 30 minutes (`agent.gateway_timeout`).
