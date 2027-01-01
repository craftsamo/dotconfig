# opencode

XDG native: OpenCode 2 reads `~/.config/opencode/`. That directory is a real
machine-local one holding a link per tracked entry of this directory
(`install.sh` "[config]", `CONFIG_ENTRY_ROOTS`), because OpenCode writes its
own files beside the config (`service.json`, with the background-service
password) and `hyperframes skills` mirrors its store into `skills/` — both
land next to the links, never in this repo. `skills/`, `agents/` and `plugins/`
are themselves such roots: `~/.config/opencode/skills/<category>`,
`~/.config/opencode/agents/<name>.md` and `~/.config/opencode/plugins/<name>.ts`
link here, and installer droppings and links from elsewhere sit beside them. `cli.json` is seeded once, not
linked: OpenCode rewrites it by temp file + rename, which would replace a
link. Installed from the `anomalyco/tap/opencode-v2` formula (see the
[`Brewfile`](../Brewfile)).

## User-managed content

| Path              | Purpose                                                 |
| ----------------- | ------------------------------------------------------- |
| `opencode.jsonc`  | main configuration (models, permissions, MCP, ...)      |
| `cli.json`        | terminal UI preferences (theme, keybinds, session view) |
| `AGENTS.md`       | global instructions, loaded into every session          |
| `agents/`         | custom agents / subagents (`*.md`)                      |
| `commands/`       | custom slash commands (`*.md`)                          |
| `plugins/`        | local plugins (`*.ts`), auto-discovered                 |
| `lib/`            | code imported by plugins (not scanned by OpenCode)      |
| `skills/`         | opencode-only skills (`<name>/SKILL.md`)                |
| `package.json`    | plugin dependencies, installed by `install.sh --deps`   |
| `opencode-quota/` | quota plugin settings (`settings.jsonc`)                |

A fresh clone needs `./install.sh --deps` once: OpenCode 2 does not install
config-directory dependencies, and without `node_modules` the custom-tools and
phone notification plugins fail to load. Run it again after a pull that
changes `package.json`. The `opencode-v2` formula conflicts with the 1.x
`opencode` formula; uninstall that first on a machine that still has it.

Custom tools live in `lib/custom-tools/<module>.ts` (or `<module>/index.ts`)
and are registered by `plugins/custom-tools.ts`, which exports both a V1
`server()` and a V2 `setup()`. Tool IDs keep the `<module>_<export>` form
(`x_search` only), matching the permission
actions in `opencode.jsonc`. Do not add a `tools/` directory: V1 would register
the same IDs twice and V2 does not load it. Keep subdirectories out of
`plugins/`; V2 loads each one as a plugin package. Child processes go through
`lib/custom-tools/exec.ts`, which spawns with an explicit environment (Bun.$
looks programs up on the PATH the process started with).

Git comes from `@craftsamo/git-tools`, configured in `opencode.jsonc` with
all toolsets and `worktree_root: ~/Worktrees`. The local `commit` and
`pullrequest` skills supply conventions over the package's mechanics skills:
`git-repo`, `git-commit`, `git-rebase`, `git-worktree` and `git-push`.

Publication runs through `git_push_read` `preview`, then `git_push_send`,
`github_pr_create` or `github_pr_edit`, and `github_stack_link` for native
stacks. PR attachments and metadata belong to github-tools, not local git
helpers.
Rewrites follow the package's check (`git_commit_read` `amend`): a task
branch's own commits may be rewritten even once pushed (the result says when
the push needs `--force-with-lease`), never the default branch, commits already
on it or held by another remote branch (layers above in the same native stack
excepted), or a branch GitHub protects against force pushes.

GitHub work (issues, Projects, PR status and metadata) goes through
`@craftsamo/github-tools`, pinned in `opencode.jsonc` at the same release
Hermes pins. Its `github-pull-requests` skill covers PR mechanics, including
labels, assignees, review requests, milestones and media attachments.

The package's V2 plugin registers the `git-tools.worktrees` strategy, so the
TUI lists its worktrees. `git_worktree_add` creates them at
`~/Worktrees/<repository>/<branch>` on a new branch cut from the fetched
default branch, the layout the Hermes workspace uses; it does not move the
session. `git_worktree_read` and `git_worktree_remove` read and remove them.
`plugins/builtin-worktree-tools.ts` removes the built-in
`opencode_worktree_create` and `opencode_worktree_remove` from the tool registry;
worktree listing and session moving stay available.

