# An operating contract says only what nothing else does

Status: in force for every agent and `default`
Owner doc: AGENTS.md "Profiles and config"; the contracts themselves
(`agent.system_prompt` in `agents/<agent>/config.example.yaml`)

## Decision

- **A contract holds what no other text gives the conversation.** Beside it
  Hermes injects the persona, the kernel that `skills.auto_load` names, its own
  guidance, the app's platform hint, the tools' descriptions, the skills index,
  the agent's memory and the lines kept in Git beside it, the section on working
  with the other agents ([working-together.md](working-together.md)), the
  workspace's `AGENTS.md` and, in a Bot Chat, the roster and how to write to a
  teammate. A rule that one of those states stays out.
- **Beside a kernel that is a few lines**: how long a reply is, what becomes of a
  tool's raw output, what goes into memory. Without a kernel the contract is all the
  agent's standing instructions.
- **A rule the kernel states in part is completed there**, in the kernel's own
  sentence. The contract never holds the other half of it.
- **What only some conversations get is not given.** Hermes sends some of its
  blocks to some models only (`_model_gate` in its `agent/system_prompt.py`),
  and a skill that is read on demand is not there before it is opened, nor
  after a compaction. An agent keeps such a rule in its contract, in a line,
  and the procedure stays in the skill.
- **It is instructions under `##` headings.** A sentence that asks for nothing
  is out: which text is authoritative, who owns the formatting, what a script's
  output bypasses.
- **No agent is given a coding agent's brief.** `~/Workspaces` holds an
  `AGENTS.md`, so Hermes takes it for a code workspace and tells an app or CLI
  chat there to edit files and run tests as a coding agent. Every agent sets
  `agent.coding_context` to `'off'`. Engineer does too: its contract says how it works,
  and the block would describe `~/Workspaces`, not the repository it is to change.
- **An overlay's contract is the example's, word for word.** What must stay
  private goes into no contract.

`scripts/tests/test_contracts.py` holds every contract to it, the overlay's
too: the form, a length, and no run of eight words shared with the kernel, the
persona, the section on working with the other agents, `~/Workspaces/AGENTS.md` or
Hermes' own guidance.

## Why

- A rule said twice costs its length in every turn, and its two copies drift
  apart: the one nobody looks at goes on asking for what has changed since. A
  summary of a kernel also loses the kernel's exceptions, and it stands after
  the kernel, where it reads as the rule.
- The contract is the last text before the conversation. What stands there
  should be what an agent has nowhere else, not the opening of what it has.
- A contract that differs between the example and the overlay is checked by
  nobody: the tests and a fresh machine read the example.

## Do not

- Repeat a rule in the contract to stress it. Word it better where it stands.
- Cut a rule because a skill has it, unless that skill is loaded into every
  conversation or read before the rule matters.
- Describe a tool, a route or a mode in a contract: the tool's description is
  given with the tool, and goes when the tool goes.
