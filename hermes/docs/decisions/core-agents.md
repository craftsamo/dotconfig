# A core agent belongs to no project and starts without skills

Status: in force for every agent of the team
Owner doc: agents/README.md "Principles"; each agent's operating contract
(`agent.system_prompt` in `agents/<agent>/config.example.yaml`)

## Decision

- **A core agent owns a kind of work, never a project.** Its contract, its
  memory and its skills hold nothing that is true of one project only. What a
  project needs (its readers, terms, exclusions, format) comes with each
  request and leaves with it. An agent that belongs to a project commissions
  the core agents and keeps that knowledge itself.
- **The contract is all its standing instructions.** What holds for every
  request is in `agent.system_prompt`, short enough to be read whole each time,
  and says only what nothing else does
  ([contracts-say-once.md](contracts-say-once.md)). No procedure is loaded beside
  it and no request is routed through one. Hermes gives it to a conversation only:
  a delegated child and a scheduled run do not see it, so what they must know
  stands in the child's route or the agent writes it into their context or
  prompt.
- **It finishes by itself, whichever way the request comes in**: an app chat,
  another agent's `message_agent` or a scheduled job. In a group chat it finishes
  a request together with the others there. The request is the approval
  ([approvals-by-reversibility.md](approvals-by-reversibility.md)), and it asks
  only when a person's own request does not say what is wanted.
- **It reaches every source it needs by itself.** Outside a group chat another
  agent can be asked only in the Bot Chat, not in a turn a teammate started
  ([working-together.md](working-together.md)), and answers in a later one: a
  step that waits for it leaves the job undone in every other chat, and for a
  teammate and a schedule. So two core agents may hold the same read-only access,
  and stay apart by what they are asked for.
- **It stops on the evidence**, not at a number it sets itself. Its contract may
  say how much most questions take. A cap on what a service is read for belongs
  to the tool's package, where every agent shares it.
- **The agent that judges or writes reads for itself.** Children are for a list
  or a source too long to read alone.
- **The children of the Assistant, Researcher, Searcher and Writer only read, on a
  route** (`delegation.backend: model_map`). The route says their rules once,
  rather than the agent copying them into every task, and leaves them only the
  toolsets the agent reads with: a child that meets a hostile page holds no
  terminal, browser or scheduler. A toolset is not split, so a write it still
  names is the guards' to refuse.
- **Its domain is a kind of work, wherever the result goes.** An agent that
  writes takes every text, not the destinations somebody foresaw. Who sends or
  publishes the result is another matter.