Custom tools run without OpenCode's permission rules, so each enforces its own
limits. Tests: `bun test lib/custom-tools lib/permissions`. `node_modules` is
gitignored, so in a task worktree run `../worktree-setup.sh` first (it links
the live checkout's copy); without it the suites that need zod skip.

Rendered web UI checks come from `@craftsamo/web-ui-tools`, pinned in
`opencode.jsonc`. `webui_page_read` and `webui_image_read` measure and never
ask; the two `webui_screenshot_*` tools save under `~/Downloads/web-ui-tools`
and ask through the `webui_*` rule. `install.sh --deps` installs its browser
engine (`web-ui-tools-cli engine install`).

The desk (`~/Workspaces`) comes from `@craftsamo/desk-tools`: its projects,
drafts and inbox, and a trash that things come back from. `opencode.jsonc`
pins the plugin and `mise/config.toml` its command line, `desk-tools-cli`, at
one release (a test holds them together). What the desk is stands in
`~/.config/desk-tools/layout.json`. Reads never ask and leave out what the
layout marks restricted. Writes ask through the `desk_*` rule, all but
`desk_project_link`: it puts the links to a project's clones in order, which
are derived and can lose nothing. A person alone empties the trash, in a
terminal (`desk-tools-cli trash empty`; `--check` shows what would go); the
shell rules and a policy refuse it to every agent.

A service of the package keeps those links in order without anybody asking:
`desk-tools-cli service install --clearance restricted` registers a LaunchAgent
that runs at logon and every ten minutes, as the chat packages do for their
sync. So a repository that `ghq get` has just cloned appears in
`~/Workspaces/<area>/<project>/github` by itself, once the project's record
names its owner (`desk_project_edit`). `desk-tools-cli links --clearance
restricted` does it at once, `--check` says what it would do, and
`desk-tools-cli service status` tells how the last run ended. Install the
service again after a new release or a new Node: it records both paths.

All global instructions live in `AGENTS.md`, by choice: this config uses no
`instructions` array, so there is one place that V1 and V2 both read (V2 loads
such an array since 2.0.30).

## Project config for this repository

The repository root holds its own `opencode.jsonc`, loaded only for sessions in
this checkout or one of its worktrees (`install.sh` links directories, never
that file). It adds what work here needs on top of the global config:
references (`hermes-agent`, `private-dotconfig`, `agent-skills`, `opencode`)
with their descriptions, `external_directory` allows for the two local
checkouts and the cached `anomalyco/opencode` clone, and an edit deny on that
clone (a refresh resets it). Editing the local checkouts keeps the global
`edit` ask: they are live, since `~/.hermes` links into them. Paths are spelled
from `~`, because a relative path resolves from the file and a task worktree
would point elsewhere. Worker, worker-deep and refactorer reset
`external_directory` to ask, so they still ask to reach them; a Hermes write
run's session ruleset does the same (its reference clones aside). Descriptions
reach every agent's instructions, and this repository is public: keep them
free of private details.

## Permissions and policies

Two layers decide what an agent may do:

- **Permissions** (`permissions` in `opencode.jsonc` and in each agent file)
  allow, ask or deny. Agent rules are appended after the global ones and the
  last match wins, so an agent that starts its shell rules with `"*": ask`
  turns every global shell deny back into a prompt unless it repeats it.
- **Policies** (top-level `policies`, `tool.use` statements on
  `<action>:<resource>`) are hard denies checked after permissions and saved
  "Allow always" approvals. OpenCode 2.0.25 renamed the action from
  `permission` and moved the key out of `experimental`; it skips a statement
  it does not recognize with only a log warning, and a test keeps every
  statement in the current shape. They never prompt, never
  grant, and project configuration cannot lift the global ones. Keep only
  never-allowed operations there: `sudo`, disk wiping, shutdown, environment
  dumps (`env`, `printenv`), the `keystow` commands that reveal a value (`get`, `export`,
  `backup`, `rekey`, `run`), remove or replace one (`rm`, `import`,
  `restore`) or approve a declaration (`allow`), the writable interface
  (`keystow` or `keystow --`; use `keystow help` for usage), `gh repo delete`
  and printing the GitHub token. A denied call fails with
  `Blocked by configuration policy`. Invalid statements are dropped with a
  warning in the server log, so check it after editing.
  Command patterns are best effort, not a sandbox: a pattern is held against
  a command as written from its first word, so a path or a runner before it
  (`/opt/homebrew/bin/keystow get`, `pnpm exec keystow get`) is no policy's to
  refuse and falls to the permission rules, which ask. The no-argument rule
  matches only the exact text the scanner receives (the bare name, a quoted
  name, an absolute Homebrew path, `command`, `exec` or `pnpm exec` before
  it), each bare or followed by a single `--`; the shell scanner
  emits no resource for builtins such as `export -p`, so they run unchecked;
  and an interpreter or a script can still reach the same data.

Reading or editing outside the Location asks: since 2.0.25 the built-in rules
allow it, and the global `external_directory: *` ask restores the prompt. The
skill directories and OpenCode's own scratch directory (`os.tmpdir()/opencode`)
stay open after it. Agent rules come last: the read-only subagents allow
outside reads in their own rules, and Plan allows the source checkouts
(`~/ghq`, `~/Worktrees`), where it reads the repositories beside its own;
credential stores elsewhere in the home directory keep asking. Build does not:
the same action gates a shell's working directory, so its allowed commands
would run in the live checkouts unasked. Worker, worker-deep, refactorer and
design reset `external_directory` to ask and so ask for those directories
too.

Keep the matching permission denies as well (a test checks every shell
policy has one): they still hold if a policy is skipped. A run Hermes' Engineer
commissions gets that package's ruleset plus Engineer's `rules` setting, works in a
copy ("Sessions in an agent's copies"), and the global `policies` hold the hard
denies. Custom plugin tools pass through
neither layer and enforce their own limits.

Machine-local skills and agents follow the same convention: a cloud agent must
neither list them nor read them. They are told by their names, which begin with
`local` (a skill's folder and name with `local-`), so a rule here covers them
without naming one. The skills are denied for every agent and re-allowed only in
the layer of the agent that owns them; the agent and skill files are read-denied
in the global rules and in every agent file (their `read *` allow would otherwise
win); and the allowed shell dumpers are denied on their paths, best effort like
the `.env` rules. The read and dumper denies are repeated as hard policies, so
they hold even where an agent's own rules would lift them.

Patterns are whole-value wildcards where `*` also matches `/`. A file at the
Location root has no directory part, so match secrets with `*.env`, `.env.*`
and `*/.env.*`, never `**/.env`. A shell rule sees each command as written:
an environment prefix, a wrapper (`env`, `sh -c`) or a tab matches no allow
and asks, but options before git's subcommand (`git --no-pager push`) land in
`git *`. So the gated git verbs and the remote writes ask again as
containment patterns (`*git* push *`), and `gh` aliases, extensions and
`gh pr -R … merge` ask the same way; `lib/permissions` checks these forms
against the config. To compare the resolved rules before and
after an edit, read `/api/agent` from a private server whose
`XDG_CONFIG_HOME` points at the candidate config (query it twice: the first
request for a new Location returns an empty list).

## Sessions in an agent's copies

Hermes' Engineer works in copies of repositories below
`~/Worktrees/engineer` (`hermes/docs/ops/plugins.md`). What a command leaves
there can name a program or lead to a file, so `lib/agent-copies` keeps a
session of OpenCode in a copy inside the sandbox of the agent's own shell. It
asks nothing: a request is allowed or refused with its reason. Every other
folder stays as it is.

- **Commands** run in the sandbox or not at all: the copies' settings
  (`opencode.jsonc` there, linked by `install.sh`) name that shell, and turn off
  snapshots and formatters.
- **Files** are opened by the sandbox, the instructions at a copy's top too:
  `read`, `write`, `edit` and `patch` work on what it hands out, in a private
  `agent-copies-*` folder in `$TMPDIR`, and what changed is written back
  through it. Your rules judge the path the model named; a session whose rules
  deny `edit` by absolute path also needs `edit` `*/agent-copies-*/*` as `ask`.
- **Other tools** are those of `tools.ts` alone (search with `rg` in the shell),
  the list of changes is the plugin's, and a skill that is not yours is read
  through the sandbox. The plugin is last in `plugins`. A hook of another plugin
  runs before it, outside the sandbox: none may open a file that a call in a copy
  names, since even a refusal can tell what the file holds.
- **A repository's own agents are not used in a copy:** every agent is what it
  is in the folder of the copies, whose settings no command writes.
- **What you see:** no undo, no formatter, a `git status` by hand in a copy
  refuses (`git -c index.threads=1` goes ahead), and in a terminal the app opens
  there, Ctrl-C does not stop a program.
- **Limits you live with:**
  - The web tools can send out whatever a session read, and a host name can
    resolve differently when the page is fetched.
  - The GitHub read tools use your token, so they read your private
    repositories.
  - A `.claude/settings.json`, `.vscode/tasks.json` or `.envrc` written in a
    copy runs when you open the copy in the tool that reads it.
  - Open a copy at its top, never a folder in it: such a folder can hold an
    `opencode.json` or `.opencode/plugins` that a command wrote, and OpenCode
    then starts programs with your rights. `repository_open` and the sandbox,
    not this plugin, keep such settings away from a copy's top.
  - Without the linked settings, command files, yours and the repository's, run
    their lines outside the sandbox.
  - Leave a session in its copy. Moved to another folder it takes its history
    along, and with it what OpenCode itself read where a link had been put in
    the place of the copy's `AGENTS.md`.

Tests: `bun test opencode/lib/agent-copies`, after every upgrade of OpenCode too.
They look at what arrives at a model: OpenCode's provider for Claude takes the
instructions before this plugin's hook, so `claude.ts` hands them over once more.

## Delegation and progress in V2

V2's `subagent` tool takes `agent`, not V1's `task` / `subagent_type`.
Agents and permissions use the native V2 shape: agent files under `agents/`,
`model: provider/model#variant`, and ordered `permissions` lists with the V2
action names (`shell`, `subagent`, `edit`). Keep each agent entirely in one
format; V2 does not merge V1 and V2 fields inside one agent. The last
matching rule wins, and an agent's rules come after the global ones.

`hidden: true` hides an agent from both interactive discovery and the model's
subagent catalog; no agent here uses it, so the fourteen specialist subagents
are visible. Hermes drives the plan, build, review, debug and design primaries
through the API like a person does. Visibility is not authorization:
caller-specific permissions decide which specialists may run.

- Plan allows read-only exploration, research, diagnosis, and review, but not
  `general`, `worker`, `worker-deep`, `refactorer`, or `verifier` (which can
  apply formatters).
- Debug and Review exclude editing agents and ask `verifier` for checks only,
  never formatter application. Build may request scoped formatter application.
- Build allows the project's own scripts and installed tools (`nps`,
  `pnpm run`, `pnpm exec`, `npm run`) and still asks for anything naming
  `deploy`, `publish`, `secret`, `--remote` or `--prod`: a best-effort list,
  defense in depth rather than a sandbox. Worker, worker-deep, refactorer,
  debugger and verifier reset shell to ask and restate the plain reads (`cat`,
  `head`, `tail`, `wc`, `ls`, `grep`, `rg`, `ps`) after it. Refactorer and
  debugger then ask again for a redirect or a write flag (`--fix`, `--write`,
  `-u`, `--output`) on an allowed check, and refactorer allows a typecheck
  only with `--noEmit`: a best-effort list against a check rewriting files or
  snapshots unasked, not a sandbox.
- Design (`agents/design.md`) shows a person what a product will let them do
  before it is planned: static HTML mocks and diagrams, self-contained so they
  open offline from a chat. It reads the repository and writes only under a
  `.agent/` drafts directory (under Hermes, exactly the run's output directory).
- Plan and the built-in Explore explicitly deny edits, overriding the global
  `edit` ask rule. Plan retains its exception for `~/.opencode/plan/*`; writing a
  plan file still requires the user's explicit request.

New subagents use their configured model, otherwise the parent's model; the
specialists in the route table below take their route's first usable model
instead ("Model fallback for agents"). A user-requested per-call `model` override takes precedence. General and the
built-in Explore have no model configured and inherit the parent; use the
specialists for their role and cheaper default models. Primary sessions retain
their selected model when switching agents; the agent configuration is not a
guarantee of the model currently selected in a session.

`experimental.todo` turns on V2's native `todowrite` tool (2.1.0), which keeps
a session's execution steps as `Phase{N}.{m} - <task> (executor)` and draws
them in the TUI timeline and sidebar (the TUI only). Each call replaces the
whole list and returns only counts and the in-progress item, and there is no
`todoread`. The sidebar keeps showing the last list after a compaction, but
the model keeps only what the summary and the recent turns say, so
`AGENTS.md` `<PlanHandoff>` has it resend the list after one and restate
unfinished work in its replies at handoffs. Plan and Build reach the tool
through the default allow; Debug, Review and Design ask for everything else,
so they allow it by name; every specialist subagent denies `*`, so the list
stays with the primary. Plan asks the user to switch to Build before
execution. Do not create local TODO files or claim that a list was
registered. Durable work still uses GitHub Issues and Projects when
requested. The flag is experimental: while it is off or the tool is gone, the
same list is kept in the conversation.

Empty directories carry a `.gitkeep` so the skeleton survives a fresh clone.

`skills/` holds only the skills that depend on opencode itself — its
subagents, custom tools, or the Plan/Build handoff. Skills any agent can
follow live in [`agents/skills/`](../agents/README.md) and are picked up here
too, since opencode scans `~/.agents/skills` alongside this directory.

## Parallel and background work

The global `ParallelAndBackgroundWork` instructions schedule necessary work by
dependencies, not a fixed count of simultaneous tasks. They add no plugin,
scheduler, permissions, or model changes. Agent-specific restrictions still
apply, including Plan's read-only boundary and Hermes's explicit-review rule.

Parallel execution and background execution solve different problems:

- Start independent questions together, with a distinct scope and expected
  evidence for each specialist. Do not duplicate investigation or manufacture
  tiny tasks to fill parallel slots.
- Use `background: true` when the parent can do useful independent work. When
  the next decision needs the results, wait for them; those calls can still run
  in parallel. Never implement a guess while the needed investigation runs.

| Work                                                            | Useful work while it runs            | Dependency boundary                                         |
| --------------------------------------------------------------- | ------------------------------------ | ----------------------------------------------------------- |
| Independent code, specification, and test-layout investigations | Gather other relevant facts          | Collect answers before choosing the implementation          |
| Review of a frozen change                                       | Prepare the PR explanation           | Resolve findings before committing                          |
| Checks after formatting                                         | Review the diff or prepare a handoff | Collect required check results before reporting completion  |
| A task-owned development server                                 | Prepare the browser check            | Confirm readiness before use; stop it when no longer needed |

Complete authorized formatting before review or verification. Hold the target
files/ref stable until results return. Review and checks may overlap only if
the checks do not modify those files; commands that share build outputs, test
databases, ports, or other mutable resources must run sequentially unless
isolated. A verifier's requested command order still applies. Development
servers belong to an authorized shell workflow, not verifier.

Use completion notifications rather than polling. Keep outstanding tasks in the
conversation, collect results where their dependents need them, and distinguish
passed, failed, skipped, and blocked work. Launching a background task is not
evidence that it passed. Retain background process handles for readiness and
cleanup; never stop an unrelated existing service.

If limits or contention appear, pause new launches on the affected resource;
do not change models, restart tasks, or widen permissions to bypass them. The
model fallback below chooses a route but neither reserves quota nor
guarantees that concurrent launches fit the provider's limits.

This is an operating policy, not a measured speedup. Evaluate elapsed waiting,
duplicate work, and limit errors during normal use before adding scheduling
machinery or changing the policy.

## Model fallback for agents

The npm package `@craftsamo/opencode-model-fallback` (pinned in
`opencode.jsonc` and `package.json`, listed under `plugins` after Quota)
launches a routed agent on the first usable model of its **route** and moves a
session to the next usable one when its model hits a limit. A route is the
models `options.routes` lists for an agent, in order, written as `/models`
name them:

```jsonc
"explore-small": [
  "claude-agent/claude-haiku-5-5#low",
  "openai/gpt-6-luna#low",
  "anthropic-credit-team/claude-haiku-5-5#low",
  "anthropic-credit-main/claude-haiku-5-5#low"
]
```

The model says where a step runs: a provider listed in `creditLanes` is a
credit lane ("Console credit lanes" below), and anything else runs on its
provider's active login. A step without a variant
stands for every variant, and a move keeps the session's. The first step's
model is the one the agent's own file names; a test keeps the two in step.

**What the package does.**

- **Launch.** A new subagent starts on the first usable step of its agent's
  route, whatever model its definition names; its prompt and permissions stay.
  A step is usable when OpenCode lists its model (enabled, active, able to
  call tools, with the variant) and it is not cooling down, and
  `lib/fallback-steps` does not refuse it. An explicit model, a continuation of
  an existing child and an agent with no route are left alone. When every step
  is refused, the launch goes ahead on the agent's own model, as OpenCode would
  have made it; nothing falls back to credits.
- **Move.** A session, a primary agent's or a subagent's, whose model hits a
  limit moves to the next usable step after its own and retries at once,
  keeping its variant when the step names none. A limit is a quota error, a
  rate limit whose provider asked for a wait longer than ten seconds, or what
  `lib/fallback-steps` names a limit (below). A subagent with no step left
  stops, so its parent gets the failure; a primary agent is left to OpenCode.
  A session moved to a model that is not a step of its route (`/models`) is
  off its route: nothing moves it, and nothing moves it back.
- **Cooldowns.** A model that hit a limit is passed over for the wait the
  provider asked for (else one hour), in `~/.local/state/opencode-model-fallback/cooldowns.json`,
  which survives a restart.
- **Notices.** A launch that changed the model, or found no usable step, starts
  its result with a `[Model fallback: …]` line. OpenCode 2.3 runs subagents in
  the background, so a move there is recorded in the child session's metadata
  (`opencode-model-fallback.moves`), not in the parent's result.

**What `lib/fallback-steps` judges.** The local plugin answers the package's
`usable` and `limit` questions for this setup and shares windows from its
`limited` event. A step is refused while:

- its login has no approved login: an OAuth login (a ChatGPT login, the xAI
  device login), or the Claude Agent provider's external Claude Code login
  while OpenCode reports no problem with it (Claude Code missing or signed
  out);
- Quota reports its login's window exhausted (fresh, or until the reset an
  empty window gave). Missing or stale data is no reason to pass a login over.
  A provider listed in `spendCredits` (`openai`) stays usable while Quota 6's
  export reports its login's paid credit balance above zero, so Codex spends
  the credits on the same step instead of moving on. A balance that is zero,
  missing or unreadable keeps the refusal. The balance is taken however old
  it is: once the credits run out, Codex's limit moves the session as any
  other;
- its credit lane is known empty (below);
- a limit holds its window. The package cools down only the model that hit
  a limit, but a window is shared: the Claude Code login (every
  `claude-agent` model but Fable, which has a window of its own on the same
  account), a credit lane (every model of it), or a subscription provider's
  login. The hold is in memory and lasts for the end the limit gave.

It takes two more errors for a limit, which the package's own rule misses: a
lane's empty balance and a lane's refused key. What the plugin keeps (a lane's
tries and refusals) is in `~/.local/state/opencode/fallback-steps.json`.

Missing, stale or unreadable data keeps a step, not a quota error. No
independent balance/entitlement check is performed. Variants and permissions
are unchanged.

| Role                               | Steps, in order                                                                    |
| ---------------------------------- | ---------------------------------------------------------------------------------- |
| explore-max                        | claude-opus-5-6 xhigh → gpt-6.2-sol xhigh                                          |
| explore-high                       | gpt-6.2-sol high → claude-sonnet-5-6 high                                          |
| explore-medium                     | gpt-6.2-sol medium → claude-sonnet-5-6 medium                                      |
| reviewer                           | gpt-6.2-sol medium → claude-sonnet-5-6 medium                                      |
| worker, refactorer                 | claude-sonnet-5-6 medium → gpt-6.2-sol medium                                      |
| worker-deep                        | claude-sonnet-5-6 high → gpt-6.2-sol high                                          |
| explore-spark                      | claude-haiku-5-5 low → gpt-6-luna-fast low                                         |
| explore-small, verifier            | claude-haiku-5-5 low → gpt-6-luna low                                              |
| debugger, reviewer-deep            | gpt-6.3-astra high → claude-opus-5-6 high                                          |
| searcher-deep                      | grok-4.7 medium → claude-sonnet-5-6 medium                                         |
| searcher                           | grok-4.7 low → claude-haiku-5-5 low                                                |
| build, plan, debug, design, review | claude-opus-5-6 (active login) → the lanes; no variant, so a session keeps its own |

Native model IDs are explicit: `gpt-6.2-sol`, `gpt-6.3-astra`, `gpt-6-luna`,
`gpt-6-luna-fast`, `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5`
and `grok-4.7`. The paid lanes close every route in the table as
the very last stops, on the route's Claude model; the searchers have no lane.

Each login leads the work that fits it:

- **The Claude Code login** leads what is long or hard to hand over: Sonnet
  for the worker, the refactorer and worker-deep, Opus for explore-max, Haiku
  for the short lookups and the verifier. worker and worker-deep run the same
  model at different efforts. It backs up what the ChatGPT window leads:
  Sonnet behind Sol, Opus behind Astra.
- **The ChatGPT window** leads the read-only work in between: Sol for the
  reviewer, so that a second model family reads what Claude wrote, and for
  explore-high and explore-medium; Astra for the debugger and the deep
  reviewer. It backs up the rest but the searchers: Sol behind the workers,
  the refactorer and explore-max, Luna behind the lookups. An Astra route has
  no Sol step: both draw on the one ChatGPT window, so a limit on Astra holds
  Sol too. Its fast mode (the `-fast` models, priority processing of the same
  model at 2.5x the included usage) is kept for explore-spark's backup step
  alone, a short lookup the parent waits for.
- **Grok** leads both searchers, the work that fits the xAI subscription's
  weekly pool, which `x_search` draws on too.

There is no
free-tier, API-key or environment-variable escalation; a subscription step
must run on an approved native OAuth account (a ChatGPT login or the xAI
device login) or on Claude Code's own login through the Claude Agent
provider. Neither plugin buys
credits, enables auto-purchase, or changes account settings or logins.

The primary agents (build, plan, debug, design, review) run Opus: a session
that hits a limit moves through the active login and then the
lanes, in its own variant.

**Shared information.** `lib/fallback-steps` reads Quota's public JSON export (v2 from Quota 5,
v3 from Quota 6) each time the package asks whether a subscription step is usable:
`$XDG_CACHE_HOME/opencode/quota-export.json`, or
`~/.cache/opencode/quota-export.json`. Quota's `system.exportFile` setting is
enabled in `opencode-quota/settings.jsonc`. Quota's background service rewrites
the file after its own checks; the selector does not fetch usage, run the Quota CLI, start
timers, read internal caches or patch Quota.

