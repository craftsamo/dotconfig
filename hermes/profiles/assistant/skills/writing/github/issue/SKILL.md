---
name: github-issue
description: "GitHub issue body: draft it, have Writer read it once, accept the result and hand it to engineering to file. Not the board, the filing or the tracking."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["github", "issue", "writing"]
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

# GitHub issue

Writer type `document` (format `issue`) · QA `prose` · one issue body per
released unit: a parent, a unit at Draft, a unit rewritten to Fixed. Filing
the body, the board and the job's tracking are engineering's.

Every GitHub issue job also requires the `writer-commissioning` technic: load
`skill_view(name="writer-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/writer-commissioning/SKILL.md`). It
holds what every writing job shares; this workflow holds what a GitHub issue
body adds, in Plan and in Execute.

## What it covers and who drafts

An issue body an engineering job files (a parent, a unit at Draft, a unit
rewritten to Fixed), or one the user asks Writer to write or edit. A single
issue the user asks for in Chat, worded on its card, stays Chat's and loads no
workflow. The Assistant drafts the body from the facts it has gathered, into
one Markdown file in the job directory (a roadmap's parent and every unit may
share it), and Writer reads it once. Writing is not OpenCode's: a run reads the
issue and never drafts, proofreads or writes it. What a body may carry, and how
its wording is agreed on a tier that is not the user's own, are the
`github-tracking` technic's.

Writer's `github-issue` workflow, with the operation:

- Edit: the one pass on the Assistant's draft (below), or an
  existing body with named changes and protected content. Wording is the
  default; structure changes or a new purpose need explicit release. Do not
  overwrite the source without authorization.
- Write: only when the user asks for Writer to write the
  body from supplied facts and evidence, for a defined reader and purpose (a
  small whole job needs no ceremony). That draft is the one pass; it is not
  proofread again. Its sections are yours to supply: the `github-tracking`
  shape for the issue's kind, or the repository's own template or form, goes
  into the brief as the template, since Writer holds no house form.
- Analyze: findings only, on the existing body and the question asked;
  supplied criteria only to the extent needed. An analysis is never a body to
  file. Advice before any text exists is not an analysis of an invented body:
  settle it with the user.

## Settle before release

- The issue's conditions: observed and expected behavior, or the feature goal;
  the reproduction and environment as supplied; sanitized evidence. Writer
  documents them; no bug investigation.
- Sources, style examples and templates have different roles. Facts, records
  and runtime claims need sources; another issue used as a style example is
  not evidence.
- Writer documents supplied evidence but never executes commands, reproduces,
  investigates or inspects a production system. A missing fact that prevents
  the requested result is a spec-gap, not permission to fill a plausible
  answer. Missing from the record is not a decision to leave a matter open.
  Conflicting sources go back for clarification, not silent reconciliation.
- Edit: the original file, the requested changes and the protected content:
  every address, link, number, date, identifier and code word.
- `humanizer` only when explicitly requested; default off. Never request the
  old lint score or a four-pass receipt from Writer's `github-issue` workflow.

## The unit loop

Writer reads the body once. Before an issue body (a parent, a unit at Draft,
a unit rewritten to Fixed) goes to the user or GitHub, one `specialist_call`
to `writer` (`kind: "work"`, an edit through Writer's `github-issue` workflow
of the body's file: proofread with the minimal correction, every address, link, number, date, identifier
and code word untouched) that also asks for what it finds unclear as a
spec: a requirement that reads two ways, an acceptance line nobody could
verify, a claim stronger than its evidence. Take a technical gap back to the
plan session as its own call (with no plan session, to the user or the owner
of the evidence), a decision to the user, and the Assistant folds the answers
in; one round, not a second proofreading. The corrected file, with the answers
folded in, is the one the Assistant accepts, the user sees and engineering
writes.

## Receive, accept and hand off

Writer returns the corrected file at the released destination. Its report
identifies the scope, released unit, sources and applicable checks as
checked / unmet / unverified. An edit also names the original and the
authorized changes; an analysis is a report, not a replacement body. Required
unverified checks remain open. Read the actual file under the writing QA gate,
not only Writer's report.

A text-only acceptance does not certify runtime behavior, a reproduction
nobody ran, rendering or public availability. Keep known decisions distinct from
missing records: request missing evidence rather than assigning owners,
deadlines or results during handoff.

The accepted body goes to engineering unchanged, with its source gaps and
unperformed checks intact, and engineering's filing steps write it to GitHub.
Acceptance is not filing: no Issue is created or edited, no Status moved and no
board touched by Writer's pass or by accepting its text. An analysis is
decision input, never a body to file.

## Boundaries

- Repository and GitHub actions stay engineering's, on their own cards:
  Writer never writes to either.
- This workflow covers an issue body only. A pull request's title and body are
  the `github-pull-request` workflow's; other documents have no Writer
  workflow, so the Assistant writes them itself, following the section "When
  no Writer workflow serves the deliverable" of `writer-commissioning`.
