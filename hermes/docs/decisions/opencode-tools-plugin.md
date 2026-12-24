# The Assistant drives OpenCode through an upstream package, guarded here

Status: in force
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
  operating note, rules, the requests the Assistant may only reject, roots) is
  `plugins.entries.opencode-tools.settings` in the Assistant's config, held by
  `test_opencode_tools_settings.py`; the values are in the
  [owner doc](../opencode-tools.md).
- **Every write is a card.** A start, a steer, an interrupt, a fork, a reply
  to a run's request, an instruction entry and a worktree change each show the
  person the package's approval card. Those cards are the only approval of a
  job's routine steps: its caller's skills add none on top
  ([approvals-by-reversibility.md](approvals-by-reversibility.md)). The
  package keys a remembered answer on the tool and its target: a repository's
  checkout for a read-only start and for entering a worktree, the job's
  worktree for a write start and a reply.
- **Builds only in a worktree.** `protected_dirs` holds `~/ghq`, so a write run
  never starts in a source checkout, the live dotconfig checkout included;
  `opencode_worktree_enter` gives the session a worktree under `~/Worktrees`.
- **A run publishes its own work for one owner.** The `write` rules allow
  `git_push_send` from a task worktree and seven GitHub tools for the owner
  they name, and the build role's note overrides the package's own "do not
  push". A rule sees a tool and its target only, so the note also names what
  a call must not carry, and holds the push and the pull requests back until
  the run's caller has accepted the work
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
  write in a chat too.
- **A small guard.** It refuses writes where no person can answer and for an
  inbound A2A request, allows only an interrupt in a resident reconcile-only
  turn (`RESIDENT_TURN_KIND`), and draws progress lines. It has no terminal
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
- A write the person answers with a card per call costs more taps than the
  retired plugin's own judgement within an approved scope. A job's cards come
  at its start, where the person still is; fewer need the package to offer an
  answer that covers a job.
- What a push names (its branches, its remote, a forced update) and what a
  GitHub write carries beyond its target (a file, a board, a new label, an
  assignee) cannot be held by a rule until the packages name them in a
  request. Until then they rest on the run's note and on its caller reading
  each pull request before it reports.

## Do not

- Enable the plugin without the guard, turn on `grants` or set `unattended`.
- Widen `rules` with an `allow` or `ask` that overlaps a person's own deny: a
  session rule comes after the agent's and would reopen it.
- Remove `~/ghq` from `protected_dirs`, or add the home directory to
  `read_roots`.
- Let a run write GitHub for a second owner, merge, release or deploy, or push
  from the shell, or take `github_*` out of `never_approve`.
