# AGENTS

Rules for agents working in this dotconfig repo (the ghq checkout that
`install.sh` links into `~/.config` per directory). Subtree-specific
rules live in nested `AGENTS.md` files — read them when your task touches that area.

## Who reads what

Documentation here is split by audience. Put new content where its reader
actually loads it.

| Reader                                                                                                             | Loads                                                                                        | How                                                                          |
| ------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| Maintainer — OpenCode, started by the person, or Hermes' Engineer in a copy of its own, which sends a pull request | this file, then the subtree's `AGENTS.md`                                                    | on demand, when a task touches the subtree                                   |
| OpenCode, every session                                                                                            | `opencode/AGENTS.md`                                                                         | global instructions (no `instructions` array: every global rule lives there) |
| Hermes agents at runtime                                                                                           | their `config.yaml` (`agent.system_prompt`), `SOUL.md`, skills, and `~/Workspaces/AGENTS.md` | per `HERMES_HOME`, and the folder they work in; never this repo's docs       |
| Other CLIs (Claude, Codex, Gemini, Grok, Copilot)                                                                  | `<tool>/` instruction files                                                                  | symlinked to each tool's home by `install.sh`                                |

So: rules for editing the repo go in `AGENTS.md`; mechanics and design go in
the subtree's `README.md` / `docs/`; what a Hermes agent must know while working
goes into its contract or the skill of a tool's plugin (or `~/Workspaces/AGENTS.md`
for rules of the shared working area), because Hermes never reads the repo docs.

## Subtree: hermes/

When a task touches files under `hermes/**` (Hermes Agent config), read
`@hermes/AGENTS.md` first and follow it. Load it on demand (don't preempt).
