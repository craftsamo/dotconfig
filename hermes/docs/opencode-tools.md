# OpenCode tools

> **No agent of the team drives OpenCode now.** Engineer does the work itself
> ([decision](decisions/engineer-works-itself.md)), and OpenCode is the person's own.
> The package and its guard stay, pinned and tested, for later use, and with them the
> runtime patch that hides a run's notice ("Settings") and OpenCode's own rules for a run
> that Hermes commissions (`opencode/AGENTS.md`). What the page says of Engineer is the
> last setup that drove OpenCode; its settings and its `commissioning` skill are
> in the history.
> An agent that takes the tools up becomes their owner in `agents/ownership.yaml`, which
> lists them as dropped until then.

How Engineer drove the person's OpenCode: who decides what, the
third-party package and its settings, the guard, and rendered-UI checks. It
runs on [craft-agent/opencode-tools](https://github.com/craft-agent/opencode-tools),
whose README is the contract for the tools themselves (runs, roles, rulesets,
requests, worktrees, notifications). Why the package:
[decision](decisions/opencode-tools-plugin.md). Part of the Hermes design docs
— index: [`PROFILES.md`](../PROFILES.md).

## Who does what

OpenCode is the developer. It investigates, plans, implements, tests, reviews,
commits and publishes with its own agents and skills (`opencode/AGENTS.md`),
and owns every technical choice: methods, checks, commit and PR splitting.
Engineer is the person's delegate: it takes a job, briefs OpenCode in plain
prose on what is wanted and why, answers what a run pauses on within the
job's scope, accepts what a run built before the run publishes it, and
reports the pull requests with their evidence. It asks the person to approve
no plan; what still asks is a short list
([decision](./decisions/approvals-by-reversibility.md)), and its own checks
and procedures are not on it
([decision](./decisions/checks-are-not-approvals.md)). People read the
briefs in OpenCode too, and a relay of quoted remarks and step-by-step orders
reads as a subcontract and narrows the run, so a brief is written as
`opencode-tools:brief` says, in Engineer's own voice as the client. It never
edits target code itself, and it sends every code question or change to
OpenCode, however small. A repository's script and any command that builds,
tests, generates or changes something run inside a run as well: Engineer's
own terminal holds reads and local checks, a clone and the files of a job
directory. Engineer's `commissioning` skill carries those
decisions; the package's skills carry the tool mechanics. A design worked out
in conversation is not relayed through Engineer: the person does that in
OpenCode itself, at the terminal or from the phone. The CLI `default` profile
has no OpenCode tools.

| Relationship                 | Owner of decisions                                                                                      |
| ---------------------------- | ------------------------------------------------------------------------------------------------------- |
| The person with Engineer     | The job and its scope; what a new product is for, what is stored and cost; a merge, a release, a deploy |
| Engineer with OpenCode       | The brief (what and why), answers within the job's scope, the acceptance a run publishes on             |
| OpenCode with its own agents | Technical design, methods, exploration, testing, review, commit and PR splitting, a pull request's text |

Work is planned in execution units: one goal that lands in one merge (one PR
or one native stack). The request releases its unit through QA, task-branch
push and PR delivery; never a merge, a deployment, a repository's creation or
a default-branch push. Work that spans several pull requests or sessions is
planned as issues on GitHub, a parent with its units
([github-tools.md](./github-tools.md)); a single change is its pull request.
The issue a run works from (the person's own, or an upstream issue on someone
else's repository) is named in its brief, or for a unit that runs long in the
session's `opencode-tools.issue` instruction entry, and the operating note
tells the run to read it as the specification.

## Shape

| Piece                                                  | Home                                                                        |
| ------------------------------------------------------ | --------------------------------------------------------------------------- |
| Tools and skills                                       | the package, installed at `~/.hermes/plugins/opencode-tools`                |
| The pinned release                                     | `scripts/external-plugins.json`, installed by `scripts/external-plugins.py` |
| Refusals by who started the turn, progress lines       | `plugins/guards/opencode-tools-guard`                                       |
| Roles, notes, rules, roots (`settings`)                | `plugins.entries.opencode-tools` in Engineer's config                       |
| When and how Engineer briefs, starts, answers, accepts | Engineer's `commissioning` skill                                            |

The package is not installed into OpenCode: a session it starts could
otherwise call it. Only Engineer enables it: `opencode-tools` and
`opencode-tools-guard` in `plugins.enabled`, and the toolsets
`opencode-tools-{service,run,request,instruction,worktree,history}` in
`toolsets` and the `cli` list of `platform_toolsets` (which a Hermes app chat
uses).

## Settings

| Setting                | Value and why                                                                                                                                                                                                                                                  |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `roles`                | plan, review, debug, design (read-only) and build (write), each the person's own agent, `caller_model: allow`; the build role's `note` is a run's publication contract                                                                                         |
| `note`                 | Hermes as the client; plain commands; the issue the brief names as the spec                                                                                                                                                                                    |
| `rules`                | per policy, after the package's own: the account tools and the whole `github_*` action denied, the reads reopened; for a write run also its push, as an ask, and seven GitHub writes for one owner, the shell forms of those writes denied, and a few git asks |
| `never_approve`        | `github_*`, the worktree tools and the account tools: a request for one can only be rejected                                                                                                                                                                   |
| `protected_dirs`       | `~/ghq`: no write run in a source checkout, the live dotconfig one included                                                                                                                                                                                    |
| `read_roots`           | the source checkouts and worktrees, the skill directories, OpenCode's config and reference clones; read-only runs only                                                                                                                                         |
| `worktree_root`        | `~/Worktrees`, git-tools' layout                                                                                                                                                                                                                               |
| `target_worktree_root` | `true`, a boolean (with a value that is not one the plugin registers no tool): a write in a worktree under the root names the root as its target, so one kept answer covers every job's worktree ("Cards" below)                                               |
| `wait_seconds`         | 900: the package ends a call 30 s later, inside Engineer's tool limit                                                                                                                                                                                          |
| `notify`               | on, with the entry's `allow_gateway_injection`: a run's next stop starts a turn in its chat or Hermes app conversation                                                                                                                                         |
| `allowed_providers`    | anthropic, openai                                                                                                                                                                                                                                              |
| `require_plugins`      | `[opencode-tools-guard]`                                                                                                                                                                                                                                       |

The `grants` toolset stays off and `unattended` unset: a grant is read only
where no person can answer, and `unattended` would refuse every write in a
chat too.

The notice that starts a turn is written for the agent, so the plugin hands it
hidden and a Hermes app shows only the agent's answer. That needs a local patch
of the runtime
([README "Runtime dependency: local patches"](../README.md#runtime-dependency-local-patches));
without it an app shows the notice among the person's messages.

**Rules.** A session's rules come after the agent's own and reach its
subagents, and the last match wins. So `rules` holds denies, the reads that
reopen a denied action, what a write run publishes by itself (below), and the
few asks a write run needs (its push, git writes the package does not ask for,
`gh stack`), each limited to 100 per policy. An `ask` Engineer could only
reject would stall the run, so what `never_approve` holds is denied or
allowed, never asked. An `allow` or `ask` that
overlaps a person's own deny would reopen it: the build agent's own asks
(deployments, publications, secrets) stay where they are, and the global
`policies` hold the hard denies no session rule can lift. What every run is
denied whatever the settings (shell pushes, git configuration, forced
discards, secret files, its own tools) is the package's. Both policies also
deny the exact shell command `keystow` with no argument (`ls` and `--help`
fall through to the agent's own rules), since that interface can change items.

**Reads outside the worktree.** A read-only run reads `read_roots` without
asking. A write run has none: the package checks the directory of a shell
command under the same action as a read (`external_directory`), so a root
would let the run work there. For the same reason `rules` allow no directory
outside the worktree, for either policy: an allow for the Hermes runtime's
checkout would let a run's shell work, unasked, in the code the gateway runs.
So a write run asks for every read outside its worktree. Where it needs many,
of the runtime's source or of a pinned package's, it copies the directories it
needs into the temporary directory OpenCode gives every run, with one command,
and it and its subagents read them there: the package allows that directory
for both policies. The run's note says so, and Engineer approves the one
request. The copy is the working tree as it is, the pin with its local
patches; it is made for the job, never written back, and a later job makes its
own. A read of any other checkout still asks each time.

**Publication.** A write run publishes its own work on the person's
repositories, once Engineer has accepted it
([decision](./decisions/approvals-by-reversibility.md)). The `write` rules
deny `git_push_send` and ask for it in a working tree
whose path holds `/Worktrees/`, the worktree root's name, so a push waits for
Engineer's answer and everywhere else it is denied, and they allow
`github_pr_create`, `github_pr_edit`, `github_pr_ready`,
`github_stack_link`, `github_issue_edit`, `github_issue_comment` and
`github_project_item_edit` for one owner. A GitHub tool names the repository
or board it writes, in lowercase, so the rule's resource is `<owner>/*`: the
example carries the placeholder `example-owner`. The shell forms of those writes are denied
(`gh pr`, `gh issue`, `gh release`, `gh workflow run` and a `gh` call with a
flag before its group, beside `gh api`, `gh repo` and `gh project`), so a run
reaches GitHub through the tools and their owner check. The rules match a
command's text and are no sandbox: they close the ordinary way around the
tools, not every spelling of it. Every other GitHub write stays denied for
every owner: a merge, a pull request's close or comment, an issue's creation
or close, a release, a workflow run, a repository's settings.

The build role's `note` is the other half, and it sets the order. Until
Engineer says it accepted the work, a run commits and reports: what it built,
the checks it ran with their output, `git_push_read`'s preview and each PR's
head, base, title and body. It pushes nothing and writes no PR or stack: an
edit, a ready mark and a link wait as an opening does. On the person's own
repositories Engineer's word then releases it: the note overrides the
package's own "do not push" and has the run send the push it previewed, which
waits for one more answer (below), and open each PR as its `pullrequest`
skill says. What is accepted is what
leaves, and what leaves is commits: Engineer reads each commit and each
layer's diff against the one below, the run brings in the base's latest
state before it reports and previews again before it sends, and a branch or
a commit that differs from what it reported is reported again instead of
pushed. A later change to a pushed branch or to a PR's text waits the same
way. The unit's issue is the plan's record and is not held back: the run keeps
it current from its kickoff, as its `github-delivery` skill says. On any other
owner's repository, and wherever the brief holds publication back (the
person's fork of someone else's project is their own repository by its owner),
the run pushes only when Engineer says the person agreed and writes nothing on
GitHub. Engineer opens those PRs with its own `github_pr_create` on its card
([github-tools.md](./github-tools.md)); from a fork, which that tool cannot
open from, it hands the person the agreed text and the link that opens it.

A run stays on its session's branch. The package binds a session to the
branch it was started on and refuses to continue one that ended a turn on
another, so a run that checked out a new layer could take neither Engineer's
word to publish nor a correction, and its worktree could not be left. The
note makes the session's branch the top of the job's stack
(`<issue>-<slug>/top` for a tracked unit): the run commits the work there and
cuts each lower layer below it with `git_rebase_split` `at`, which checks
nothing out, never with `add`.

**A push is a request Engineer answers.** The rule holds it back until
Engineer approves, so a run that skips the order cannot push unseen, and
Engineer rejects a push that comes before its acceptance, with the reason. The rule
does not know whether Engineer accepted, and a push names only its worktree,
so no rule tells one owner's repository from another's either. For a pull
request's writes no rule holds the order at all. The note and Engineer's
`commissioning` skill hold these
([decision](./decisions/checks-are-not-approvals.md)).

What Engineer sees when it answers is the call. git-tools names the working
tree as its only resource, which is all a rule sees, but puts the call's
arguments and the prompt a person would read into the request's `metadata`,
and the package shows both: the arguments as the request's `text` (the remote,
each branch with the commit it sends and the remote commit it expects, the
findings it lets through) and the prompt as its `tool_message`, which says
whether the push is forced. An approval repeats that `text`. The run still
says first what it is about to send, and Engineer approves only when the
request, that word and the work it accepted agree; git-tools refuses a branch
that is not at the commit the call names. A request whose `text` is only the
working tree's path carries no arguments and is rejected.
`git_commit_verify` runs a command at each commit, and its request shows that
command the same way. It is asked for by the person's own OpenCode
configuration and not denied here, since a run can run any code through the
tests it writes, and a deny would only take away the check of each commit.

An `Allow always` the person saves in OpenCode for a push in a working tree
settles later pushes there without Engineer. It is theirs to give, only they
can save one (an answer from Engineer is `once` or a rejection), and their
OpenCode configuration is not changed to prevent it.

A rule sees a tool and its target, never what the call carries. Which
branches and which remote a push names, whether it replaces commits on the
remote, a file attached to a pull request, a board it is put on, a label or
milestone an edit creates and whom it assigns reach no rule, and a run's
subagents take the rules without the note. The note states each as a limit:
the run's own task branch and stack layers, to `origin`; a leased update
after a rebase or a fixup as the only push that replaces commits; the run's
own pull requests, issue and board item; nothing attached, no board, no new
label or milestone, nobody assigned or mentioned but the owner; no
publication by a subagent. git-tools itself refuses the default branch and a
forced push over commits it has not fetched or onto a protected branch, and
leases every push on the commit its preview saw. Beyond that, these limits
hold because the run follows its note, and Engineer reads the preview and
each pull request's words before they leave, then the pull request on GitHub
before it reports: what must be enforced belongs in the packages, never in a
wider rule.

A run never merges, releases or deploys. Engineer does so only when the
person asks, on the card of that call.

**Cards.** Every write of the package asks for its approval card: a start, a
steer, an interrupt, a fork, a reply to a run's request, an instruction entry
and a worktree change. The cards are the package's and stay; Engineer's
contract adds no approval of its own on top of them. A card is shown unless
an answer the person kept covers the call, and an answer is kept for one tool
on one target. `target_worktree_root` is what makes that target the same for
every job:

| Call                                                                                                                        | Target                   | Its card                                                                                  |
| --------------------------------------------------------------------------------------------------------------------------- | ------------------------ | ----------------------------------------------------------------------------------------- |
| In a job's worktree: a start, a steer, an interrupt, a reply, an instruction entry, entering a further worktree, leaving it | the worktree root        | none once each is answered `always`                                                       |
| In a repository's checkout: a read-only start, entering a worktree from it, a reply to a request the read-only run stops on | that checkout            | at the repository's first job, so two or three there; none once each is answered `always` |
| `opencode_run_fork`                                                                                                         | either                   | every time: no answer is kept for it                                                      |
| Any other target                                                                                                            | the directory it runs in | every time                                                                                |

An answer names the tool, not its arguments: a start with `fork: true` works
on a copy of a session and is covered as any other start is.

A kept answer is an entry of `command_allowlist` in Engineer's configuration,
named after the tool and its target:

```yaml
command_allowlist:
  - 'plugin_rule:opencode-tools:opencode_run_start_write:["/path/to/Worktrees/"]'
  - 'plugin_rule:opencode-tools:opencode_run_start:["/path/to/checkout"]'
```

The path is absolute, the worktree root with a `/` at its end and a checkout
without one. For the worktree root an answer can be kept for each write
tool of a run but the fork (`opencode_run_start`, `opencode_run_start_write`,
`opencode_run_steer`, `opencode_run_interrupt`, `opencode_request_reply`,
`opencode_instruction_set`, `opencode_instruction_remove`,
`opencode_worktree_enter`, `opencode_worktree_leave`). For a checkout it
can be kept for the three a job uses there
(`opencode_run_start`, `opencode_worktree_enter`, `opencode_request_reply`).
The example's list is empty, since an entry names this machine's paths.
Hermes reads the list at every call, so a removed entry brings its card back
at the next one, unless the person also answered it for the session. An
`always` on a card adds an entry through Hermes' own write, which leaves a
change to record.

A kept answer has no expiry, writes no log and does not know who started the
turn: the guard is what keeps every other turn from using it ("Guard" below).
A kept answer for `opencode_request_reply` also means that nobody but
Engineer reads a command a run asks to run, in a checkout of the configuration
too, where a read-only run works beside the live one. What holds
whatever is kept: `never_approve`, the rules' denies and `protected_dirs`.

## Guard

The guard (`opencode-tools-guard`) adds:

- **No card where no person can answer.** Every `opencode_*` tool that is not
  a named read is refused under YOLO, `approvals.mode: off`, cron, a single
  query and the unattended platforms (`plugins/_shared/human_gate.py`), and
  for an inbound A2A request. A tool a later release adds counts as a write.
- **Only the person's input and a run's own notice write.** Hermes also starts
  turns in Engineer's own chat, where an answer kept in `command_allowlist`
  would let a write through with nobody asked. `wakes.py` refuses every write
  in them: a cron report delivered into the Bot Chat or waking a chat, a
  `/loop`, a `/goal` continuation, a heartbeat, a Kanban event, a background
  process's notification, which is also how a teammate's reply to
  `message_agent` arrives, a delegation's result, another plugin's message,
  and a turn the gateway resumes after a restart. A card's report, the Kanban
  event, is also an automatic door, so `human_gate` refuses it first. It also
  refuses a turn started by a prompt an app sends without showing it, and a
  spoken request: a voice turn, or a task live voice hands over, whichever
  client heard it. Such a request can be a transcript or the voice model's
  restatement, and no card is left to read it on. The package's own notice goes
  through, hidden or not: its run was started in a turn that passed this check.
  Engineer reads what arrived, reports, and goes on at the person's next typed
  message.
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
    them. Six are built by the test, as the runtime builds their events: the
    five only a messaging chat runs (a cron job's wake, a goal and a loop
    handed to the chat's adapter, a voice channel's request, a resumed turn)
    and a message a turn left over. A start the runtime adds later is not
    among them until the guard is taught it. It runs with the continuity
    check.
  - **Limit:** some prompts sent without the person typing them pass as typed,
    since nothing on their turn marks them: a terminal client's own prompts
    (the client marks them, and the gateway keeps the mark from the turn); a
    `/loop` in a messaging chat whose text is itself a command (some of them pass, a plain
    one is refused); the first turn of a `/goal` that such a loop starts; and a
    desktop plugin's prompts. Words spoken to a terminal client can pass the
    same way. All of this is accepted. Look at each again when Engineer gets a
    messaging connector, and then at a voice note too.
  - **Limit:** a dashboard set to `dashboard.sessions: legacy` runs chats in
    its own process and marks no turn, so typed input and an automatic start
    pass alike there. By default it hands its chats to the gateway, and this
    setup leaves it so.
  - **Limit:** an automatic start the runtime adds later is refused when the
    gateway admits it as one of its own, and passes when it looks like typed
    input, until the guard is taught it (the re-pin checklist in
    [`AGENTS.md`](../AGENTS.md)).
- **Reconcile-only turns.** Where `RESIDENT_TURN_KIND` is `reconcile`
  (`specialist-call` sets it, read through `plugins/_shared/turn_env.py`),
  only `opencode_run_interrupt` among the writes goes through.
- **Progress lines** that show a read's method or a fixed label, never a
  brief, a message or a path.

It has no terminal rule: the terminal reaches the OpenCode service itself, so
a rule on the package's command line alone would protect nothing.

## History

`ai-history opencode` and the `/activity` summary read OpenCode's sessions
through `plugins/orchestration/session-history` ([session-history.md](./session-history.md));
the package's `opencode_history_read` answers the same questions to
Engineer.

## Rendered UI

Three questions, three owners:

- **Mechanical defects** — OpenCode's build runs `webui_page_read` (its
  `check`) from `@craftsamo/web-ui-tools`, pinned in `opencode/opencode.jsonc`,
  on every change that alters what a page renders (horizontal overflow, axe
  WCAG violations, focus stops with no visible indicator, console and page
  errors, failed requests, broken images, per viewport and color scheme). It
  measures; it never grades taste. It writes nothing, loads only hosts the
  plugin's `page_hosts` setting allows (the local machine by default), and never
  asks permission; its report names anything that did not run, which is not a
  pass.
- **Agreement with the approved look** — the build saves screenshots with
  `webui_screenshot_create`, one full-page image per page, viewport and color
  scheme, in a new `screenshots/<time>/` folder under the plugin's `output_dir`
  (`~/Downloads/web-ui-tools` by default) with a `screenshots.json` manifest,
  named `<page>-<viewport>-<scheme>.png`. Given the baseline (a
  `ui-baseline/<repo>/` directory under `~/Workspaces`, outside the
  repository, readable through the `image_dirs` setting), taken with the same
  page names, viewports and schemes, `webui_screenshot_compare` pairs the
  same-named files of `baseline_dir` and `current_dir` and writes one image per
  changed pair into a new `comparisons/<time>/` folder with `comparison.json`;
  a comparison with no changed pair saves nothing. The two saving tools ask
  through the `webui_*` permission rule, which whoever drives the session
  answers (Engineer, in a commissioned run). Engineer decides whether the
  job's scope explains each change.
- **The look itself** — the user. Engineer sends the comparison images or
  the new screenshots with its report when a page has no baseline yet or the
  look is new, and does not hold the pull request back for an answer; a
  change the job does not explain goes back to the build as a finding. The
  look the user accepts, by saying so or by merging it, becomes the baseline.

Screenshots come from the headless check, never from a logged-in browser
profile.

## Install and update

`scripts/external-plugins.py install opencode-tools` (from the live checkout)
installs the commit `scripts/external-plugins.json` pins; `status` compares it
with the installed one. Never install another commit by hand or link a
checkout. A new release: change `version` and `commit`, run `install`, then
restart the gateway (`launchd/gateway-launchctl.sh restart`).

## Setup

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
