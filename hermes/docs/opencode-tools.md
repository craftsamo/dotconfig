# OpenCode tools

The package that lets an agent start, follow, steer and answer sessions of the
person's OpenCode, and what this repository adds to it: a pin, a guard and the
limits that its settings have. Read it before an agent gets the tools, and before
changing the guard, whose `wakes.py` other plugins read. Part of the Hermes design
docs — index: [`PROFILES.md`](../PROFILES.md).

> **No agent enables it today.** Engineer changes code itself
> ([decision](decisions/engineer-works-itself.md)), and OpenCode is the person's
> own. The package and its guard stay, pinned and tested, for an agent that is
> given them ([decision](decisions/opencode-tools-plugin.md)); until then
> `agents/ownership.yaml` lists the package as dropped. Below, "the caller" is the
> agent that has the tools.

It runs on [craft-agent/opencode-tools](https://github.com/craft-agent/opencode-tools),
whose README is the contract for the tools themselves (runs, roles, rulesets,
requests, worktrees, notifications).

## Shape

| Piece                                             | Home                                                                                                                                                                                       |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Tools and skills                                  | the package, installed at `~/.hermes/plugins/opencode-tools`                                                                                                                               |
| The pinned release                                | `scripts/external-plugins.json`, installed by `scripts/external-plugins.py`                                                                                                                |
| Who may drive a run and where, progress lines     | `plugins/guards/opencode-tools-guard`                                                                                                                                                      |
| Roles, notes, rules, roots (`settings`)           | `plugins.entries.opencode-tools` in the caller's configuration                                                                                                                             |
| A run's notice that stays hidden from the person  | a local patch of the runtime ([README "Runtime dependency: local patches"](../README.md#runtime-dependency-local-patches)); without it an app shows the notice among the person's messages |
| What a session goes by that an agent commissioned | `opencode/AGENTS.md`, which knows such a run by the words "Hermes is the client commissioning this work" in its operating note                                                             |

The package is not installed into OpenCode: a session it starts could otherwise
call it. The caller enables `opencode-tools` and `opencode-tools-guard` in
`plugins.enabled`, and the toolsets
`opencode-tools-{service,run,request,instruction,worktree,history}` in `toolsets`
and the `cli` list of `platform_toolsets` (which a Hermes app chat uses).

## Settings

| Setting                                 | What it decides                                                                                                                                           |
| --------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `roles`                                 | each kind of work with the OpenCode agent that does it, read-only or write, its model and a note of its own                                               |
| `note`                                  | what every run is told                                                                                                                                    |
| `rules`                                 | for each policy (read-only, write), after the package's own: what a run is denied, allowed or asked about                                                 |
| `never_approve`                         | the requests that the caller can only reject                                                                                                              |
| `protected_dirs`                        | `~/ghq`: no write run in a source checkout, the live one of this repository included                                                                      |
| `read_roots`                            | what a read-only run may read outside the folder it works in                                                                                              |
| `worktree_root`, `target_worktree_root` | the worktree root, and that a write in a worktree below it names the root as its target ("Kept answers"); a value that is not a boolean registers no tool |
| `wait_seconds`                          | how long one call may take, a wait for a run included; it stays inside the caller's tool limit                                                            |
| `notify`                                | with the entry's `allow_gateway_injection`: a run's next stop starts a turn in the chat that started it                                                   |
| `require_plugins`                       | `[opencode-tools-guard]`: no write while the guard is not loaded                                                                                          |

The `grants` toolset stays off and `unattended` unset: a grant is read only where
no person can answer, and `unattended` would refuse every write in a chat too.

**How rules meet.** A session's rules come after the agent's own and reach its
subagents, and the last match wins. So an `allow` or `ask` that overlaps a
person's own deny would reopen it, and an `ask` that the caller can only reject
would stall the run: what `never_approve` holds is denied or allowed, never asked.
What every run is denied whatever the settings (shell pushes, git configuration,
forced discards, secret files, its own tools) is the package's. A rule matches the
text of a command and is no sandbox: it closes the ordinary way, not every
spelling of it.

**What a run must not reach.** OpenCode loads the packages of the person's accounts
and of GitHub, and the package denies a run none of them. So the caller's `rules`
deny every account tool and the whole `github_*` action, and reopen the reads a run
needs; a write that a run is to make itself is allowed by name and for one owner.
`never_approve` holds the same tools, so that no answer of the caller's lets one
through.

**What no rule sees.** A rule sees a tool and its target, never what the call
carries: which branches a push names and whether it replaces commits, a file
attached to a pull request, a label, whom an edit assigns. Such a limit rests on
the run's note and on the caller, who reads the request before it answers. The
package shows a request's arguments as its `text` and the prompt a person would
read as its `tool_message`. A run's subagents take the rules without the note.

**Reads outside the worktree.** A write run asks for every read outside its
worktree, and no root changes that: OpenCode checks the directory of a shell
command under the same action as a read (`external_directory`), so a root would let
the run work there. For the same reason `rules` allow no directory outside the
worktree, for either policy: an allow for the Hermes runtime's checkout would let a
run's shell work, unasked, in the code the gateway runs. What a run needs much of,
it copies once into the temporary directory that OpenCode gives every run, which
the package allows for both policies.

## Kept answers

Every write of the package asks for its approval card: a start, a steer, an
interrupt, a fork, a reply to a run's request, an instruction entry and a worktree
change. An answer the person keeps covers one tool on one target. With
`target_worktree_root` that target is the worktree root for every job below it, so
one answer for each tool covers the next job too. A checkout keeps a target of its
own, and a fork of a run is asked about every time.

A kept answer is an entry of `command_allowlist` in the caller's configuration,
named after the tool and its target, as an absolute path with a `/` at the end of
the root:

```yaml
command_allowlist:
  - 'plugin_rule:opencode-tools:opencode_run_start_write:["/path/to/Worktrees/"]'
```

Hermes reads the list at every call, so a removed entry brings its card back at the
next one. An answer names the tool, not its arguments, has no expiry, writes no log
and does not know who started the turn: the guard is what decides which turns use
it ("Guard"). One for `opencode_request_reply` also means that nobody but the
caller reads a command that a run asks to run. What holds whatever is kept:
`never_approve`, the rules' denies and `protected_dirs`.

## Guard

The guard (`opencode-tools-guard`) adds:

- **Nothing for an inbound A2A request**, the reads included. Every other turn
  reads. Any `opencode_*` tool that is not a named read is a write, one a later
  release adds too.
- **Four kinds of turn write:** one the person typed or spoke, one a run's own
  notice started, a scheduled job (one a webhook starts included, where the
  runtime runs it as a cron job) and the run of a Kanban card. Every other turn
  is refused. In a teammate's request and in a group chat the refusal says that
  a change of code goes on a card, which the one who asked, or the person,
  makes.
- **In a scheduled job and a card's run** the caller starts, steers, interrupts
  and answers runs, and makes no other write; a delegated child makes none. An
  answer the person kept has to cover the call, never YOLO or approvals that are
  off: the guard lets the call on where the profile keeps an answer for that
  tool and the runtime's gate would refuse a call no answer covers
  (`plugins/_shared/kept_answers.py`), and the gate then compares the target.
  The person allows it by answering "always" on the same kind of call in their
  own chat with the agent. The two start 20 runs a day together, counted in
  `plugin-data/opencode-tools-guard/` of the agent's home; going on with a run
  is not counted.
- **A new run starts in one of the agent's copies of a repository alone**, in
  every turn, a run that only reads too: the `directory` of a start without
  `session` is, by its real path, a folder exactly three levels below
  `worktree_root` (`<root>/<owner>/<name>/<folder>`, where `repository_open`
  puts a copy), so `worktree_root` is the folder of the agent's copies and
  without it no new run starts. A call with `session` goes on with a run the
  package ties to its caller, and has no place to check. No turn enters or
  leaves a worktree: those tools run git outside the sandbox that holds a copy.
- **No card where no person can answer.** A write of the person's turn or a
  notice's is refused under YOLO, `approvals.mode: off`, a single query and the
  unattended platforms (`plugins/_shared/human_gate.py`).
- **Hermes' own turns are refused.** Hermes also starts turns in an agent's own
  chat, where an answer kept in `command_allowlist` would let a write through
  with nobody asked. `wakes.py` refuses every write in them: a cron report
  delivered into the Bot Chat or waking a chat, a `/loop`, a `/goal`
  continuation, a heartbeat, a Kanban event, a background process's
  notification, which is also how a teammate's reply to `message_agent`
  arrives, a delegation's result, another plugin's message, and a turn the
  gateway resumes after a restart. A card's report, the Kanban event, is also an
  automatic door, so `human_gate` refuses it first. It also refuses a turn
  started by a prompt an app sends without showing it. The package's own notice
  goes through, hidden or not: its run was started where the person asked for it
  or kept an answer for it. The caller reads what arrived, reports, and goes on
  at the person's next typed or spoken message.
  - **Also refused, though the person asked for it:** a task typed as `/bg`, a
    click in an app that sends a prompt without showing it, the rest of a
    typed turn the gateway resumes after a restart, and a message that comes
    as a turn ends. A message typed while a turn runs joins that turn; when
    the turn ends first, the gateway runs the text as the next turn, on an
    event it builds itself, which nothing ties to a submission. The same
    request typed as an ordinary message, once the turn has ended, goes
    through.
  - What the runtime put on the running turn decides, and nothing is
    remembered: a background result is refused whatever started it, or a
    refused turn could write one turn later through a process it started. A
    turn nothing ties to a submission is refused.
  - The runtime applies a block before it looks a kept answer up.
    `tests/test_wakes_runtime.py` shows that on the real gateway: it has the
    gateway run a turn of each kind the guard tells apart, through the
    runtime's own agent loop and tool call, with a stand-in for the model, and
    no approval is looked up for a refused write. The gateway admits most of
    them, a scheduled job's runs as it admits a fire and a group chat's turn as
    its room submits one. Six are built by the test, as the runtime builds their
    events: the five only a messaging chat runs (a cron job's wake, a goal and a
    loop handed to the chat's adapter, a voice channel's request, a resumed
    turn) and a message a turn left over. A card's run is built too, with the
    flags and the task its worker is given, since the test cannot spawn that
    worker. A start the runtime adds later is not among them until the guard is
    taught it. It runs with the continuity check.
  - **Limit:** some prompts sent without the person typing them pass as typed,
    since nothing on their turn marks them: a terminal client's own prompts
    (the client marks them, and the gateway keeps the mark from the turn); a
    `/loop` in a messaging chat whose text is itself a command (some of them pass, a plain
    one is refused); the first turn of a `/goal` that such a loop starts; and a
    desktop plugin's prompts. All of this is accepted. Look at each again when
    the caller gets a messaging connector, and then at a voice note too.
  - **Limit:** a dashboard set to `dashboard.sessions: legacy` runs chats in
    its own process and marks no turn, so typed input and an automatic start
    pass alike there. By default it hands its chats to the gateway, and this
    setup leaves it so.
  - **Limit:** an automatic start the runtime adds later is refused when the
    gateway admits it as one of its own, and passes when it looks like typed
    input, until the guard is taught it (the re-pin checklist in
    [`AGENTS.md`](../AGENTS.md)).
- **Progress lines** that show a read's method or a fixed label, never a
  brief, a message or a path.

It has no terminal rule: the terminal reaches the OpenCode service itself, so
a rule on the package's command line alone would protect nothing.

**Who reads `wakes.py` beside it:** `guards/file-scope`, `guards/cron-manifests`,
`guards/kanban-cards` and `terminal/repo-shell` ask it whether the person started
the turn ([ops/plugins.md](ops/plugins.md#guards)). So it stays, and is tested,
whoever has the tools.

## Install and update

`scripts/external-plugins.py install opencode-tools` (from the live checkout)
installs the commit `scripts/external-plugins.json` pins; `status` compares it
with the installed one. Never install another commit by hand or link a
checkout. A new release: change `version` and `commit`, run `install`, then
restart the gateway (`launchd/gateway-launchctl.sh restart`).

## Giving it to an agent

1. Run `../install.sh` on the merged checkout, so the guard is linked into
   `~/.hermes/plugins`, and install the package (above).
2. In `agents/ownership.yaml` take the package out of `dropped` and give it a row
   with the agent as its owner. In the agent's configuration enable the plugin, its
   guard and the toolsets, with the settings above.
3. Restart the gateway, and check that `hermes -p <agent> plugins list` shows both
   plugins loaded before a run starts.
4. Only then add the kept answers to that agent's configuration. Hermes reads
   that list at the next call but loads the guard only at a restart, so an entry
   that lands first is used by turns the guard would refuse. The same order
   holds whenever the guard changes together with the entries.

How OpenCode's past sessions are read is the session history's
([session-history.md](./session-history.md)); the package's `opencode_history_read`
answers the same questions to the caller.
