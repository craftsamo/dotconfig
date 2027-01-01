# OpenCode tools

The package by which Engineer has its changes made: it starts, follows, steers and
answers sessions of the person's OpenCode. And what this repository adds to it: a pin,
a guard, a sandbox for the sessions, and the settings. Why Engineer works this way:
[decision](decisions/engineer-commissions-opencode.md). Why through this package:
[decision](decisions/opencode-tools-plugin.md). Part of the Hermes design docs — index:
[`PROFILES.md`](../PROFILES.md).

It runs on [craft-agent/opencode-tools](https://github.com/craft-agent/opencode-tools),
whose README is the contract for the tools themselves (runs, roles, rulesets,
requests, notifications). Below, "the caller" is the agent that has the tools, which is
Engineer alone.

## Shape

| Piece                                             | Home                                                                                                                                                                                                                                    |
| ------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Tools and skills                                  | the package, installed at `~/.hermes/plugins/opencode-tools`                                                                                                                                                                            |
| The pinned release                                | `scripts/external-plugins.json`, installed by `scripts/external-plugins.py`                                                                                                                                                             |
| Who may drive a run and where, progress lines     | `plugins/guards/opencode-tools-guard`                                                                                                                                                                                                   |
| The sandbox a run works in                        | the launcher of `plugins/terminal/repo-shell` ([plugins.md](ops/plugins.md#shell-of-the-agent-that-changes-code)) and OpenCode's plugin `opencode/lib/agent-copies` ([OpenCode](../../opencode/README.md#sessions-in-an-agents-copies)) |
| Roles, note, rules, roots (`settings`)            | `plugins.entries.opencode-tools` in Engineer's configuration                                                                                                                                                                            |
| A run's notice that stays hidden from the person  | a local patch of the runtime ([README "Runtime dependency: local patches"](../README.md#runtime-dependency-local-patches)); without it an app shows the notice among the person's messages                                              |
| What a session goes by that an agent commissioned | `opencode/AGENTS.md`, which knows such a run by the words "Hermes is the client commissioning this work" in its operating note                                                                                                          |

The package is not installed into OpenCode: a session it starts could otherwise
call it. Engineer has its toolsets `opencode-tools-{service,run,request}`, in a chat
and in a job. The others stay off: another job's place is another copy, and what a run
goes by is its brief and the settings' note.

## Settings

| Setting                                                                | What it decides here                                                                                                                                                                                                                                                        |
| ---------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `roles`                                                                | `build` (write) makes a change, with OpenCode's agent of that name and its model; `review` (read-only) reads one by itself, with the same agent on a model of another maker                                                                                                 |
| `note`                                                                 | what every run is told: who commissions it, that no permission is granted, that it stops a test after two minutes and leaves that to Engineer, that it commits in the copy and publishes nothing, and what its last reply holds, the pull request's title and body among it |
| `never_approve`                                                        | `*`: a request for a permission can only be turned down                                                                                                                                                                                                                     |
| `rules`                                                                | for each policy, after the package's own: that every command and edit asks ("How a run is held")                                                                                                                                                                            |
| `worktree_root`, `target_worktree_root`, `target_worktree_root_clones` | the folder of Engineer's copies, and that a write in any copy below it names that folder as its target ("Kept answers"). Nothing but copies lies there, since git cannot tell one from a checkout of the person's                                                           |
| `wait_seconds`                                                         | how long one call may take, a wait for a run included; it stays inside the caller's tool limit (`timeouts.tools.sequential_call`)                                                                                                                                           |
| `notify`                                                               | with the entry's `allow_gateway_injection`: a run's next stop starts a turn in the chat that started it                                                                                                                                                                     |
| `require_plugins`                                                      | `[opencode-tools-guard]`: no write while the guard is not loaded                                                                                                                                                                                                            |

The `grants` toolset stays off and `unattended` unset: a grant is read only where
no person can answer, and `unattended` would refuse every write in a chat too.

## How a run is held

- **The sandbox decides, not a rule.** In one of the copies OpenCode's plugin starts
  every command through the launcher, opens every file inside the sandbox, names the
  session's tools one by one, and answers each request for a permission at once. None of
  these tools writes to an account or to GitHub.
- **Without that plugin a run changes nothing.** The settings' `rules` have every command
  ask, and every edit of a write run, one by an absolute path included, which the package
  denies. The plugin answers both, and the sandbox says where a file may be written. Where
  the plugin is missing, the run reads the copy and stops at its first command or edit.
  Engineer can only turn that down, and its contract has it stop the run and say so.
- **The last rule that matches wins.** So that `ask` opens again what the package denies
  a run that only reads, the commands by which git writes, and the same denies follow it.
- **What every run is denied whatever the settings** (shell pushes, git configuration,
  forced discards, secret files, its own tools) is the package's, and comes after these
  rules. A rule matches the text of a command and closes the ordinary way. The sandbox
  closes the others.
- **A run's subagents** take the rules without the note, and work in the same copy. A
  review has none: OpenCode's own agent `review` hands the reading on to others, and a
  GPT model that waits for them there can go on thinking that it waits until its
  connection ends, half an hour later.
- **What a run changed** Engineer reads with git in its own shell. OpenCode keeps no
  snapshots in a copy, so the method `changes` of `opencode_run_read` shows nothing.

## Kept answers

Every write of the package asks for its approval card: a start, a steer, an interrupt, a
fork and a reply to a run's request. An answer the person keeps covers one tool on one
target, which for every copy is the folder that holds them all, so one answer for each
tool covers the next job too. A fork of a run is asked about every time.

A kept answer is an entry of `command_allowlist` in the caller's configuration, named
after the tool and its target, as an absolute path with a `/` at the end. `${HOME}` in it
is filled in as the configuration is read, in a card's run too:

```yaml
command_allowlist:
  - 'plugin_rule:opencode-tools:opencode_run_start_write:["${HOME}/Worktrees/engineer/"]'
```

Engineer works with one for `opencode_run_start`, `opencode_run_start_write`,
`opencode_run_steer`, `opencode_run_interrupt` and `opencode_request_reply` each. Without
them its chat shows a card for every such call, and a job and a card's run start nothing.

Hermes reads the list at every call, so a removed entry brings its card back at the
next one. An answer names the tool, not its arguments, has no expiry, writes no log
and does not know who started the turn: the guard is what decides which turns use
it ("Guard"). What holds whatever is kept: `never_approve`, so that an answer for
`opencode_request_reply` answers questions alone, the package's denies, the guard and
the sandbox.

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

It has no terminal rule: Engineer's shell reaches no other program's port, so not
the OpenCode service either.

**How the result gets back.** In the person's chat the package promises a notice at the
run's next stop and tells the caller to end its turn. No app shows the notice, nor
anything of the turn it starts where the answer is `NO_REPLY` alone: between the start
and the handover Engineer says only what it needs the person for. A scheduled job and a
card's run get no notice: there the caller waits for the run (`opencode_run_read`) and
finishes in the same turn.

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

On a machine where nothing of it is there yet, and after a change of the guard:

1. Run `../install.sh` on the merged checkout: it links the guard into
   `~/.hermes/plugins`, and OpenCode's settings into the folder of the copies. Install
   the package (above).
2. Run `opencode reload`, by which OpenCode reads its settings and plugins anew, and
   restart the gateway. `hermes -p engineer plugins list` then shows the package and its
   guard loaded.
3. Have Engineer open a copy. That makes the launcher, without which no session works
   there.
4. Only then keep the answers, by "always" on the cards or as entries of Engineer's
   configuration. Hermes reads that list at the next call but loads the guard only at a
   restart, so an entry that lands first is used by turns the guard would refuse. The
   same order holds whenever the guard changes together with the entries.

How OpenCode's past sessions are read is the session history's
([session-history.md](./session-history.md)).
