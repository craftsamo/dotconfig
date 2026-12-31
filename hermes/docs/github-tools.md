# GitHub tools

Engineer's access to GitHub: reading and changing Issues, Projects boards,
pull requests, repositories (labels, milestones, rulesets), releases and
Actions runs, each write on the user's answer to its approval card, given then or
kept. It runs on the third-party package
[craft-agent/github-tools](https://github.com/craft-agent/github-tools),
the same release the person's OpenCode loads, and a dotconfig guard adds what
this setup requires of every access plugin. Why the package and not a plugin
of our own: [decision](decisions/github-tools-plugin.md). Common rules:
[access-common.md](access-common.md). Part of the Hermes design docs — index:
[`PROFILES.md`](../PROFILES.md).

## Shape

| Piece                                                                                  | Home                                                                                                                                | Reader    |
| -------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- | --------- |
| Tools (`github_<area>_<verb>`), approval card, skills                                  | the package, installed at `~/.hermes/plugins/github-tools`                                                                          | Engineer  |
| The pinned release                                                                     | `scripts/external-plugins.json`, installed by `scripts/external-plugins.py`                                                         | people    |
| Refusal where no person can answer, terminal and installed-copy guards, progress lines | `plugins/guards/github-tools-guard`                                                                                                 | Engineer  |
| Settings (toolsets, card language)                                                     | `plugins.entries.github-tools.settings` in Engineer's config (`agents/engineer/`)                                                   | Engineer  |
| How the tools are used                                                                 | the package's skills, `github-tools:<name>`: one per toolset, `planning` and `delivery`                                             | Engineer  |
| What the user expects of tracking, pull requests and repositories                      | the old tree's technics `github-tracking` and `github`                                                                              | Assistant |
| What the Assistant adds around a call                                                  | the old tree's technics `account-operations` and `github`                                                                           | Assistant |
| OpenCode                                                                               | `opencode/opencode.jsonc` (the npm package); a Hermes-driven run writes for one owner only ([opencode-tools.md](opencode-tools.md)) | OpenCode  |

Only Engineer has it (`agents/ownership.yaml`). The settings enable all six
toolsets (`issues`, `pull_requests`, `projects`, `repos`, `releases`,
`actions`) with `language: ja`, and the toolsets are in `toolsets` and the
`cli`, `cron` and `api_server` lists of `platform_toolsets` (a Hermes app chat
uses `cli`).

The `grants` toolset stays off and `unattended` unset in both Hermes and
OpenCode (OpenCode lists its toolsets rather than `all`, which would include
grants): no GitHub write runs where no person can answer the card, but for
[what a Kanban card may file](#what-a-card-may-file).

`require_plugins` names `github-tools-guard`: while Hermes has not loaded the
guard, the package refuses every write before it is approved, so a guard that
fails to load stops the writes rather than leaving them unguarded. The profile
validator refuses a config that enables the package without naming the guard
there ([decision](decisions/github-tools-plugin.md)).

Keep every `GITHUB_TOOLS_*` environment variable unset. The Hermes adapter
emits no flag for a `false` or empty setting, so an environment variable would
override the config rather than being cancelled by it.

## Approval

Every write is held by the package's own `pre_tool_call` card: what the call
will change and on which target, fitted to the surface the turn runs on. What
the card showed is pinned into the call, and the call fails as `stale` if the
target changed since. An "always" or "session" answer covers the tool and its
target (a repository or a board), not the exact request; a write the user
wants asked again is answered "once". A job's routine updates (ticking a body,
moving a Status) are meant to run on one "session" answer per tool and board.
There are no mandates: a write runs on an answer the user gave, now or kept, and
only [what a Kanban card files](#what-a-card-may-file) runs with nobody there.

## Guard

`github-tools-guard` adds, for every `github_*` tool:

- **No card where no person can answer.** A write (every tool but the known
  `github_*_read` ones, so a tool added later is held too) is refused under
  YOLO, `approvals.mode: off`, cron, a single query and the unattended
  platforms (`plugins/_shared/human_gate.py`), and in a delegated child, which
  sees none of its parent's rules. A block from any plugin beats an approve, so
  the package's card is never drawn there. The one exception is
  [what a Kanban card may file](#what-a-card-may-file).
- **No inbound A2A.** Every `github_*` call, reads included, is refused for an
  inbound A2A request.
- **No way around the tools.** Terminal calls are blocked when they run a `gh`
  write, `gh api`, print the login's token, define a `gh` alias or install an
  extension, or run the package's command line or MCP server, or name its
  installed copy; file tools are blocked on that copy too. Paths are also
  matched by their real path
  ([bypass guard](access-common.md#bypass-guard-ways-around-the-tool)). `gh`
  reads stay open.
- **Progress lines** for all its tools, naming the operation only, never a
  title, a body or a path.

## What a card may file

A Kanban run of Engineer's files an issue (`github_issue_create`), or a comment on
one (`github_issue_comment`), in a repository of the person's own, where the person
answered "always" for that tool and repository
([access-common.md](access-common.md#approval-gate)). Such a text is public at
once where the repository is, in the person's name, and nobody reads it first, so
the guard judges the call as well (`card_calls.py`). What the call shows by itself
is looked at first, and nothing is asked outside for it:

1. **Its arguments.** An issue takes `repo`, `title`, `body` and `labels` (which
   must exist, so they add no words), a comment `repo`, `issue` and `body`. Any
   other that holds something is refused, one a later release adds included: an
   assignee is notified, and a milestone, a parent or a board changes more than
   the issue.
2. **One repository, the person's own.** The call names it, in `repo` or in
   `issue`, and a card never takes the working tree's. Its owner is in
   `settings.owners` of `terminal/repo-shell` in Engineer's configuration.
3. **No command to a workflow or a bot.** A slash and a letter at the start of a
   line or after a blank is refused in the title and the text, code included,
   since what takes a command there reads the text as written: a workflow on a
   comment may run an agent with the repository's secrets.
4. **No credential** of a known shape.

Then, once the guard has seen a kept answer for the tool (that it is for this
repository, the package's own approval compares at the end):

5. **The repository still has that name.** GitHub sends on what goes to an old one,
   also where somebody else holds it now.
6. **Nobody else is in a comment's issue.** Whoever opened it, takes part in it or
   is assigned to it is the person's `gh` login or in `settings.owners`; a bot that
   opened it is nobody. An issue that cannot be read, or one with more people than
   one read lists, takes no comment.
7. **The person's program** for that repository (`settings.checks`) does not turn
   the title and the text down.
8. **No mention**: neither the title nor the text may link somebody but
   `settings.owners` as a mention in GitHub's own rendering of it in that
   repository (`POST /markdown`). The text goes to GitHub for that and is not
   posted, so this comes after all that may hold it back. A known name goes in
   front, and an answer that does not link it cannot be read. Title and text are
   asked about apart, so that a block one leaves open cannot hide the other's
   names.

Last, **a number a day**, since nobody would notice a loop: each agent's cards
file 20 issues and comments a day at most, both together. A call refused above
takes none of them; one that the package or the runtime refuses afterwards does.

A call that fails one says why, and the text waits in the card's folder. In the
person's own turn none of this applies. The checks do not see who only subscribed
to an issue or watches the repository, or the note an `owner/name#12` in a text
leaves on that other issue. A workflow still runs on a new issue or comment, and
one that looks for its word anywhere in the text or starts on a label can still
be set off.

## Engineer's branches

Engineer opens and updates the pull request of its own branch with
`repository_deliver`, which sends the two together
([ops/plugins.md](ops/plugins.md) "Shell of the agent that changes code"). Everything
else on GitHub is this package's, on its card in the person's own turn: an issue, a
board, a review, a merge, a release and a workflow run. An issue, or a comment on
one, [a card may file too](#what-a-card-may-file).

## Technics

The package's skills say how each tool works; in the old tree (`profiles/`) the
Assistant's technic `github-tracking` holds this user's conventions for Issues and
boards (own / shared / other tiers, wording, setting up a board, mirroring a run),
and `github` holds the habits for pull requests, merges and repositories. Neither
repeats the tool mechanics.

## Install and update

`scripts/external-plugins.py install` (from the live checkout) runs
`hermes plugins install craft-agent/github-tools --ref <commit> --force
--no-enable` for the commit `external-plugins.json` pins; `status`
compares the installed commit with the pin. The runtime clones the release
commit (which carries the built `dist/`), verifies it and records the pin in
`~/.hermes/plugins/.install-metadata.json`; `--force` accepts the security
scan's caution on the bundled `dist/cli.js`. Never install it by hand at
another commit or link it from a checkout.

A new release: change `version` and `commit` in `external-plugins.json` and the
npm version in `opencode.jsonc` together, run `install`, restart the gateway
and `opencode service restart`.

## Setup

1. Install the plugin (above) and enable `github-tools` and
   `github-tools-guard` in Engineer's `plugins.enabled` (the profile
   validator refuses the first without the second), with the settings and
   toolsets above.
2. Board tools need the `project` scope on the person's `gh` login:
   `gh auth refresh -s project`.
3. Restart the gateway.

## By hand

The Roadmap view's date fields (start and target) are set in the board's own
UI: no tool writes them.
