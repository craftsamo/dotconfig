# A core agent belongs to no project and starts without skills

Status: in force for Searcher and Researcher
Owner doc: agents/README.md "Principles"; their operating contracts
(`agent.system_prompt` in `agents/{searcher,researcher}/config.example.yaml`)

## Decision

- **A core agent owns a kind of work, never a project.** Its contract, its
  memory and its skills hold nothing that is true of one project only. What a
  project needs (its readers, terms, exclusions, format) comes with each
  request and leaves with it. An agent that belongs to a project commissions
  the core agents and keeps that knowledge itself.
- **The contract is all its standing instructions.** What holds for every
  request is in `agent.system_prompt`, short enough to be read whole each time,
  and says only what nothing else does
  ([contracts-say-once.md](contracts-say-once.md)). No kernel is loaded and no
  request is routed through a workflow. Hermes gives it to a conversation only:
  a delegated child and a scheduled run do not see it, so the agent writes what
  they must know into their context or prompt.
- **It finishes by itself, whichever way the request comes in**: an app chat,
  another agent's `message_agent`, a group chat or a scheduled job. The request
  is the approval
  ([approvals-by-reversibility.md](approvals-by-reversibility.md)), and it asks
  only when a person's own request does not say what is wanted.
- **It reaches every source it needs by itself.** Another agent can be asked
  only in the Bot Chat, in a turn the person started, and answers in a later
  one: a step that waits for it leaves the job undone in every other chat, and
  for a teammate, a group and a schedule. So two core agents may hold the same
  read-only access, and stay apart by what they are asked for.
- **It stops on the evidence**, not at a number it sets itself. Its contract may
  say how much most questions take. A cap on what a service is read for belongs
  to the tool's package, where every agent shares it.
- **The agent that judges reads for itself.** Children are for a list too long
  to read alone.
- **What a question to the person used to hold, a limit holds**: a tool list for
  every way in, a denylist no job can widen, a guard on where its files go, no
  scheduled job from a turn another party or Hermes itself started, and the tool
  packages' own caps and read-only settings. These hold a child and a scheduled
  run as well ([checks-are-not-approvals.md](checks-are-not-approvals.md)).
- **A skill is earned.** The tree starts with none. One is added when the same
  kind of request has come back and failed on the contract alone, and it stays
  only if that request then succeeds with it. What failed decides its place:

  | What failed                                         | Goes into                 |
  | --------------------------------------------------- | ------------------------- |
  | A sentence that holds for every request was missing | the contract              |
  | The order of the steps, or one that was left out    | `skills/workflow/<name>/` |
  | A fact that no tool and no plugin's skill states    | `skills/technic/<name>/`  |

- **Searcher and Researcher are built so.** The others stay as they are
  (Engineer on its contract and its own skills, the rest on their kernels,
  workflows and gates) until each is rebuilt in turn. Before that its answers to
  real requests are kept, and the same requests are put to it afterwards: no
  answer may be worse than the one it gave on its kernel.

## Why

- A procedure for every request makes the short one pay for the long one. With
  a contract, a kernel and a workflow, a lookup had some 44,000 characters of
  instructions in front of it, and a request for eight items ended in a question
  about its scope with nothing looked up.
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
- What an agent learns in one job is mostly true of that job. Kept in its memory
  or a skill, a project's terms and exclusions reach the next project's answer.
- A tool's package ships the skill that says how the tool is called, and keeps
  it in step with the tool. A second description of it here only grows old.

## Do not

- Write a skill because a topic seems to deserve one, or to describe a tool.
- Name a project, its reader or its terms in a core agent's contract, memory or
  skill to save a line in the request.
- Load a skill into every session (`skills.auto_load`): what every session needs
  belongs in the contract.
- Give a core agent a tool for one request's sake. A new tool changes what every
  way in can reach, the ones with nobody present included.
