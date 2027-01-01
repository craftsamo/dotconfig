# OpenCode is driven through an upstream package, guarded here

Status: in force. Engineer drives OpenCode by it
([engineer-commissions-opencode.md](engineer-commissions-opencode.md))
Owner doc: docs/opencode-tools.md

## Decision

The person's OpenCode service is driven through the third-party package
craft-agent/opencode-tools (runs bound to a conversation, roles, session
rulesets, requests, notifications), pinned to a release commit. What this setup
needs beyond it is configuration, a small guard and a plugin of OpenCode's.

- **Settings hold what this setup adds** (roles, notes, rules, the requests the
  caller may only reject, the folder of the copies):
  `plugins.entries.opencode-tools.settings` in the caller's configuration. What each
  decides is in the [owner doc](../opencode-tools.md).
- **A write asks, and the answers for the folder of the copies may be kept.** The
  package's card is the only approval of a job's routine steps: the caller adds
  none on top ([approvals-by-reversibility.md](approvals-by-reversibility.md)).
  Asked anew in every job's copy it would decide nothing. A fork of a run still
  asks ([opencode-tools.md](../opencode-tools.md) "Kept answers").
- **The guard decides which turns use a kept answer**, since an answer does not
  know who started the turn. The person's typed and spoken turns and a run's own
  notice do; a scheduled job and a card's run do where the person allowed it
  beforehand, with a number of new runs a day; every other turn does not. A job
  the person set up and a card are work they asked for, and nothing a run makes
  lands without them. A teammate's request and a group chat would let any text
  that reaches them start runs, so such work goes on a card. The guard remembers
  nothing between turns: a memory of which turn started which process would
  follow the runtime's internal events, and a slip in it would be a way past the
  guard ([opencode-tools.md](../opencode-tools.md) "Guard").
- **Builds never in the person's checkout.** A new run starts in one of the
  agent's copies of a repository alone, which the guard holds. No turn uses the
  worktree tools: they run git outside the sandbox that holds a copy, and another
  job's place is another copy.
- **The sandbox holds a run, and no rule does.** A rule matches the text of a command
  and sees a tool and its target, never what the call carries. In a copy OpenCode's
  plugin `opencode/lib/agent-copies` puts commands and files into the sandbox of the
  caller's own shell and answers every permission at once. The rules are there for the
  day it is missing: a run then stops at its first command.
- **A run reaches none of the person's accounts.** OpenCode loads the packages of the
  accounts and of GitHub, and the package denies a run none of them. That plugin names
  a session's tools one by one, and none writes to an account or to GitHub.
- **Grants off, `unattended` unset.** Grants are read only where no person can
  answer, `unattended` would refuse every write in a chat too, and a call a grant
  covers still asks in a conversation.
- **A small guard.** It decides which turns write and where a new run starts,
  refuses every call of an inbound A2A request, and draws progress lines. It has
  no terminal rule: the caller's shell reaches no other program's port.

## Consequences

- A new release is a pin change in `scripts/external-plugins.json` alone: the
  package is not installed into OpenCode, which a run could otherwise call.
- Nobody allows what a run asks for. An answer kept for `opencode_request_reply`
  answers its questions, and `never_approve` holds every permission.
- A `/loop`, a `/goal` or a teammate's reply carries no job: the caller reports
  and waits for a typed or spoken message.

## Do not

- Enable the plugin without the guard, turn on `grants` or set `unattended`.
- Keep an answer for these tools on a gateway that does not run the guard that
  refuses Hermes' own turns, or keep one for a fork of a run.
- Let an automatic turn beside a run's notice, a scheduled job and a card's run
  write because the job it belongs to is the person's.
- Take the `ask` for every command out of `rules`, or `*` out of `never_approve`:
  where OpenCode's plugin is missing, a run would work with the person's rights.
- Give a run a tool that writes to an account or to GitHub, or let it push, merge,
  release or deploy. What leaves a copy leaves by `repository_deliver`.
