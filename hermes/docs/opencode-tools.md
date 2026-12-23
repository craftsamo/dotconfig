# OpenCode tools

How the Assistant drives the person's OpenCode: who decides what, the
third-party package and its settings, the guard, and rendered-UI checks. It
runs on [craft-agent/opencode-tools](https://github.com/craft-agent/opencode-tools),
whose README is the contract for the tools themselves (runs, roles, rulesets,
requests, worktrees, notifications). Why the package:
[decision](decisions/opencode-tools-plugin.md). Part of the Hermes design docs
— index: [`PROFILES.md`](../PROFILES.md).

## Who does what

OpenCode is the developer. It investigates, plans, implements, tests, reviews
and commits with its own agents and skills (`opencode/AGENTS.md`), and owns
every technical choice: methods, checks, commit and PR splitting. The Assistant
commissions it on the user's behalf rather than relaying between them: it
briefs OpenCode in plain prose on what the user wants and why and on the
current stage's goal, turns OpenCode's proposals and questions into plain
language for the user, keeps the job's decision log (the user's exact words
live there), obtains the user's explicit implementation approval, answers what
the runs pause on and accepts the result. People read the briefs in OpenCode
too, and a relay of quoted remarks, restated approvals and step-by-step orders
reads as a subcontract and narrows the run, so a brief is written as
`opencode-tools:brief` says, in the Assistant's own voice as the client. It
never edits target code itself, and it sends every code question or change to
OpenCode, however small. The Assistant's engineering workflows
and their `engineering-commissioning` technic carry those decisions; the package's skills
carry the tool mechanics. The CLI `default` profile has no OpenCode tools:
there the person runs OpenCode directly.

| Relationship                 | Owner of decisions                                                                 |
| ---------------------------- | ---------------------------------------------------------------------------------- |
| User with the Assistant      | What people can do and see, what is stored, scope, cost, the approval of each unit |
| Assistant with OpenCode      | The brief (what and why), the stage's goal, the decision log, acceptance evidence  |
| OpenCode with its own agents | Technical design, methods, exploration, testing, review, commit and PR splitting   |

Work is planned in execution units: one goal that lands in one merge (one PR
or one native stack), one issue on GitHub. A unit's approval releases it, all
its layers, through QA, task-branch push and PR delivery; never merge,
deployment, repository creation or default-branch push. Every job on a
repository the user owns or belongs to is recorded on GitHub unless the user
excludes it ([github-tools.md](./github-tools.md),
[decision](./decisions/issue-driven-engineering.md)); the issue the run works
from (the user's own, or an upstream issue on someone else's repository) reaches
it as the session's `opencode-tools.issue` instruction entry, which the
operating note tells the run to read as the specification. A job excluded from
GitHub, or with no issue on the user's fork, also gets an
`opencode-tools.tracking` entry saying it is not tracked on the user's GitHub;
a build never starts without the issue entry or, for a job with no issue at
all, the tracking entry. Nothing enforces it: the Assistant's skills require it.

## Shape

| Piece                                                       | Home                                                                        |
| ----------------------------------------------------------- | --------------------------------------------------------------------------- |
| Tools and skills                                            | the package, installed at `~/.hermes/plugins/opencode-tools`                |
| The pinned release                                          | `scripts/external-plugins.json`, installed by `scripts/external-plugins.py` |
| Refusals where no person can answer, progress lines         | `plugins/guards/opencode-tools-guard`                                       |
| Roles, note, rules, roots (`settings`)                      | `plugins.entries.opencode-tools` in the Assistant's config                  |
| What the settings must keep                                 | `scripts/tests/test_opencode_tools_settings.py`                             |
| When and how the Assistant briefs, starts, answers, accepts | the Assistant's engineering workflows and technics                          |

The package is not installed into OpenCode: a session it starts could
otherwise call it. Only the Assistant enables it, in its private config:
`opencode-tools` and `opencode-tools-guard` in `plugins.enabled`, and the
toolsets `opencode-tools-{service,run,request,instruction,worktree,history}` in
`toolsets` and the `cli` list of `platform_toolsets` (which a Hermes app chat
uses), never `a2a` (a run belongs to a conversation with the user).

## Settings

