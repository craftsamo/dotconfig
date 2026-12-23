---
name: github
description: "Use for this person's GitHub conventions on top of the github_* tools: what asks and what does not, opening and editing a pull request where the run does not, merging (method, message, stacks, BEHIND), repository, label, milestone, release and Actions etiquette, keeping repo-external words out of commits and PR text, reading why CI is red, and briefing a history repair."
version: 2.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [github, merge, pull-request, stack, ci, conventions, repository, release]
    category: technic
---

# GitHub: the person's conventions

The tools' mechanics live in the `github-tools` skills
(`skill_view(name="github-tools:pull-requests")` for pull requests, merges and
stacks, `skill_view(name="github-tools:repos")` for repositories, labels,
milestones and rulesets, `skill_view(name="github-tools:releases")` and
`skill_view(name="github-tools:actions")`). A tracked job's record on issues
and boards is `skill_view(name="github-tracking")`. This skill adds what this
person expects on top of them. Read the reference for the work in front of
you; each stands alone.

## Contract

- **Through the tools.** Read with `github_pr_read` (`view`, `checks`,
  `diff`), `github_issue_read`, `github_project_read`, `github_repo_read` and
  `github_run_read`; change with the matching `github_*` write tool. A
  terminal write through gh (its merge, its API, the stack extension) is
  blocked.
- **What a run does, you do not.** On the person's own repositories a build
  run opens and updates its own pull requests, once you have accepted its
  work, and keeps its unit's issue current. Your GitHub writes are a plan's
  issues, the close-out after a landing, a merge, a release, a repository's
  settings, and everything on a repository that is not the person's own.
- **What asks.** Each write asks on the package's card, one call one card.
  For the routine updates of a job on the person's own repository or board
  (an issue's edits, a board item's Status) a `session` answer covers later
  calls of that tool there: say so once, and never ask the person to pick
  `always`. A merge, a release's publication, a workflow run, a re-run, a
  repository's creation, settings or visibility, every ruleset write and
  every write to a repository that is not the person's own happen only when
  the person asked for that very thing, each on its card. Never suggest
  `session` or `always` for one of them: the package would remember the
  answer for every later call on that repository.
- **Another owner's repository.** Everything others will read there (a
  title, a body, a comment) is agreed with the person first, word for word,
  after you said who will be notified.
- **Never bypass.** No tool bypasses rules or required checks. A bypass is
  the person's own act in GitHub's page; say what it would skip.
- **History surgery is not yours to run by hand.** Rewriting commit messages
  on a branch or on main, re-seating a chain, and a force push of anything
  but a run's own unmerged task branch need the person's explicit go and run
  in an OpenCode build you brief. A run's leased update of its own task
  branch after a rebase is part of its job: it asks nothing of the person,
  and waits for your acceptance like any push.

## References

| Work | Read |
| --- | --- |
| Opening or editing a pull request yourself, attaching images or video, ready / draft, closing references, reviews, who may merge | [pull-requests](references/pull-requests.md) |
| A repository's settings, visibility, labels, milestones, releases, Actions runs, branch protection | [repository](references/repository.md) |
| Merging a pull request the person asked to merge: method and message, stacks and chains, BEHIND, a wrong squash message, tidying branches after | [merge](references/merge.md) |
| A commit message, PR title or body that lands where outsiders read it: what must not be in it, and rewriting it safely | [text-hygiene](references/text-hygiene.md) |
| Waiting for CI, and telling a red run caused by the code from one caused by the infrastructure | [ci](references/ci.md) |
| A repair that rewrites history or force-pushes, commissioned from a build run as outcomes | [history-repair](references/history-repair.md) |

A new kind of GitHub convention gets a reference of its own and a row here.
