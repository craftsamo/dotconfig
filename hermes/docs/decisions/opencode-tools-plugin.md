# OpenCode is driven through an upstream package, guarded here

Status: kept for later use. No agent drives OpenCode now
([engineer-works-itself.md](engineer-works-itself.md)), and one that is given it
goes by this
Owner doc: docs/opencode-tools.md

## Decision

The person's OpenCode service is driven through the third-party package
craft-agent/opencode-tools (runs bound to a conversation, roles, session
rulesets, requests, worktrees, history, notifications), pinned to a release
commit. What this setup needs beyond it is configuration and a small guard.

- **Settings hold what this setup adds** (roles, notes, rules, the requests the
  caller may only reject, roots): `plugins.entries.opencode-tools.settings` in the
  caller's configuration. What each decides is in the
  [owner doc](../opencode-tools.md).
- **A write asks, and the answers for the worktree root may be kept.** The
  package's card is the only approval of a job's routine steps: the caller adds
  none on top ([approvals-by-reversibility.md](approvals-by-reversibility.md)).
  Asked anew in every job's worktree it would decide nothing. A checkout and a
  fork of a run still ask ([opencode-tools.md](../opencode-tools.md) "Kept
  answers").
- **A kept answer is used by the person's turns alone.** An answer does not know
  who started the turn, so the guard refuses every write in a turn that neither
  the person's typed input nor a run's own notice started. It remembers nothing
  between turns: a memory of which turn started which process would follow the
  runtime's internal events, and a slip in it would be a way past the guard
  ([opencode-tools.md](../opencode-tools.md) "Guard").
- **Builds never in the person's checkout.** `protected_dirs` holds `~/ghq`, so a
  write run never starts in a source checkout, the live dotconfig checkout
  included.
- **A run reaches none of the person's accounts.** OpenCode loads the packages of the
  accounts and of GitHub, and the package denies a run none of them. The caller's
  `rules` deny them and reopen reads alone, and `never_approve` holds them; a GitHub
  write that a run is to make is allowed by name, for one owner.
- **Grants off, `unattended` unset.** Grants are read only where no person can
  answer, `unattended` would refuse every write in a chat too, and a call a grant
  covers still asks in a conversation.
- **A small guard.** It refuses writes where no person can answer and in a turn
  Hermes started by itself, refuses every call of an inbound A2A request, and
  draws progress lines. It has no terminal rule: the terminal reaches the service
  itself.

## Consequences

- A new release is a pin change in `scripts/external-plugins.json` alone: the
  package is not installed into OpenCode, which a run could otherwise call.
- With an answer kept for `opencode_request_reply`, no person sees a command
  before the caller approves it for a run. The caller reads each request whole;
  the rules' denies, `never_approve` and `protected_dirs` hold whatever it
  approves.
- A `/loop`, a `/goal`, a teammate's reply or a spoken request carries no job: the
  caller reports and waits for a typed message.
- What a push or a GitHub write carries beyond its target cannot be held by a
  rule. What must be enforced belongs in the packages, never in a wider rule.

## Do not

- Enable the plugin without the guard, turn on `grants` or set `unattended`.
- Keep an answer for these tools on a gateway that does not run the guard that
  refuses Hermes' own turns, or keep one for a fork of a run.
- Let another automatic turn write because the job it belongs to is the person's.
- Widen `rules` with an `allow` or `ask` that overlaps a person's own deny: a
  session rule comes after the agent's and would reopen it.
- Remove `~/ghq` from `protected_dirs`, add the home directory to `read_roots`, or
  allow a directory outside the worktree in `rules` (`external_directory`): a
  shell command's directory is checked under the same action.
- Let a run merge, release or deploy, push from the shell or write GitHub for a second
  owner, or take the account tools or `github_*` out of `never_approve`.