| Setting             | Value and why                                                                                                                                    |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| `roles`             | plan, review, debug, design (read-only) and build (write), each the person's own agent, `caller_model: allow`                                    |
| `note`              | Hermes as the client; plain commands; the issue entry as the spec; the push preview and PR texts reported, the push only through `git_push_send` |
| `rules`             | per policy, after the package's own: the account tools and the whole `github_*` action denied, the reads reopened, a write run's few git asks    |
| `never_approve`     | `github_*`, the worktree tools and the account tools: a request for one can only be rejected                                                     |
| `protected_dirs`    | `~/ghq`: no write run in a source checkout, the live dotconfig one included                                                                      |
| `read_roots`        | the source checkouts and worktrees, the skill directories, OpenCode's config and reference clones; read-only runs only                           |
| `worktree_root`     | `~/Worktrees`, git-tools' layout                                                                                                                 |
| `wait_seconds`      | 900: the package ends a call 30 s later, inside the Assistant's tool limit                                                                       |
| `notify`            | on, with the entry's `allow_gateway_injection`: a run's next stop starts a turn in its chat or Hermes app conversation                           |
| `allowed_providers` | anthropic, openai                                                                                                                                |
| `require_plugins`   | `[opencode-tools-guard]`                                                                                                                         |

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
reopen a denied action, and the few asks a write run needs (git writes the
package does not ask for, `gh stack`), each limited to 100 per policy. An
`ask` the Assistant could only reject would stall the run, so what
`never_approve` holds is denied instead. An `allow` or `ask` that
overlaps a person's own deny would reopen it: the build agent's own asks
(deployments, publications, secrets) stay where they are, and the global
`policies` hold the hard denies no session rule can lift. What every run is
denied whatever the settings (shell pushes, git configuration, forced
discards, secret files, its own tools) is the package's. Both policies also
deny the exact shell command `keystow` with no argument (`ls` and `--help`
fall through to the agent's own rules), since that interface can change items.

**Publication.** A run commits on its task branch and publishes only through
`git_push_send`, which asks the Assistant: it reports `git_push_read`'s preview
and the head, base, title and body of each PR first, and the Assistant approves
the push `once` against that preview after reading the texts (no Phase names,
decision numbers, tools or agents, local paths or machine state). It opens no
PR: a PR request carries its whole body as JSON and the package makes any
request over 2000 characters reject-only, so a run's `github_pr_create` would
stall on a real body. So `rules` deny the whole `github_*` action and reopen
the reads, and `never_approve` holds `github_*`. The Assistant opens each PR
with its own `github_pr_create` (`head_sha` the pushed tip), links a native
stack with `github_stack_link` and sets labels, assignees, reviewers and
milestone, each on its own card ([github-tools.md](./github-tools.md)).

**Cards.** Every write of the package shows the user its approval card; the
card of a build's start is the unit's release on the record. A routine reply
in a unit's worktree may be answered `always`: the package keys the answer on
the tool and the worktree, and `never_approve` still rejects what it lists.

## Guard

The guard (`opencode-tools-guard`) adds:

- **No card where no person can answer.** Every `opencode_*` tool that is not
  a named read is refused under YOLO, `approvals.mode: off`, cron, a single
  query and the unattended platforms (`plugins/_shared/human_gate.py`), and
  for an inbound A2A request. A tool a later release adds counts as a write.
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
the package's `opencode_history_read` answers the same questions to the
Assistant.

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
  answers (the Assistant, in a commissioned run). The Assistant decides whether
  the approved scope explains each change.
- **The look itself** — the user. The Assistant asks only when no baseline exists
  yet, when a change is not explained by the approved scope, or when the approved
  change is a new look. An approved look becomes the baseline.

Screenshots come from the headless check, never from the Assistant's logged-in
browser profile.

## Install and update

`scripts/external-plugins.py install opencode-tools` (from the live checkout)
installs the commit `scripts/external-plugins.json` pins; `status` compares it
with the installed one. Never install another commit by hand or link a
checkout. A new release: change `version` and `commit`, run `install`, then
restart the gateway (`launchd/gateway-launchctl.sh restart`).

## Setup

1. Run `../install.sh` on the merged checkout, so the guard is linked into
   `~/.hermes/plugins`.
2. Install the plugin (above).
3. In the Assistant's private config, enable the plugin and its guard, add the
   toolsets above, and copy the `opencode-tools` entry from the example.
4. Restart the gateway, and check that `hermes -p assistant plugins list`
   shows both plugins loaded before a run starts.