Rows are matched to the active OpenCode connection being weighed. In v2
a row's `sourceId` is the connection ID. v3 has none: a row's `account` is the
login's label (with the plan after it in parentheses for ChatGPT), so a login
matches by a label no other login of the integration carries, and the
integration's only login owns every row. Two rows for one window are logins
Quota cannot tell apart and match nothing; a login without a usable label
next to others stays unknown. The Claude Agent login has no token OpenCode
could read: its usage is Quota's Claude rows, which Quota reads from Claude
Code's own login (the default config directory), so that login owns them
alone. Only the
5h and Weekly rows decide, and at least one must be present: some ChatGPT plans
have no 5h window, xAI exports only its weekly pool, and an exhausted ChatGPT
account may export just one row. If
either window is at 0% the provider counts as exhausted, since credits may
already be spent behind the scenes. Model-specific rows (such as Claude Fable,
weekly too, which v3 tells apart by row id), Monthly usage credits and Code
Review rows are ignored. Published 0% (or less)
counts as empty, even if rounded.

**Freshness.** The export is rewritten only when Quota checks its providers,
so it can be old. An empty window with a reset time still in the
future is trusted at any age, because a window cannot recover before its reset
(the reset time is the expiry). Anything else, including "quota remaining",
needs the provider's `fetchedAt` to be at most six minutes old with no window
past its reset; rewriting the export does not renew its data. Quota checks a
provider only when something asks (the TUI's sidebar, `/quota`, a model turn,
a limit), and the sidebar's asks at most every `minIntervalMs` (two minutes
here, five by default); six minutes leaves room for that and a missed check.

