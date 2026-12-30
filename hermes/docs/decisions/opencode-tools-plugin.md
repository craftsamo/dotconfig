# The Assistant drives OpenCode through an upstream package, guarded here

Status: kept for later use. No agent of the team drives OpenCode now
(decisions/engineer-works-itself.md), and one that does goes by this. For a while
Engineer took the Assistant's place, and the text below names it where it did
Owner doc: docs/opencode-tools.md

## Context

The Assistant drove the person's OpenCode service through an in-repo plugin
that grew its own run records in session metadata, a ruleset builder, a
notifier, worktree handling and readers for Quota and the service's
configuration. The package craft-agent/opencode-tools offers the same core
(runs bound to a conversation, roles, session rulesets, requests, worktrees,
history, notifications) as one neutral implementation for every harness.

## Decision

The Assistant drives OpenCode through the third-party package
craft-agent/opencode-tools, pinned to a release commit, instead of keeping a
plugin in this repository. What this setup needs beyond the package is
configuration, a small guard and the Assistant's skills.

- **Settings replace code.** What this setup adds to the package (roles, the
  operating note, rules, the requests the caller may only reject, roots) is
  `plugins.entries.opencode-tools.settings` in the caller's config; the values are in
  the [owner doc](../opencode-tools.md).
- **A write asks, and the answers for the worktree root may be kept.** The
  package's card is the only approval of a job's routine steps: its caller's
  skills add none on top
  ([approvals-by-reversibility.md](approvals-by-reversibility.md)). Asked anew
  in every job's worktree it would decide nothing, so an answer may be kept for
  the worktree root. A checkout and a
  fork of a run still ask. Which call asks and how an answer is kept is
  [opencode-tools.md](../opencode-tools.md) "Cards".
- **A kept answer is used by the person's turns alone.** An answer does not
  know who started the turn, so the guard refuses every write in a turn that
  neither the person's typed input nor a run's own notice started. It
  remembers nothing between turns: a memory of which turn started which
  process would follow the runtime's internal events, and a slip in it would
  be a way past the guard. The turns it refuses and its limits are
  [opencode-tools.md](../opencode-tools.md) "Guard".
- **Builds only in a worktree.** `protected_dirs` holds `~/ghq`, so a write run
  never starts in a source checkout, the live dotconfig checkout included;
  `opencode_worktree_enter` gives the session a worktree under `~/Worktrees`.
- **A run publishes its own work for one owner.** The `write` rules ask for
  `git_push_send` in a task worktree, allow seven GitHub tools for the owner
  they name, and the build role's note overrides the package's own "do not
  push". A rule sees a tool and its target only, so the note also names what
  a call must not carry, and holds the push and the pull requests back until
  the run's caller has accepted the work; the ask then holds a push until
  that caller approves it
  ([opencode-tools.md](../opencode-tools.md) "Publication",
  [checks-are-not-approvals.md](checks-are-not-approvals.md)). An allowed call
  raises no request, so the package's limit, which makes a request over 2000
  characters reject-only, never meets a pull request's body. Everything else
  stays reject-only: `never_approve` holds
  `github_*`, and on another owner's repository the run reports its pull
  request texts for its caller to open
  ([approvals-by-reversibility.md](approvals-by-reversibility.md)). Its caller
  has no push of its own: Hermes' git tools work in the agent's own directory,
  never in a run's worktree.
- **The brief names the issue.** A run reads the issue its brief names as its
  specification. A unit that runs long gets it as the `opencode-tools.issue`
  entry instead, which outlasts the run's own compaction. Work with no issue
  needs no entry saying so: a single change is tracked by its pull request.
- **Grants off, `unattended` unset.** Grants are read only where no person can
  answer, and `unattended` is a profile-wide setting that would refuse every
  write in a chat too. A call a grant covers still asks in a conversation, so
  grants would not remove a job's cards either.
- **A small guard.** It refuses writes where no person can answer, in a turn
  Hermes started by itself and for an inbound A2A request, allows only an
  interrupt in a resident reconcile-only turn (`RESIDENT_TURN_KIND`), and
  draws progress lines. It has no terminal
  rule: the terminal reaches the OpenCode service itself as it always could.

What the retired plugin did and the package does not, and what replaces it:

| Retired                                                                           | Now                                                                                                            |
| --------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| A build refused without a bound issue or the user's reason                        | Not kept: the brief names the issue when the work has one                                                      |
| The user's approving words passed as `approval`                                   | Not kept: the request is the approval, and the build start's card is the package's                             |
| An output directory, a saved report, `progress.md` and a notice per finished step | The run's reply is its report; its caller saves what the job keeps and reports from notifications at each stop |
| Refusing an approval of a PR edit beyond its metadata or a PR create with a board | The rules allow a run's pull request writes for one owner; any other `github_*` request can only be rejected   |
| A commit identity written into the worktree                                       | Not done: a run commits as the service's identity                                                              |
| A branch deleted after a squash merge of its PR                                   | Kept as `not_landed`; deleting it is a separate step                                                           |
| Quota funding board, service configuration catalog                                | Not offered                                                                                                    |

## Consequences

- A new release is a pin change in `scripts/external-plugins.json` alone: the
  package is not installed into OpenCode, which a run could otherwise call.
- Runs started by the retired plugin are not visible to the package's tools:
  they are finished before the cutover.
- Where the answers are kept, no person sees a command before Engineer approves it
  for a run. Engineer reads each request whole; the rules' denies,
  `never_approve` and `protected_dirs` hold whatever it approves.
- A `/loop`, a `/goal`, a teammate's reply or a spoken request carries no
  OpenCode job: Engineer reports and waits for a typed message. The prompts
  that pass as typed all the same are the limits the owner doc names
  ([opencode-tools.md](../opencode-tools.md) "Guard").
- What a push names (its branches, its remote, a forced update) and what a
  GitHub write carries beyond its target (a file, a board, a new label, an
  assignee) cannot be held by a rule, which sees a tool and its target only.
  They rest on the run's note and on its caller, who answers a push on what
  its request carries, compared with what the run said and what it accepted,
  and reads each pull request before it reports.

## Do not

- Enable the plugin without the guard, turn on `grants` or set `unattended`.
- Keep an answer for these tools on a gateway that does not yet run the guard
  that refuses Hermes' own turns, or keep one for a fork of a run.
- Let another automatic turn write because the job it belongs to is the
  person's: what a teammate's message may start or carry on is a decision of
  its own.
- Widen `rules` with an `allow` or `ask` that overlaps a person's own deny: a
  session rule comes after the agent's and would reopen it.
- Remove `~/ghq` from `protected_dirs`, or add the home directory to
  `read_roots`.
- Allow a directory outside the worktree in `rules` (`external_directory`):
  a shell command's directory is checked under the same action, so the run
  could work there, in the runtime's checkout as in any other. A write run
  reads another project's source from a copy in its temporary directory.
- Let a run write GitHub for a second owner, merge, release or deploy, or push
  from the shell, or take `github_*` out of `never_approve`.
- Put `git_push_send` into `never_approve`, which would leave its request only
  to be rejected, or deny `git_commit_verify` because it runs a command: its
  request shows that command, and a run can run any code through the tests it
  writes.
