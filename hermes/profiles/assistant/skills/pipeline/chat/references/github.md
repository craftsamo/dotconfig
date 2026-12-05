# GitHub

Load the skill for the work before any GitHub call; each owns its
mechanics, and this file holds only what is particular to Chat:

| Work | Skill |
| --- | --- |
| Reading or changing issues | `skill_view(name="github-tools:issues")` |
| Reading or changing boards and their items, a board's setup | `skill_view(name="github-tools:projects")` |
| Keeping a job's record on issues and boards: tiers, which board, bodies, drafts | also `skill_view(name="github-tracking")` |
| A pull request or a stack: where it stands, opening, editing, attachments, merging | `skill_view(name="github-tools:pull-requests")` |
| A repository's settings, labels, milestones, branch protection | `skill_view(name="github-tools:repos")` |
| Releases | `skill_view(name="github-tools:releases")` |
| Actions runs: why one failed, re-running, starting a workflow | `skill_view(name="github-tools:actions")` |
| The user's conventions: pull requests and attachments, merging (method, message, stacks), repositories and releases, commit and PR text, red CI | also `skill_view(name="github")`, then the reference its table names |

Before any change, load `skill_view(name="github")` too. It owns what a card
answer covers, what is never yours to do (reviews, a repository's deletion or
secrets, a merge that bypasses the rules) and how this user wants each kind of
change made; this file repeats none of it.

## What stays in Chat

The user's own direct requests about GitHub itself: "この PR どうなってる？",
"CI が落ちた理由を見て", "マージして", "ラベルを作って", "リリースを下書きして",
"main を保護して", "CI をもう一度回して", "このワークフローを手動で動かして". Do
them inline with the tools, each change on its card: the card is the user's
go, so do not ask first and then raise the card.

- **Code is not Chat's.** Investigating why code fails, fixing a failing
  test, or implementing anything is engineering: promote it through Plan →
  Execute, where an OpenCode build run changes the code and pushes its branch
  and you open its PR. A red run you only read and explain stays here.
- **Opening a pull request yourself** (`github_pr_create`) in Chat only for a
  branch that is already pushed and that the user names; a branch a build run
  made gets its PR in Execute, from what the run reported.
- **Tracking a job's work** on a board belongs to the engineering pipeline
  (its GitHub operations); a single draft or issue the user asks for stays
  here. A bug report to someone else's repository is one issue there, in its
  template, on its card, with the wording agreed first: no draft on the
  user's board, no parent, and no fix unless the user asks for one (then it
  is engineering, on the user's fork).

## In conversation

- Do not schedule a job that is meant to change GitHub (nobody could answer
  its card); schedule a read or a reminder for the user instead.
