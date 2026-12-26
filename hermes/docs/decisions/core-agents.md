# A core agent belongs to no project and starts without skills

Status: in force for Searcher, which tries it for the team
Owner doc: agents/README.md "Principles"; Searcher's operating contract
(`agent.system_prompt` in `agents/searcher/config.example.yaml`)

## Decision

- **A core agent owns a kind of work, never a project.** Its contract, its
  memory and its skills hold nothing that is true of one project only. What a
  project needs (its readers, terms, exclusions, format) comes with each
  request and leaves with it. An agent that belongs to a project commissions
  the core agents and keeps that knowledge itself.
- **The contract is all its standing instructions.** What holds for every
  request is in `agent.system_prompt`, short enough to be read whole each time.
  No kernel is loaded and no request is routed through a workflow. Hermes gives
  it to a conversation only: a delegated child and a scheduled run do not see
  it, so the agent writes what they must know into their context or prompt.
- **It holds only what nothing else says, as instructions.** Beside it a
  conversation is given the persona, Hermes' own guidance, the workspace's
  `AGENTS.md`, the platform hint, the tools' descriptions, the skills index and,
  in a Bot Chat, the roster and how to write to a teammate. What one of those
  says stays out of the contract, and so does a sentence that asks for nothing:
  which text is authoritative, who owns the formatting.
- **It is given no other agent's brief.** `~/Workspaces` holds an `AGENTS.md`,
  so Hermes takes it for a code workspace and tells an app or CLI chat there to
  work as a coding agent. A core agent that writes no code sets
  `agent.coding_context` to `'off'`.
- **It finishes by itself, whichever way the request comes in**: an app chat,
  another agent's `message_agent`, a group chat or a scheduled job. The request
  is the approval
  ([approvals-by-reversibility.md](approvals-by-reversibility.md)), and it asks
  only when a person's own request does not say what is wanted.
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

- **Searcher is the first.** The others stay as they are (Engineer on its
  contract and its own skills, the rest on their kernels, workflows and gates)
  until Searcher's answers have been compared with those it gave before.

## Why

- A procedure for every request makes the short one pay for the long one. With
  a contract, a kernel and a workflow, a lookup had some 44,000 characters of
  instructions in front of it, and a request for eight items ended in a question
  about its scope with nothing looked up.
- A request that another agent or a schedule makes has nobody behind it to agree
  to a plan. An agent that needs that agreement cannot serve one.
- What an agent learns in one job is mostly true of that job. Kept in its memory
  or a skill, a project's terms and exclusions reach the next project's answer.
- A tool's package ships the skill that says how the tool is called, and keeps
  it in step with the tool. A second description of it here only grows old.
- A rule said twice costs its length in every turn, and its two copies drift
  apart: the one nobody looks at goes on asking for what has changed since.

## Do not

- Write a skill because a topic seems to deserve one, or to describe a tool.
- Name a project, its reader or its terms in a core agent's contract, memory or
  skill to save a line in the request.
- Load a skill into every session (`skills.auto_load`): what every session needs
  belongs in the contract.
- Give a core agent a tool for one request's sake. A new tool changes what every
  way in can reach, the ones with nobody present included.
