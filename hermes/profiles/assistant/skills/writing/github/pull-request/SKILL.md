---
name: github-pull-request
description: "GitHub pull-request text: gather the facts, have Writer write or read the title and body, accept the result and hand it to the step that opens or edits the pull request. Not a build run's own pull requests, merges, reviews or comments."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["github", "pull-request", "writing"]
---

<ReadBeforeWork>

Re-evaluate the workflow when the request, mode or deliverable changes, including within a turn.
Reuse full-body instructions only while present in the current context, not a past load or summary.
When the kernel body is missing, load:

```text
skill_view(name="assistant-pipeline")
```

These dependencies also apply to direct entry. Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md`.
Recover this workflow and its own references from ${HERMES_SKILL_DIR} likewise.
Follow next_offset until the whole required document is available; do not invent alternate paths or ranges to evade dedup.
If the required instructions remain missing, stop the affected action and report it, never infer a pass.

</ReadBeforeWork>

# GitHub pull request

Writer type `document` (format `pull-request`) · QA `prose` · one pull
request's title and body per released unit. Opening or editing the pull
request, its labels, reviewers, checks and merge are the `github` technic's,
each on its own card.

Every GitHub pull request job also requires the `writer-commissioning`
technic: load `skill_view(name="writer-commissioning")` unless its full body
is in the current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/writer-commissioning/SKILL.md`). It
holds what every writing job shares; this workflow holds what a pull
request's text adds, in Plan and in Execute.

## What it covers and who drafts

A title and body the user asks to have written, reworked or reviewed: for a
branch that is already pushed and that the user names, or for a pull request
that exists, open or merged.

Not this workflow's:

- **A build run's own pull requests.** The run writes their text, and Execute
  reads it before the push and opens them as reported
  (`engineering-commissioning`'s Execute); a defect in that text goes back to the run. This
  workflow adds no pass to a build's delivery.
- **A pull request opened with words the user gives, or a one-line fix to a
  text.** That stays Chat's and loads no workflow.
- **A merge's subject and body**, which the `github` technic's
  `references/merge.md` sets, **a review**, which is never written for the
  user, and comments.

Writer's `github-pull-request` workflow, with the operation:

- Write: a new title and body from the facts you gathered,
  for a pushed branch with no text yet or a full rewrite the user asks for.
  That draft is the one pass; it is not proofread again.
- Edit: an existing text with named changes and protected
  content. Wording is the default; structure changes or a new purpose need
  explicit release. The original stays in the job directory and is never
  overwritten.
- Analyze: findings only, on the existing text and the
  question asked. An analysis is never a text to publish.

## Settle before release

- **The facts**, gathered with your own reads (`github_pr_read`, the terminal
  reads `account-operations` allows, or an OpenCode read run): the commits
  and what they change, each check's actual result, and the issues the change
  serves. They go to Writer as files in the job directory. Writer documents
  them; it does not read the repository, run a check or judge the code.
- **What it closes** is yours to state in the brief, from the scope:
  `Closes #N` only for the pull request that completes the issue, `Refs #N`
  for any other, as "Closing references" in the `github` technic's
  `references/pull-requests.md` says. Writer never chooses between them.
- **The repository's habit**: its pull request template when it has one, and
  a few recent merged titles as examples of language and style. They are
  style, not evidence.
- **Who reads it**: the repository's tier, read as the `github-tracking`
  technic's "Tiers" says. On a `shared` or `other` target the exact words are
  agreed with the user before the call, as its "Before writing, by tier"
  says, after Writer's pass.
- **Edit**: the original file, the requested changes and the protected
  content: every figure and tick in the checks, the closing lines, links,
  numbers, identifiers and code words.
- `humanizer` only when explicitly requested; default off.

## The unit loop

One `specialist_call` to `writer` (`kind: "work"`) per text. A gap Writer
reports (a check with no result, a term nothing defines, a claim with no
basis) goes to whoever holds the evidence: your own read, the session that
built the branch, or the user for a decision. Neither you nor Writer fills
it. Fold the answers in through a further turn of the same Writer session,
not a second commission.

## Receive, accept and hand off

Writer returns the file at the released destination, and its report names
the scope, sources and applicable checks as checked / unmet / unverified. An edit also names the original and the authorized changes; an
analysis is a report, not a replacement text. Read the actual file under the
writing QA gate, not only Writer's report. Then, yourself:

- compare the protected content with the original or the facts: figures,
  ticks, closing lines, references and code words;
- read the title and body as someone with only the repository would, against
  the `github` technic's `references/text-hygiene.md`: no item it names may
  remain.

A text-only acceptance does not certify that the description matches the
change, that a check ran or that CI is green.

The accepted text goes unchanged to the GitHub step, on its own card:
`github_pr_create` for a pushed branch, `github_pr_edit` for an existing pull
request, as the `github` technic's `references/pull-requests.md` says. Read
the pull request right before the call: when its text changed since the copy
Writer worked from, stop and take the difference to the user instead of
overwriting it, and keep the replaced text in the job directory. An analysis
ends with its findings to the user and publishes nothing. Acceptance is not
publication: no pull request is opened or edited by Writer's pass or by
accepting its text.

## Boundaries

- Writer never opens, edits or comments on a pull request and never reads the
  repository.
- A build run's pull request text stays engineering's.
- This workflow covers a pull request's title and body only. An issue body is
  the `github-issue` workflow's; other documents have no Writer workflow, so
  the Assistant writes them itself, following the section "When no Writer
  workflow serves the deliverable" of `writer-commissioning`.