With no TUI open nothing asks, so a question about a subscription step whose
provider's rows are missing or stale asks Quota itself to check that provider,
through the RPC its TUI uses (`slkiser.opencode-quota`, method `refresh`,
reason `poll`). The answer does not wait for the check: the package gives a
question two seconds, and a check takes about one, so the step is weighed on
the export at hand and the next question reads the rewritten one. Questions at
the same time share one check, and the same provider is asked again no sooner
than a minute later. That RPC is Quota's own, not a published interface:
re-check its id and input when bumping Quota (`lib/fallback-steps/quota-refresh.ts`).

When that fails too (no Quota, an RPC that changed), or before the first
export, the step is usable. A different account's rows cannot refuse a step.
A partial multi-login export can still use complete matching-account rows.
This is a best-effort launch preference, not an exact prediction of whether a
task fits its remaining quota.

**What changed from the old `lib/subagent-fallback` plugin (since removed).**

- There are no protected-child markers and no transport or context guards: a
  child launched on a step is an ordinary session, and nothing checks its
  requests' host, auth or size.
- There are no last-resort credits: when every step is refused, the launch
  goes ahead on the agent's own model, as OpenCode would. Missing Quota data
  still launches, so this is not a global prohibition on credit charges.
- Any routed session moves on a limit, not only Claude ones: a Sol reviewer
  moves to Claude, and a primary agent moves through its route too. The
  `pinModels`, `primaryRoute`, `creditsLastResort`, `creditCooldownMs` and
  `primaryFallback` options are gone.
