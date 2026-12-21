# Engineering - GitHub boundaries

| Operation                                                                         | Owner and permission                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| --------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Code, commits, task-branch push                                                   | An OpenCode build run you drive, within explicit implementation approval; its `git_push_send` is asked to you and approved against the preview                                                                                                                                                                                                                                                                                                                                                                                    |
| A build's PRs and the native stack                                                | You, through `github_pr_create` and `github_stack_link` (`skill_view(name="github-tools:pull-requests")`), each on its own card, from what the run reported and pushed, within the unit's approval; a run's `github_*` requests can only be rejected                                                                                                                                                                                                                                                                              |
| A PR for a branch already pushed that the user names                              | You, through `github_pr_create`, when the user asks; a title and body they want written for it go through the `github-pull-request` workflow first                                                                                                                                                                                                                                                                                                                                                                                |
| A PR's text, labels, reviewers, attachments (screenshots), ready / draft, closing | You, through `github_pr_edit`, `github_pr_comment`, `github_pr_ready` and `github_pr_close` (`skill_view(name="github-tools:pull-requests")`; the user's conventions `skill_view(name="github", file_path="references/pull-requests.md")`), when the user asks (a text they want reworked or reviewed goes through the `github-pull-request` workflow first); each attached file with their yes. A build's PRs get their labels, assignees and milestone from you as they are opened, and a reviewer only when the user names one |
| Issues and boards                                                                 | You, through the `github_issue_*` and `github_project_*` tools (`skill_view(name="github-tracking")`), as the record of every job on a repository the user owns or belongs to (below) unless the user excluded it; someone else's repository gets only what its conventions ask (below); a build writes none of it: you mirror its progress (below)                                                                                                                                                                               |
| Repo creation and settings, labels, milestones, branch protection, clone          | You, when separately requested/approved; GitHub changes through the `github_repo_*`, `github_label_*`, `github_milestone_*` and `github_ruleset_*` tools (`skill_view(name="github-tools:repos")`; the user's conventions `skill_view(name="github", file_path="references/repository.md")`)                                                                                                                                                                                                                                      |
| The workspace registry (a Group, a repository's record, its link to the Group)    | The Assistant: you find the repository with `/repos` and its clone under `~/ghq`, and ask it with `message_agent` to record and link it, once the user has approved ("Repository lifecycle" below)                                                                                                                                                                                                                                                                                                                                |
| CI: why a run failed, re-running it                                               | You read it (`github_run_read`); a real failure goes back to the build session. A re-run (`github_run_rerun`) when the user asks, or proposed by you only for a failure that looks transient; its card is their go                                                                                                                                                                                                                                                                                                                |
| Merge                                                                             | You, only when the user asks, after readiness checks: `github_pr_merge`, whose card is their go; method and message as `skill_view(name="github", file_path="references/merge.md")` says. A stack of two or more layers serving one goal: the user, from a clone, with the handoff that reference gives                                                                                                                                                                                                                           |
| Deploy/publish (publishing a release, starting a workflow that deploys)           | Outside the implementation grant; separately scoped work. When the user asks for it: `github_release_create` / `github_release_publish` (`skill_view(name="github-tools:releases")`) or `github_workflow_run` (`skill_view(name="github-tools:actions")`), each on its own card                                                                                                                                                                                                                                                   |

Do not create Issues or change boards for a job the user excluded from
GitHub, and never as an automatic close-out of one. Reading an Issue is not
authorization to change it. A PR's closing reference must reflect the actual
complete scope; do not close a multi-PR Issue on its first layer. A build
delivers a pushed branch whose PR you open, not a merge. Review corrections are further turns of the same
build session when released.

## Tracking a job on GitHub

Read `skill_view(name="github-tracking")` (and the package mechanics it
names, `github-tools:issues` and `github-tools:projects`) before the first
GitHub change of a job.

**The default.** A job on a repository the user owns or belongs to (tier
`own` or `shared`, read with `github_repo_read` `view`) is recorded on GitHub:
its units are issues, Fixed before they are built, on the board
`github_project_read` `view` names for the repository. The user excludes a job
in their own words; that goes in the decision log, and the job then gets no
Issue or board change (a supplied Issue URL stays a read-only spec). Nothing
else excludes it: not the job's size, nor a fix the user calls small. When
no board resolves, the roadmap question proposes making one (its owner and
title), as the tracking skill's "Setting up a board" says. The job's
operational work around its repository (hosting, DNS, a domain, a contract,
a hand-over item) is part of it: drafts on the same board. When the user
raises the board or the issues themselves, at any point of the job, the
answer is this same shape, after reading the tracking skill: never a board
of Phase items, columns or update rules you design anew.

**Someone else's repository** (tier `other`: an open-source project, a
client's or a colleague's repository the user does not own or belong to) is
not the user's to plan in. Its tracker takes only what its own conventions
ask for (`CONTRIBUTING`, an issue or PR template: a bug report before a fix,
a discussion first), each on its own card with the wording agreed as the
tracking skill's "Before writing, by tier" says; never a parent issue, a
unit's Fixed body, layers, a Status or a comment that reports your
progress. An upstream issue the work answers is the run's issue (its
`opencode-tools.issue` entry), read as the spec and closed by the PR as that
project's convention has it; you never edit it. The user's own record of such
a job, when they want one, is on their side: an issue on their fork (then that
is the run's issue, Fixed as usual) or a draft on their own board; the
roadmap question asks which, or none. With none, in the user's words, the
session also gets an `opencode-tools.tracking` entry, a line saying the job is
not tracked on the user's GitHub; the issue entry still names the upstream
issue when there is one. The build pushes to the user's fork, never to the
upstream: [Execute](../SKILL.md) step 2 checks the checkout's `origin`
before the build. A bug report alone, with no fix asked for, is Chat's one
issue on its card, not a job.

**The record.** GitHub holds the plan; the job directory keeps what is
private: the decision log with the user's own words, mocks and reports. Issue text is written for the repository's readers:
facts linked to their sources as the tracking skill's "Background" says, never
the user's quotes. What only you can know (a promise made in a message, a
date, a measurement you took, who holds a key) goes into the issue before
OpenCode reads it, with its source; a brief never carries facts the issue
lacks. On a `shared` or `other` tier the wording is agreed first, and
everything written there (the Fixed body, its ticks, the PR text) is read by
people you cannot name: a public repository's readers are anyone. Nothing
about the user's business, customers, accounts, other people or this machine
goes there, even where it is true and would help; what the user wants kept
stays in the decision log, as the tracking skill's "Which links a body may
carry" draws the line.

