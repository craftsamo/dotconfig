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
  user the package's approval card. The card of a build's start is the release
  on the record; the user's approving words stay in the decision log. Routine
  replies in a unit's worktree may be answered `always`, which the package
  keys on the tool and the worktree.
- **Builds only in a worktree.** `protected_dirs` holds `~/ghq`, so a write run
  never starts in a source checkout, the live dotconfig checkout included;
  `opencode_worktree_enter` gives the session a worktree under `~/Worktrees`.
- **A run pushes through an approved `git_push_send`; the Assistant opens the
  PRs.** The operating note overrides the package's own "do not push": the run
  reports the push preview and each PR's head, base, title and body, then asks
  for `git_push_send`, which the Assistant approves `once` against the preview.
  The Assistant's own `git_push_send` works on its own directory and cannot
  push a worktree. A PR request carries its whole body as JSON and a request
  over 2000 characters is reject-only, so a run's `github_pr_create` would
  stall on real PR bodies: the Assistant opens the PRs, links a native stack and
  sets their metadata with its own tools, and every `github_*` request of a run
  is reject-only.
- **Two instruction entries.** `opencode-tools.issue` holds the issue the run
  reads as its spec; a job not tracked on the user's GitHub also gets
  `opencode-tools.tracking`. Two entries, since an upstream issue is a spec
  even where the user keeps no record of their own.
- **Grants off, `unattended` unset.** Grants are read only where no person can
  answer, and `unattended` is a profile-wide setting that would refuse every
  write in a chat too.
- **A small guard.** It refuses writes where no person can answer and for an
  inbound A2A request, allows only an interrupt in a resident reconcile-only
  turn (`RESIDENT_TURN_KIND`), and draws progress lines. It has no terminal
  rule: the terminal reaches the OpenCode service itself as it always could.

What the retired plugin did and the package does not, and what replaces it:

| Retired                                                                           | Now                                                                                                                                        |
| --------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| A build refused without a bound issue or the user's reason                        | The Assistant sets `opencode-tools.issue` (and `opencode-tools.tracking` for an untracked job); its skill requires it, nothing enforces it |
| The user's approving words passed as `approval`                                   | The build start's approval card                                                                                                            |
| An output directory, a saved report, `progress.md` and a notice per finished step | The run's reply is its report; the Assistant saves what the job keeps and reports from notifications at each stop                          |
| Refusing an approval of a PR edit beyond its metadata or a PR create with a board | The Assistant opens and edits the PRs itself; a run's `github_*` requests can only be rejected                                             |
| A commit identity written into the worktree                                       | Not done: a run commits as the service's identity                                                                                          |
| A branch deleted after a squash merge of its PR                                   | Kept as `not_landed`; deleting it is a separate step                                                                                       |
| Quota funding board, service configuration catalog                                | Not offered                                                                                                                                |

## Consequences

- A new release is a pin change in `scripts/external-plugins.json` alone: the
  package is not installed into OpenCode, which a run could otherwise call.
- Runs started by the retired plugin are not visible to the package's tools:
  they are finished before the cutover.
- A write the user answers with a card per call costs more taps than the
  retired plugin's own judgement within an approved scope; `always` on routine
  replies is the relief until the package offers a narrower standing answer.

## Do not

- Enable the plugin without the guard, turn on `grants` or set `unattended`.
- Widen `rules` with an `allow` or `ask` that overlaps a person's own deny: a
  session rule comes after the agent's and would reopen it.
- Remove `~/ghq` from `protected_dirs`, or add the home directory to
  `read_roots`.
- Let a run open or edit a PR, write an Issue or a board, or push from the
  shell, or take `github_*` out of `never_approve`.
