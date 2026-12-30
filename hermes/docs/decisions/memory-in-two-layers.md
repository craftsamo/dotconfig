# What was confirmed is in Git, what an agent learns is in its home

Status: in force for every agent of the team
Owner doc: [docs/ops/memory.md](../ops/memory.md)

## Decision

- **Memory has two places, each with one writer.** What the person confirmed is
  in Git, one entry a fact, with the agents that read it. What an agent learns by
  itself stays in `MEMORY.md` and `USER.md` of its own home.
- **Git divides it as Hermes does**: `agents/user.yaml` is who the person is,
  `agents/memory.yaml` the setup and the work.
- **Both files are here and in the private overlay.** A line is here when the
  repository shows it anyway and it holds for whoever uses this setup. Any other
  goes into the overlay.
- **An agent reads both and writes only its own.** The `tracked-memory` plugin
  puts the lines that name the agent into its prompt, beside its own memory.
  Nothing copies an entry from one place to the other by itself.
- **Where the two differ, what the agent learned wins.** It heard it from the
  person after the line was written.
- **Nothing goes into Git unseen.** A review moves an entry there once the person
  has looked at it, and a moved one leaves the home. What nobody has looked at yet
  goes on working where it is.
- **Learning asks nobody**
  ([skill-writes-wait.md](skill-writes-wait.md)).

## Why

- An agent learns in the middle of any conversation. Were its file one that Git
  tracks, the checkout would change at any hour, a pull would stop at it, and a
  private line would lie in a public tree.
- Were the lines of Git written into the agent's file, that file would have two
  writers. An agent short of room shortens, joins and drops what it finds there,
  so whatever brings the two together again would have to guess which side is
  right.
- A fact that every agent holds in its own file is corrected once per agent. With
  the readers named beside it, it is corrected once.
- What a line is about and whether it may be public are two questions. The tools a
  person works with say who they are, and anyone can read them in this repository.
  The name of an account does not, and is private.
- Hermes gives an agent's file a few thousand characters and has the agent make
  the room itself. With nobody moving out what lasts, the file fills up, and what
  goes then is a choice nobody sees.
- What the person corrects has to hold in the next conversation, not after the
  next review.

## Do not

- Link `MEMORY.md` or `USER.md` into a repository, or write a line from Git into
  one of them.
- Give an agent a tool that changes the lines in Git. A correction is an entry of
  its own, and a review brings it to the line.
- Keep in either place what is true of one project only, or a rule for how an
  agent works: where those go is in [core-agents.md](core-agents.md).
