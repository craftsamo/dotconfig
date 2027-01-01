# Desk tools

The Workspaces desk as the Assistant sees and keeps it: the drafts of jobs, the
inbox, a trash that things come back from, and the records of projects and of
people. It runs on the third-party package
[craft-agent/desk-tools](https://github.com/craft-agent/desk-tools), the same
release the person's OpenCode loads, and a dotconfig guard adds what this setup
requires of every plugin. Everything happens on this machine: the package has no
account and no network service. Why the package:
[decision](decisions/desk-tools-plugin.md). Part of the Hermes design docs —
index: [`PROFILES.md`](../PROFILES.md).

## Shape

| Piece                                              | Home                                                                         | Reader               |
| -------------------------------------------------- | ---------------------------------------------------------------------------- | -------------------- |
| Tools and skills                                   | the package, installed at `~/.hermes/plugins/desk-tools`                     | the Assistant        |
| The pinned release                                 | `scripts/external-plugins.json`, installed by `scripts/external-plugins.py`  | people               |
| Refusal where no person can answer, progress lines | `plugins/guards/desk-tools-guard`                                            | the Assistant        |
| Settings (toolsets, who sees what, days, guard)    | `plugins.entries.desk-tools.settings` in the Assistant's config              | the Assistant        |
| The layout: root, areas, who may see each, folders | `~/.config/desk-tools/layout.json` ([Workspace layout](workspace-layout.md)) | every reader         |
| Records of projects and of people                  | the folders the layout names, a JSON file for each                           | the package, scripts |
| Links to the clones of a project's repositories    | the package's own service (`desk-tools-cli service`)                         | people, agents       |
| How a place is kept                                | `~/Workspaces/AGENTS.md` and the guides below it                             | every agent          |
| OpenCode                                           | `opencode/opencode.jsonc` (the npm package)                                  | OpenCode             |

One implementation serves both harnesses on one desk, and both pin the same
release: a test holds `external-plugins.json` and `opencode.jsonc` to one
version, and another the command line in `mise/config.toml`.

## Who has it

The Assistant alone ([ownership](../agents/ownership.yaml)). The other agents
read and write in the folders of their jobs, which `guards/file-scope` and their
shells keep them to, and ask the Assistant for what is recorded. Engineer finds
repositories with `workspace_repos` ([Workspace repos](workspace-repos.md)),
which the package has no counterpart for.

| Way in               | Toolsets (`desk-tools-…`)                         |
| -------------------- | ------------------------------------------------- |
| `cli` (its chats)    | `work`, `filing`, `trash`, `projects`, `people`   |
| `cron`, `api_server` | `work`, whose reads list the drafts and the inbox |

| Setting (`plugins.entries.desk-tools.settings`) | Value                                     | Why                                                                                                                        |
| ----------------------------------------------- | ----------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `toolsets`                                      | `[work, filing, trash, projects, people]` | `grants` stays off: nothing here is written unattended                                                                     |
| `exclude_tools`                                 | `[desk_draft_ensure]`                     | agents open a job's folder by writing into it, and a card for each would only be in the way                                |
| `clearance`                                     | `restricted`                              | the Assistant keeps the person's own affairs: the inbox, the sensitive area and the records of people are closed otherwise |
| `draft_idle_days`, `inbox_wait_days`            | `14`, `7`                                 | as in OpenCode                                                                                                             |
| `language`                                      | `ja`                                      | the card's language                                                                                                        |
| `require_plugins`                               | `[desk-tools-guard]`                      | the package refuses its writes without the guard                                                                           |

Who somebody is stands in the records of people, and in no memory. Only the
Assistant reads them: OpenCode leaves the `people` toolset off, and the folder is
outside what `guards/file-scope` and the shells open to another agent.

## Cards and the guard

Each write shows the package's own card, with what moves or changes in full, and
runs only as the card showed it. What goes into the trash comes back with
`desk_trash_restore`; only the person empties it, in a terminal of their own.

The guard (`desk-tools-guard`) adds:

- **No card where no person can answer.** Every `desk_*` tool that is not a named
  read is refused under YOLO, `approvals.mode: off`, in a turn that a teammate, a
  group, a card, a schedule or a webhook started, and to a delegated child
  (`plugins/_shared/human_gate.py`). A teammate that wants something recorded
  asks the person for it in the Assistant's chat.
- **Nothing for an inbound A2A request**, the reads included.
- **Progress lines** that show the method of a read and a fixed label for a write,
  never a name or a path.

The command that empties the trash is the package's command line, which no tool
offers and the guard does not see. `approvals.deny` of every agent with an open
terminal (the Assistant and the root agent) names it, which holds where approvals
are skipped too; a sandboxed shell does not reach the trash.

## Install and update

`scripts/external-plugins.py install desk-tools` (from the live checkout)
installs the commit `scripts/external-plugins.json` pins; `status` compares it
with the installed one.

A new release: change `version` and `commit` in `external-plugins.json`, the npm
version in `opencode.jsonc` and the command line in `mise/config.toml` together;
then `mise install`, `desk-tools-cli service install` again, the plugin's
`install`, and a restart of the gateway and of OpenCode.

## Setup

1. A machine without a layout file gets one written by hand, from the defaults in
   [Workspace layout](workspace-layout.md) with the folders for the records added:
   `desk-tools-cli init` proposes other names for the drafts and the inbox, which the
   reader here refuses. `ws-init` makes the folders, and a project that the file lists
   has to be there, or have `"folder": "none"`.
2. Run `../install.sh` on the merged checkout, so that the guard is linked.
3. Install the plugin (above), enable it and the guard with the settings above,
   and restart the gateway.
4. Check in a fresh chat that the Assistant lists the drafts, and that
   `hermes -p assistant plugins list` shows both plugins loaded.