**Written once, through the workflow.** Before an issue body (a parent, a unit
at Draft, a unit rewritten to Fixed) goes to the user or GitHub, you write it
through the `github-issue` workflow (`skill_view(name="github-issue")`), which
holds what to check in it and its acceptance. Writer may be asked for wording
with `message_agent`; no Writer pass is required.

**Starting.** In this order, once the roadmap (or the single unit) is
approved and before the first unit's build:

1. Gather the background: read what the job touches that you can reach
   (the conversation, the repository inventory, OpenCode's plan) and note
   each fact's source.
2. When the board does not exist yet, make it first, as the tracking
   skill's "Setting up a board" says.
3. Write the parent issue and every unit (and the operational drafts) into
   one Markdown file in the job directory, through the `github-issue`
   workflow (`skill_view(name="github-issue")`), agreed with
   the user as the tracking skill's "Before writing, by tier" says for the
   target's tier.
4. The calls in order, each on its own card: the parent first
   (`github_issue_create` with the board as `project`), then a sub-issue per
   unit that names it as `parent` and the one before as `blocked_by`, each
   with `fields` (`Status` Todo), then the drafts; the tracking skill's
   "Recipes" show the shape, and its "Cards and the `session` answer" says
   what to offer the user. A single-unit job is one `github_issue_create`
   with `project` and `fields`.
5. Record the parent issue and the board in the decision log: a new session
   finds the job's GitHub record from there.

| Plan                                   | On GitHub                                                                                                                                                                                                                                                                                                                                                                                  |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| A single-unit job                      | one issue, Status Todo                                                                                                                                                                                                                                                                                                                                                                     |
| A roadmap                              | a parent issue (the outcome, the acceptance) with one sub-issue per unit (what people can do once it lands, how to try it), each blocked by the one before, every one Todo; a milestone when the user names a date or release                                                                                                                                                              |
| A unit's approval                      | its issue's body becomes Fixed: the decisions folded in, its layers as a `- [ ]` checklist, open decisions gone; Status In Progress. The parent, if still Todo, In Progress with it                                                                                                                                                                                                        |
| A finished step (a run's notification) | nothing on GitHub: steps live in the run's replies                                                                                                                                                                                                                                                                                                                                         |
| A layer's PR is up                     | its checklist line ticked by you with the PR's `#n`, after you have read the run's report                                                                                                                                                                                                                                                                                                  |
| An accepted, merged unit               | its issue closed (by the last PR's closing reference, else `github_issue_close` `completed`); Status Done; then its worktree tidied with `opencode_worktree_leave` on the unit's session (report any refusal, never force it; when the removal keeps a squash-merged branch as `not_landed`, tell the user: deleting it is theirs to do, as the merge reference's "After the merges" says) |
| All units accepted                     | the parent's acceptance checked against the evidence, then closed; Status Done                                                                                                                                                                                                                                                                                                             |

**When the plan moves.**

| Event                                                        | On GitHub                                                                                                                                                                                                                                                                                                                 |
| ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The roadmap changes (a unit split, merged, added or dropped) | after the user approves the new roadmap, "Replacing issues" in the tracking skill: successors first, then the replaced ones closed with their numbers                                                                                                                                                                     |
| A unit's work turns up more work (a bug, a follow-up)        | the tracking skill's "Work found mid-job": when the goal needs it, a sibling under the parent, never under the unit, and the parent's Plan updated with it; otherwise an issue of its own or a draft                                                                                                                      |
| The job is dropped                                           | each open issue closed `not planned` with one comment saying why, Status Cancelled, drafts archived                                                                                                                                                                                                                       |
| The job pauses on someone outside                            | a dated note on the parent, Status Waiting; back to In Progress with a dated note when it resumes                                                                                                                                                                                                                         |
| A new session resumes the job                                | the parent issue from the decision log, read fresh with `github_issue_read` `view` before any report                                                                                                                                                                                                                      |
| The user supplies an existing issue to track                 | one goal that lands once is the unit itself (Fixed from the plan); a goal of several units is the parent. On `shared` its body stays as it is, and the plan goes into sub-issues and comments. On `other` it is read as the spec and never edited; the plan stays on the user's side, as "Someone else's repository" says |

**OpenCode reads; every Issue and board write is yours.** The session's
`opencode-tools.issue` entry (`owner/repo#N`) names the issue the run works
on: the run reads it with its own tools as the spec, and is told which issue
its completing PR closes. OpenCode reads GitHub and pushes its task branch
(`git_push_send`), which asks you and you approve with `opencode_request_reply`
(`once`) against the `git_push_read` preview it reported
(`skill_view(name="opencode-tools:request")`). It reports each PR's head,
base, title and body but opens none: a PR request carries its whole body, and a
request over 2000 characters can only be rejected, so every `github_*` request
of a run is reject-only and denied by its rules. You read the reported texts as
a reader with only the repository would before approving the push, then open
each PR with your own `github_pr_create` (`head_sha` the pushed tip), link a
native stack with `github_stack_link` and set its labels, assignees, reviewers
and milestone (a reviewer only when the user names one, as the pull request
conventions say). Everything else on GitHub is yours too, mirrored from the run's
reports and the PRs you opened: the issue's layers ticked as their PRs open,
its Status, the parent and the other issues, comments, closing, drafts, the
board itself. The task branch reaches the issue through the PR's `Closes`/`Refs`,
never a linked branch.
What a run reports beyond its own steps is mirrored to GitHub by you, after
you have read it; a write the run tried and was refused comes back in its
report and is yours to make or not.

## Repository lifecycle

Use the decisions from [bootstrap](../../../engineering/create/repository/SKILL.md).
Find an existing repository and its Group with `/repos` and `~/ghq`. A missing
Group, a repository's record and its link to the Group are the Assistant's
registry operations: once the user has approved the Group (an organization
only when it names a real approved registry record), ask the Assistant with
`message_agent` for them, after the clone exists, giving the Group, the
repository with its owner and the link you need back; the reply wakes you.
Establish GitHub repositories with approved owner, visibility and history
through `github_repo_create` (`skill_view(name="github-tools:repos")`,
always on its own card): `template` for a starter, or an empty repository for
an approved scratch or history-preserving path (the history is pushed into
it). Clone through `ghq`, never `git init`; preserve
`upstream` when lineage is requested.

OpenCode receives the established clone and proposes/implements its skeleton,
project instructions and code. Do not invent an initial default-branch push to
make PR creation possible in an empty repository; resolve that bootstrap boundary
explicitly. Verify owner/visibility, remotes, and, once the Assistant has
answered, the workspace link and registry entry with `/repos`.
No credentials or private records belong in the repository or public descriptions.

## Merge

Use [acceptance](acceptance.md) before the
`github_pr_merge` card, and `skill_view(name="github", file_path="references/merge.md")`
for its method and message, how a finished stack is handed to the user to
land as one merge commit, and the worktrees and branches left after it.
After the merge, verify actual state with `github_pr_read` `view`. If further
stacked work was requested, tell the
build session what changed so it can propose the appropriate update; do not
grant history rewriting implicitly: with the user's explicit go, you
commission the repair from a build as
`skill_view(name="github", file_path="references/history-repair.md")`
describes it. Close the unit's issue and move the board as the table above
says, never for a job the user excluded.