- On OpenCode 2.3 subagents run in the background, so a move is recorded in the
  child session's metadata (`opencode-model-fallback.moves`) rather than in the
  parent's result. Notices read `[Model fallback: …]`.
- Window holds are in memory; a restart forgets them (the package's cooldowns
  and the lanes' tries and refusals survive it).
- The retry recorder is gone: the package reads the provider's own wait.

**Setup.** The package needs OpenCode 2.1.2 or later. Keep the package listed
after Quota, with only `lib/agent-copies` behind it, and bump it
deliberately: re-check the `usable` and `limit` answers and the `limited`
event. Run the tests from the repo root with
`bun test opencode/lib/fallback-steps`;
no test-runner script or new dependency is installed. Tests use
synthetic public exports and mocked OpenCode transports; they do not probe
providers or establish real billing/entitlement behavior.

Options of `lib/fallback-steps`: `creditLanes` (ordered provider IDs; `[]`
turns the lanes off). The
package's own settings (`max_wait_ms`, `cooldown_ms`, `cooldown_scope`,
`state_dir`) keep their defaults.

## Console credit lanes

`lib/fallback-steps` spends Console API credits (see
"Accounts") through `options.creditLanes`, a list of provider IDs. A route's
step on a lane provider is a credit lane step; an empty list turns the lanes
off (the lane steps are then judged like any other provider's). Lane steps
close every Claude route, after the Claude Code login, so the credits are the
very last stops.

- **Launches and moves** follow the route ("Model fallback for agents"
  above): a lane step is passed over while the lane is known empty (below) or
  a limit holds it. The notice names the reason.
- **In flight.** An empty balance (a plain 400 recognised by its "credit
  balance is too low" text) or a bad key (401/403) is a limit on the lane's
  step: the lane is passed over (the package cools the step down for its own
  `cooldown_ms`, one hour; a refused key for fifteen minutes) and the session
  moves to the next usable step, which is the same model on the next lane when
  the route is written that way. Only requests on the session's own model
  count: compaction and title requests never move it. These fail before
  anything is generated, so nothing is billed twice.
- **Probing.** There is no balance API: a lane is probed by use. After its
  cooldown the next request fails fast if it is still empty. Each
  empty-balance error also records a $0 checkpoint for the balance estimate
  below (at most once a minute per lane).
- **Known empty.** A lane whose checkpoint is $0, with no grant known since and
  its renewal still ahead, holds nothing (spend only lowers a balance), so
  launches and moves pass it over until then. Neither time of day is known: a
  grant listed by its date alone (`status.ts grant`, below) counts from that
  whole day, and a checkpoint on a renewal day holds only to the day's end. A
  Console balance above $0 (`status.ts checkpoint`) ends it too.
- **Daily try.** One request a day still tries a lane known empty, for a grant
  that arrives off schedule or an estimate that ran ahead: a day after it last
  refused a request for its balance (or after its own empty checkpoint), or
  at once when nothing shows it refusing: a $0 carried forward by another
  lane's checkpoint, or a Console reading. The refusal is kept by the plugin,
  since the next lane's checkpoint carries this lane forward as an estimate.
  A try that has been neither refused nor followed by a Console $0 ten
  minutes later shows money, and the lane is used again. The tries and the
  refusals survive a restart in `~/.local/state/opencode/fallback-steps.json`;
  removing it costs only a rejected request per lane.
- **Whose wait counts.** OpenCode Quota's `waitForQuotaReset` (on by default)
  sets a rate limit's wait to the reset of any used-up row of the model's
  provider: the Fable weekly window or a lane's
  $0 estimate. The model fallback reads the wait the provider itself asked
  for, which no plugin changes, so a short limit Quota stretched is not taken
  for a limit; it is listed after Quota for that reason.

**Balance.** Anthropic has no balance API, so where no Admin API is available
the balance is estimated: a **checkpoint** (a balance known at
one moment) less the spend since. The spend is OpenCode's own cost accounting
(`opencode stats`) plus Hermes', which spends the same orgs through its
`anthropic` pool (see `hermes/docs/models-auth.md` "Console credit lanes");
leaving Hermes out makes every lane read high within days.

- **Grants.** An org can hold several grants at once, each with its own expiry
  (the next cycle's can arrive days before the current one ends). Spend takes
  the nearest expiry first; what a grant still holds when it expires is lost.
  A grant expires at local midnight of its date.
- **Checkpoints.** `status.ts checkpoint <lane> <balance>` records the balance
  the Console shows now, the most exact reading: record one whenever the
  Console disagrees. An empty-balance error on a lane (see "In flight") records
  a $0 checkpoint on its own. Every lane is re-based together: the named lane
  takes the reading, the others carry their estimate forward (`rolled`), all on
  one Hermes baseline, since Hermes' spend is split between lanes by the
  windows since their checkpoints. A grant expiring since the checkpoint
  re-bases every lane the same way. Without any checkpoint, the cycle's grant
  counts as full at the cycle start.
- **Consistent readings only.** `opencode stats` counts whole local days, so a
  checkpoint keeps the stats window its OpenCode figure came from
  (`opencodeFrom`) and that window's cost then (`opencodeBase`); a carried
  estimate keeps the very run it was computed from. A checkpoint is written
  only when Hermes could be read, the day did not change during the reading,
  and nothing was written since the reading began (the state counts its
  writes in `revision`); otherwise the next reading tries again, and the CLI
  retries or says why. A carried estimate below zero is carried as $0: the gap
  was within the tolerance above, and carrying it would later infer a grant.
  Writers (the Quota endpoint, the CLI, the limit handler) take a lock file beside
  the state that names its holder; one left by a dead process is removed under
  a short-lived guard, and only while it still names that holder.
- **New grants are inferred.** The current cycle's grant is assumed to arrive
  on its renewal day unless one expiring at the cycle's end is known
  (`projected`). When the estimate falls more than $5 (or 10% of the spend
  since the checkpoint) below zero, a grant must have arrived unlisted, since
  an org without a payment method cannot go below zero: one expiring a cycle
  after the latest known is recorded (`inferred`). An empty balance drops inferred grants again.
  `status.ts grant <lane> <amount> <expires> [granted]` lists one from the
  Console (amount 0 removes it).
- **Hermes.** Its spend comes from each profile's `state.db`
  (`session_model_usage` rows billed to `anthropic`, read-only, about 0.1 s),
  as each row's growth since the checkpoint. It is charged in the pool's order,
  `hermes.order` in `lanes.json` (the pool's priorities), each lane taking only
  what it still holds. This is an approximation: the rows do not say which org
  billed them, and Hermes also moves on after a 429 or 401 while the first
  lane still holds credit. If a profile cannot be read, Hermes is left out of
  that run.
- **Pace** is OpenCode's spend on the lane over the last seven days plus
  Hermes' since the checkpoint; "Unused" is what that pace would leave on each
  grant at its expiry.

`~/.config/opencode/credit-lanes.json` holds each lane's `amount`, its
`renewalDay` (the day of the month the plan renews) and its key variable, plus
where Hermes lives and its lane order; it changes only with a plan. Those are
account details, so the file is no part of this repo; the tracked
`lib/credit-lanes/lanes.example.json` shows the shape,
and a machine without the file has no lanes (`/credits` lists none, and the
Quota endpoint answers 404 for each). Every provider in `creditLanes` needs a
lane there, or `/credits` and Quota do not show it and Hermes' spend is never
charged to it. What the lanes learn (grants
and the latest checkpoint) lives outside the repository in
`~/.local/state/opencode/credit-lanes.json` (`CREDIT_LANES_STATE` overrides it).
Three ways to read it:

- `/credits`, or `bun opencode/lib/credit-lanes/status.ts` in a terminal.
- OpenCode Quota. `plugins/credit-lanes.ts` serves each lane as a `quota-v1`
  envelope on `127.0.0.1:47631/<provider id>` (`CREDIT_LANES_PORT` changes the
  port; a cached `opencode stats` run, 30 s), and `providers.custom` in
  `opencode-quota/settings.jsonc` points a remote-api provider at each. Quota
  sends the lane's own key as the bearer token and the endpoint answers only
  that, so no new secret exists. The percentage (of the grants that still hold
  something), the countdown to the nearest of them expiring and, while the
  lane holds something, the pace show in `/quota` (an empty lane is its one
  `Left` row); the dollar amounts the endpoint sends beside the percentage
  (`right`) are checked but not shown. Quota reuses a provider's result for
  `providers.checking.minIntervalMs`
  (5 minutes by default, 2 here) even though the sidebar refreshes every minute,
  so use shows up after that wait and the 30 s cache behind the endpoint.

Quota's own `local-estimate` mode was tried and dropped: it re-reads the whole
history database on every refresh, which is slow once it is large.

## Prompt cache

Anthropic's cache lives five minutes from its last use, per workspace, and a
miss rewrites the whole prefix at 1.25 times the input price (about $1 per
rewrite at 380k tokens on Sonnet 5.6; a read costs a tenth). In one long
session 81% of the written tokens were rewrites, on the subscription and on the
credit lanes alike, from two causes:

- **A pause over five minutes.** `warming` (top level of `opencode.jsonc`,
  `interval` four minutes, `duration` twenty) sends a keep-alive request while a
  session sits idle, and stops twenty minutes after the last real request. It
  covers every recently active session and every provider, the subscription
  included: the documentation has no per-provider switch. The longest pause
  measured was sixteen minutes. Each keep-alive is a real request, a cache read
  at most four times per idle window, and it is not in the session history or
  in `opencode stats`; the service log shows `warming session` lines.
- **A change to the prefix.** Switching between Plan and Build changes the
  system prompt and the tools, and moving to another provider or model starts a
  new cache; warming cannot prevent either. Long conversations are cheaper kept
  in one agent, on one provider.

A move to a credit lane (see above) therefore pays one full write.

## Local model

`bin/llama-serve` serves one local model (an ablated build) through
`llama-server` (Homebrew `llama.cpp`, Metal) on `127.0.0.1:18080`:
`llama-cpp/qwen4-35b-a3b`, the
[OpenUncensored Uncensored](https://huggingface.co/OpenUncensored/Qwen4-35B-A3B-Uncensored-GGUF)
Q4_K_M (36.0 GB + a 1.3 GB MTP file), with a context of 262,144 tokens (256k).

The Qwen4 is Qwen4-35B-A3B (Apache 2.0, released 2026-12-04), a MoE with 3B
active. Qwen reports it ahead of the dense Qwen3.8-27B on its own benchmarks.
OpenUncensored removed the refusal direction by directional ablation and kept
the official chat template. On the Q4_K_M the author measured 1 refusal in 100
prompts without thinking and 0 with thinking, and MMLU (300 questions) of
70.0%, the same as the base. These are the author's own numbers: no KL
divergence or coding benchmark is published, and no independent comparison
exists yet. A LaunchAgent keeps the server running from login, set up once
with:

```sh
llama-serve install   # bin/llama-serve; also status, log, restart, uninstall
```

The Qwen4 needs llama.cpp 1.1.1 or later (Qwen4 support, ggml-org/llama.cpp
PR #33626). Run `brew upgrade llama.cpp`, then `llama-serve install`, which
rewrites the preset and restarts the agent on the new binary (`restart`
alone keeps the old preset).

Then pick the model in `/models`, or `opencode run --model
llama-cpp/qwen4-35b-a3b …`. No route of the model fallback names it, and a
session picked onto it is off its route.

- **Memory (sized for a 48 GB Mac).** `llama-server` runs as a router with
  one preset (`~/.local/state/llama-serve/models.ini`): it starts with no model loaded
  and loads the Qwen4 on the first request. The model sleeps after 30 minutes
  without a request, which frees its memory (the sleeping server keeps under
  100 MB); the next request wakes it in a few seconds and reads the whole
  prompt again. The 36 GB file holds a 14 GB embedding table that llama.cpp
  reads from disk on demand, so about 22 GB of weights stays resident. The KV
  cache is sized for the whole context when the model loads, and the preset
  keeps it as `q8_0` (`cache-type-k`, `cache-type-v`): at 262,144 tokens it
  takes about 4.1 GB. At the earlier 524,288 it took 8.2 GB, and the process
  held about 30 GB with 450k tokens read. With the default f16 at 524,288 it
  took 17 GB, which no longer fit beside the weights: the model loaded and
  then generated at 1.4 tokens/s. llama-server also
  keeps the prompt states of other conversations in ordinary memory, up to
  8 GB (its default `cache-ram`). At the earlier 393,216 one such state took
  5.5 to 7.2 GB, and larger contexts push a 48 GB Mac into swap, which is why
  the context is 262,144 now. Only one copy fits: a second `llama-server`
  loading the model while the agent's is loaded runs both out of GPU memory, and a copy that
  hit the error answers `Compute error` until it is reloaded. The first load
  downloads the quant and its MTP file (fetched through `spec-draft-hf`) into
  `~/.cache/huggingface/hub`.
- **Settings.** `install` writes the preset and the agent from
  `LLAMA_SERVE_CTX` (262144, the `limit.context` of the `llama-cpp` model:
  change them together), `LLAMA_SERVE_PORT` (also the provider's `baseURL`)
  and `LLAMA_SERVE_IDLE` (seconds before the model sleeps), so a change takes
  effect when `install` runs again with it. The model itself allows 1,048,576
  tokens (`context_length` in the GGUF), which does not fit 48 GB.
  Another quant or model is an edit of `write_preset` in `bin/llama-serve`.
  Sampling is Qwen's thinking-mode setting (temperature 1.0).
  `llama-serve run [ARGS]` serves in the foreground instead, from a preset of
  its own (`run.ini`, so the agent's stays as it is), and passes ARGS to the
  router; stop the agent first (`llama-serve uninstall`, and `install` again
  afterwards), since a request to it would load a second copy.
- **Speed (Q4_K_M, Apple silicon).** The preset turns on `spec-type = draft-mtp`:
  the model's multi-token-prediction layers draft tokens that the model then
  checks. With the f16 cache at 131,072 tokens the Qwen4 made 76 tokens/s
  without MTP and 88 with a one-token draft (`spec-draft-n-max = 1`, 79% of
  drafts accepted) over 1,500 generated tokens; longer drafts were slower (78
  at two, 73 at three). With the `q8_0` cache at 524,288 it makes 63 to 71
  (82% accepted), against 76 to 83 for f16 at 131,072 in the same run, and 46
  with 450k tokens in the context. That is slower than the 3.6 was (150 to
  160).
  OpenCode's system prompt and tools are about 34k tokens (8k with an agent of
  few tools). The first request after a load or a wake reads the whole
  prompt: 34.7k tokens took 73 s (about 470 tokens/s, against 640 for f16),
  and 449.5k tokens took 17.9 minutes (about 700 tokens/s for the first 50k,
  about 400 from 150k on). Later requests reuse the cached prefix and read
  only what is new. The provider's `headerTimeout` is thirty minutes so that
  a session near the point where compaction starts (about 195k tokens, about
  six minutes of reading at the rates above) can be read again after a
  wake.
  Five passphrases placed from 3% to 97% of the 449.5k-token prompt were all
  recalled. That is a recall check, not a measure of how well the model
  reasons over that much text. The tool and refusal checks below were made
  with the f16 cache and not repeated with `q8_0`.
- **Thinking.** The model thinks before each answer. The `#none` variant
  (`llama-cpp/qwen4-35b-a3b#none`, or the variant picker in the TUI) turns
  that off through the chat template's `enable_thinking`, for quick questions
  and small edits, and also sends Qwen's non-thinking sampling (temperature
  0.7, top_p 0.8, presence_penalty 1.5). A short arithmetic question was
  answered in 12 tokens without thinking. It shares the prompt cache with the
  default.
- **Tools.** The chat template's tool calls come back as OpenAI `tool_calls`
  and thinking as `reasoning_content`, which the provider reads. The Qwen4
  passed five small tasks (fix, rename across files, implement from examples,
  find a value, read git) through read, grep, edit and shell calls, with both
  the default agent and a smaller agent. It chooses among OpenCode's many
  tools less reliably than the hosted models: give it small, concrete tasks.
- **Warming** reaches this provider too: a keep-alive costs nothing but runs
  on the GPU, and it keeps the model awake for the twenty minutes it lasts.
- **Base model.** If results look worse than expected, compare with the base
  model (`ggml-org/Qwen4-35B-A3B-GGUF`). Its Q4_K_M is split into three files and its MTP sidecar comes as Q4_0,
  Q8_0 or BF16, so change `hf-repo`, `hf-file` and `spec-draft-hf` in the
  preset. Then run `llama-serve install`.

## Accounts

- **Anthropic** (Claude Pro/Max): OpenCode's built-in `claude-agent` provider
  runs the local Claude Code CLI on its own login (`claude auth login`, in
  `~/.claude`), the login Hermes' subscription tiers use too, so both draw on
  that account's limits. Connect with `opencode auth login claude-agent`. An
  `anthropic` OAuth login an earlier setup stored in OpenCode's database goes
  with `opencode auth logout anthropic`: it holds a token of its own, so
  Claude Code's login and the credit lanes stay as they are, and
  `opencode auth list` then shows no `Anthropic` login. OpenCode Quota reads
  Claude usage through Claude Code's login. The models are pinned to full IDs
  (see the provider in `opencode.jsonc`). A subscription limit reaches the
  model fallback as a quota error with its reset only from the OpenCode
  release after 2.5.0 (anomalyco/opencode#69369); on an older OpenCode a
  limit stops the session instead of moving it. `claude` runs inside
  OpenCode's environment, so the keystow folders whose items reach it
  (`global/`, `opencode/`) must hold no `ANTHROPIC_API_KEY`,
  `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL` or `CLAUDE_CONFIG_DIR`: each
  would move it off the subscription login.
- **Anthropic Console credit lanes**: API credits of a Console org (spent
  before any purchased balance and lost at the end of the billing cycle). They
  work only through an API key, never in Claude Code or as extra usage. The
  providers `anthropic-credit-team` and `anthropic-credit-main` read
  `ANTHROPIC_CREDIT_TEAM_ACCOUNT_KEY` and `ANTHROPIC_CREDIT_MAIN_ACCOUNT_KEY`
  from the Keychain project `opencode`; the names are opaque labels. The
  key whose grant ends first goes first in `creditLanes`, so it is spent while it
  lasts. Never name a key `ANTHROPIC_API_KEY`: it would take precedence over
  the Claude Code login. A lane stays inactive while its variable is unset,
  and its models list Fable 5.2, Opus and Sonnet 5.6 and Haiku 5.5 explicitly
  (`canonical` inherits prices, not the model list). An org with no payment
  method or auto-reload fails the request on an empty balance instead of
  billing. The service reads the
  environment at start: a new or rotated key needs `opencode service restart`,
  and `opencode reload` is enough for config only.
- **OpenAI**: built-in ChatGPT login,
  `opencode auth login openai --method chatgpt-browser`.
- **xAI** (the searchers and `x_search`): built-in device login for the xAI
  subscription, `opencode auth login xai --method device`. The login's weekly pool is shared
  with Grok on X, the Grok apps and Cursor. For `x_search`, `XAI_API_KEY` wins
  when set (metered). Quota shows the pool in the footer and `/quota`
  (`enabledProviders` includes `xai`), and the launch selector reads its
  weekly row like the other subscriptions.
- **Google Antigravity** is not connected: Google's terms forbid reaching it
  through a third-party client and suspend accounts that do. Use Google's own
  app or the `agy` CLI instead.

`opencode auth list` shows the stored logins; `opencode auth switch` picks
another one. Credentials live in OpenCode's database, not in `auth.json`.

## Web access

The shared background service listens on `127.0.0.1:49374` and serves the web
UI as well; `opencode service status|restart|stop` manage it. It generates and
keeps its own password, which local clients read from its registration. To
reach it from other devices, expose it to the tailnet with Tailscale Serve
instead of binding OpenCode to the LAN. Port 443 of the tailnet name is the
Hermes Webapp's ([`hermes/docs/ops/mobile.md`](../hermes/docs/ops/mobile.md)),
so OpenCode takes 8443:

```sh
tailscale serve --bg --https=8443 http://127.0.0.1:49374
```

Then sign a browser or phone in with a one-time link (five minutes, single
use; the QR code encodes the first link). `opencode pair` adds the Serve URL
itself ([`zsh/conf.d/opencode-pair.zsh`](../zsh/conf.d/opencode-pair.zsh)),
the same as:

```sh
opencode pair --url https://<machine>.<tailnet>.ts.net:8443
```

Ignore the hint to `opencode service set hostname 0.0.0.0`: that exposes the
service to the whole LAN. Rotating the password (`opencode service set
password ...`) revokes every paired browser.

### Phone notifications

The official iOS app gets its push notifications from the
`opencode-mobile-notifications` plugin. The server's built-in push
(`/api/experimental/push`) and its notification levels do not apply to that
app. `lib/mobile-notifications` wraps the plugin, under the same plugin ID so
the app finds it, and adds the notifications for a waiting run. It uses the
plugin's internal modules and stored callbacks, so the version is pinned in
`package.json`: after a bump, run its tests and send both kinds of
notification to a phone. To set up a phone:

1. Pair the app with the Tailscale Serve URL above: scan the QR code
   `opencode pair` prints, with Tailscale connected on the phone.
2. In the app, open Settings → Notifications, turn notifications on and check
   that the notify plugin reads Installed.
3. Send a prompt from the phone and lock it.

What arrives:

- A notification when a run ends (finished, failed or interrupted), for runs
  prompted from the phone. For a session started on the Mac, turn on Always
  Notify in its sheet in the app. The session's own model writes the text, one
  extra model request per notification.
- A notification when a permission or a question, a subagent's included, has
  waited 30 seconds (`waitSeconds`) without an answer, in a session prompted
  from the phone in the last 30 days or with Always Notify on. It names the
  action and its first resource, such as the command, on the lock screen, in
  the plugin's `language` (`ja` here, English by default). Tap it to answer in
  the app; it stays after an answer given elsewhere.
- The text is encrypted for the phone, so the relay and Apple see only that
  something was sent and when.
- "New activity" instead of the text means the plugin had no usable key for
  the phone, most often because they never exchanged keys. The app does that
  only over HTTPS: check that it is paired with the Serve URL, then quit and
  reopen it so that it tries again.

Delivery needs no route from the phone to the Mac; pairing, the key exchange
and opening the session do.

### Reloading

`opencode reload` (tmux `prefix O`) rebuilds configuration for every loaded
project. Run it after a pull that changes `opencode.jsonc`: the service
watches `~/.config/opencode`, where that file is a link, and does not notice a
change to its target. After changing Keychain secrets, run
`opencode service restart`: the service keeps the environment of the client
that started it.

[`bin/command-shim`](../bin/command-shim) refuses to start `opencode serve`
(a private foreground server) unless `OPENCODE_PASSWORD` or
`OPENCODE_SERVER_PASSWORD` is set. It also pins mise's directories to the
account's real home. Calling it directly (not through a keystow shim) bypasses
secret injection.

## Ignored machine state

`node_modules/` and the lockfiles — see [`.gitignore`](./.gitignore).