- **An outside write keeps its tool's card, and nothing is agreed before it.**
  The agent goes to the card in the turn the person asked for the write, and
  shows a text before it only where the card would cut it. What a release settles
  for good, who is mailed and when it goes out, stays the person's to say. In a
  turn another party or a schedule started the agent writes to no service, but
  for [the few saves](../access-common.md#approval-gate) of a Kanban run on an
  answer the person kept, or drives the OpenCode runs of a Kanban or cron run on
  one, and a delegated child never does. One write goes
  without a card, whoever asked: a branch of Engineer's with its pull request on
  the person's own repositories
  ([engineer-works-itself.md](engineer-works-itself.md)).
- **What acts on the machine works in the person's own turns.** The Assistant
  keeps the terminal, computer use and a browser signed in as the person, since
  records, repositories and pages are read with them. In a turn another party or
  a schedule started, a guard refuses them and every write of a file
  (`guards/person-turns`): there it reads and answers, save that a Kanban run
  writes files in a job folder, where a card leaves its result. An agent that can
  do without them has none on any way in, and one whose work is making files or
  changing code has its shell in macOS's sandbox, on every way in
  ([sandboxed-shell.md](sandboxed-shell.md)).
- **Where no question to the person holds an agent, a limit does**: a tool list for
  every way in, held to what it names, a denylist no job can widen, a guard on
  where its files go, a number a day where a subscription pays for a generation or
  a call costs next to nothing, no scheduled job from a turn another party or
  Hermes itself started, and the tool packages' own caps and read-only settings.
  These hold a child and a scheduled run as well
  ([checks-are-not-approvals.md](checks-are-not-approvals.md)).
- **A skill is earned.** The tree starts with none. One is added when the same
  kind of request has come back and failed on the contract alone, and it stays
  only if that request then succeeds with it. What failed decides its place:

  | What failed                                               | Goes into                                     |
  | --------------------------------------------------------- | --------------------------------------------- |
  | A sentence that holds for every request was missing       | the contract                                  |
  | A lasting fact of the person or the setup was missing     | a line in Git ([memory.md](../ops/memory.md)) |
  | The order of the steps, or one that was left out          | `skills/workflow/<name>/`                     |
  | A fact that a package's skill leaves out or gets wrong    | that package, through an issue there          |
  | A fact that no tool and no plugin's skill has a place for | `skills/technic/<name>/`                      |
  | How one kind of result looks, by the person's example     | a skill for that kind alone                   |

- **An agent is replaced on its answers.** Before one is rebuilt, its answers to real
  requests are kept, and the same requests are put to what takes its place: no answer
  may be worse than the one before.

## Why

- A procedure for every request makes the short one pay for the long one. Two
  more layers of procedure on top of the contract were tried: a lookup had some
  44,000 characters of instructions in front of it, and a request for eight items
  ended in a question about its scope with nothing looked up.
- A request that another agent or a schedule makes has nobody behind it to agree
  to a plan. An agent that needs that agreement cannot serve one.
- A source that only another agent reads becomes the person's errand wherever
  the two cannot talk: a comparison that needed X came back without it, with a
  text for the person to paste into the other agent's chat.
- A cap an agent sets itself ends the work at a number. Asked for five articles,
  it returned two at the twelve reads it had allowed itself, and asked whether to
  go on.
- With no word on how much to read, a wide question ran until the context was
  compacted, for the same conclusion.
- Children on a smaller model save neither time nor the judging model. The same
  two questions took 12 and 26 minutes with them, against 3 to 7 without, for
  the same conclusions; and the parent, which read what they brought and opened
  the pages again, spent no less than it had alone.
- A procedure for each kind of result turns the other kinds away. Asked for a
  reply to a client, the words of an app's screen and a report, an agent with
  procedures for articles, posts and scripts wrote none of them, though it writes
  such texts as well as the others.
- A procedure that opens with strategy ends before the text. Asked three times how
  a thing could spread, an agent with procedures for positioning, offers and
  campaigns gave advice, a question or a "not yet", and nothing that could go out.
- Whoever asked for a draft reads it where it is kept. Agreeing the text before
  the card shows the person the same text twice, and holds up a step that a
  delete undoes.
- The guard of an account's tools closes those tools alone. A shell or a browser
  signed in as the person sends the same message with no card, and what a
  teammate, a mail or a page asks for reaches them in a turn nobody reads.
- An example shapes whatever it is given with. One sample of a single kind of
  text, held up in the persona as the model, turns every other kind into it. As
  a skill, it is read for its own kind alone.
- What an agent learns in one job is mostly true of that job. Kept in its memory
  or a skill, a project's terms and exclusions reach the next project's answer.
- A tool's package ships the skill that says how the tool is called, and keeps
  it in step with the tool. A second description of it here only grows old. A
  note here that corrects such a skill helps one agent, and every other reader
  of the skill keeps the fault.

## Do not

- Write a skill because a topic seems to deserve one, or to describe a tool.
- Name a project, its reader or its terms in a core agent's contract, memory or
  skill to save a line in the request.
- Load a skill into every session (`skills.auto_load`): what every session needs
  belongs in the contract.
- Give a core agent a tool for one request's sake. A new tool changes what every
  way in can reach, the ones with nobody present included.
