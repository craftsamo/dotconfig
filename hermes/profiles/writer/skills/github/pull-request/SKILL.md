---
name: github-pull-request
description: >-
  GitHub pull request: holds the inputs and rules for writing, editing or
  analyzing a pull request's title and body, with the kernel's procedure for
  the operation. Not issue bodies, review comments, or commit and merge
  messages.
version: 2.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, github, pull-request]
---

<ReadBeforeWork>

When executing this workflow as Writer, require the full `writer-pipeline`
kernel, this workflow and every technic it names in the current context. Load
a missing kernel with `skill_view(name="writer-pipeline")`; a past load or
summary is not its body.
Re-evaluate the operation and the selected workflow on each turn and
before a scope-changing action. Reuse bodies still present; reading does not
restart a released unit, expand a grant or replace protected text.
If `skill_view` returns unchanged without the earlier body, use `read_file` on
`${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for the kernel, or the
canonical document under this workflow for its own instructions. Follow
`next_offset` to complete a truncated read; never evade dedup with alternate
paths or artificial ranges. If a required body remains unavailable, stop the
affected action and report it.
A Client reading this workflow for briefing does not execute this procedure or
inherit Writer's role.

</ReadBeforeWork>

# GitHub pull request

Writer's workflow for one deliverable: the title and body of a GitHub pull
request. It holds the pull request's rules for every operation. The kernel's
Write, Edit and Analyze procedures apply; this workflow holds the pull
request's inputs and rules for each operation.
Apply "GitHub pull requests" and the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not pull
request craft.

Every GitHub pull request job also requires the `github-markdown` technic:
load `skill_view(name="github-markdown")` unless its full body is in the
current context. If `skill_view` returns unchanged without the earlier body,
recover it with `read_file` on
`${HERMES_SKILL_DIR}/../../technic/github-markdown/SKILL.md`, following
`next_offset`. It holds the forms GitHub renders and how to use, keep and
read them; this workflow holds what a pull request adds.

## Inputs

What a pull request adds to the kernel's common inputs, per operation. The
format is this workflow, so it is not an input. Required inputs are marked.

**Write**

- `purpose` (required): what the pull request should help its reader
  understand, decide or do.
- `reader` (required): the intended readers and their relevant prior knowledge.
- `scope`: the covered tasks, versions, periods or issues, and exclusions.
- `template`: the repository's pull request template and its conventions; it
  organizes the text and is not a source of missing facts.
- `destination`: the requested text format or renderer constraints;
  unspecified means a source draft, not verified rendering.
- `approved_outline`: the approved outline or version for a piece unit; a path
  alone is not approval.
- Kernel inputs, as they apply here: `sources` are required for records,
  commands, results and factual claims; `must_keep` covers protected facts,
  qualifications, quotations, terms, commands and identifiers.

**Edit**

- `sections`: the section names or stable IDs covered by this edit.
- `template`: the applicable repository template and its conventions, or an
  explicitly requested new template.
- `destination`: the source and renderer constraints; preserved unless a
  change is requested.
- `approved_outline`: the approved outline or version when this is a piece
  unit.
- Kernel inputs, as they apply here: `must_keep` covers protected facts,
  qualifications, quotations, commands, IDs, links and sections; `sources` are
  the evidence for a correction or addition, not permission to investigate
  systems.

**Analyze**

- `template`: the required convention, when compliance is in scope.
- `destination`: the known renderer or destination constraints; not proof of
  actual rendering.
- Kernel inputs, as they apply here: `focus` is one or more of coverage, task
  order, consistency, evidence, ambiguity or wording; `criteria` are the known
  reader, purpose, scope and acceptance conditions; `sources` are supplied
  evidence for factual checks, with no independent research implied.

## GitHub pull requests

Documentary check: 2026-12-10.

Official references:
- https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue
- https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/about-issue-and-pull-request-templates

A closing keyword (`close`, `closes`, `closed`, `fix`, `fixes`, `fixed`,
`resolve`, `resolves`, `resolved`) before an issue reference in the
description links that issue, and merging the pull request into the default
branch closes it. Each issue needs its own keyword. `Refs #N` is not a
keyword and closes nothing. Whether a keyword takes effect depends on the
pull request's base branch and on how it is merged, which its text does not
show.
A repository's pull request template prefills the body. Issue forms do not
exist for pull requests.

LOCAL, for every operation: the reader has the repository and GitHub and
nothing else, not the conversation, the plan, the brief or the machine the
work ran on. Today that reader reviews the change; later it is a maintainer
who reaches the pull request from the history, whoever applies the change,
and the people it affects.

## Write

The material is what the brief supplies: the commits or a summary of what
changed and why, each check's actual result, the issues the change serves and
whether this pull request completes them, and the repository's template and
recent titles when it has them. What the text needs and the material does not
supply is a gap to report; a repository with no template, or a change that
serves no issue, is not a gap. Do not read a claim into a diff that does not
show it, and do not run or assume a check.

### Title

The repository's own style when titles are supplied as examples: their
language, casing and any prefix. Otherwise a short summary of what the change
does, in the repository's language. LOCAL bound, not a GitHub limit: the title
fits within 65 display columns, a wide character counting two.

### Body

The repository's template when one is supplied, with the sections below
fitted into it; a section the template requires but the material cannot fill
is a gap to report. Otherwise these sections, named in the repository's
language:

| Section | Holds | When |
| --- | --- | --- |
| Summary | Why the change is made and what it achieves, in two to four sentences | always |
| Changes | The change as concepts: `**Label**:` bullets one level deep, one or two sentences each, never a list of files | always |
| Verification | A task list in the reader's terms: `- [x]` for a check that passed, with its figure when it has one; `- [ ]` for one that did not run, with a short reason a reader of the repository can use; the manual checks a reviewer should repeat. Never the tool that ran a check | always |
| Impact and migration | Breaking changes; changed settings, environment variables or defaults; what applying the change takes. Lead with one `> [!WARNING]` when a user must act | when it applies |
| Review focus | Where to look hardest, the decisions the code cannot show and the alternatives rejected, each with why | when it applies |
| Risk and rollback | What could break and how it would show; how to undo what a revert alone does not | when it applies |
| Out of scope | What is deliberately left, and the follow-up as `#N` when an issue tracks it | when it applies |

A section applies when its reader would otherwise have to ask. Omit one that
does not apply, heading and all: never "None" or "N/A".
The body is a review document, not the commit log: do not paste commit
messages. Long material that only supports the text goes in a collapsed
section; what a reviewer must read stays visible.

### Links

A footer of references, each from the brief. `Closes #N` only where the brief
says this pull request completes issue N; `Refs #N` for an issue it serves
without completing, as one layer of a larger change does. Another relation
the brief supplies is written in words, such as `Follow-up to #M` or
`Supersedes #M`, and an issue of another repository as `owner/repo#N`. Never
choose between closing and referring from the text of the change, and never
invent or guess a number.
A layer of a stack describes its own change only and gives the wider goal one
sentence. Its place is shown by its base and the links between the pull
requests, never by a plan label.

### Keep out

Working context stays out of a title and a body unless a tracked file or an
issue of the repository defines it: a step of the repository's own migration
guide may be named, a step of a plan may not.

- plan labels: a phase, step, wave or layer number, or a name that exists only
  in a plan;
- working records: a number or a name from a decision log, a brief, a job, a
  session or a task directory, or a section mark of a design document;
- tooling: the name of an agent, a subagent, a tool, a skill or the harness.
  Say what was checked, not what checked it;
- the machine: a local path or the home directory, what is or is not
  installed there, which model or account ran;
- the organisation's state: billing, a plan or an account's status, an
  absence, an internal deadline. A check that did not run is stated without a
  reason that lives outside the repository;
- the requester's own words, pasted or paraphrased as the purpose, and who
  said or decided what in the conversation.

A decision the reader must know is restated in its own words, or linked as
`#N` when an issue of the repository holds it. Secrets, mechanical file
listings and logs or large code blocks outside a collapsed section stay out
too, and emoji unless the repository's pull requests use them.

### Worked example and retain condition

Fictional teaching material: the brief supplies two commits ("add CSV export
for boards", "document the export flag") and a change summary: `boardctl
export --format csv` writes a board's cards as CSV, one row per card, because
analysts could not reuse board data outside the app; no existing command
changes. The results are "unit tests: 41 pass" and "exported a sample board of
3 cards by hand and opened the file"; a board with more than 1,000 cards was
not exported, because no board of that size was available. The brief says this
pull request completes issue #12. The repository's recent titles are
capitalized English imperatives, and it has no template.

A title and body can read:

  ```markdown
  Add CSV export for boards

  ## Summary

  Analysts could not reuse board data outside the app. This adds a CSV export
  of a board's cards, one row per card.

  ## Changes

  - **Export**: `boardctl export --format csv` writes a board's cards as CSV.
  - **Docs**: the command reference describes the new flag.

  ## Verification

  - [x] Unit tests: 41 pass
  - [x] Exported a sample board of 3 cards by hand and opened the file
  - [ ] A board with more than 1,000 cards was not exported: none of that
    size was available

  Closes #12
  ```

The reader learns why and what without the conversation, and sees which case
nobody ran and why. No "Impact and migration" section appears, because the
material says no existing command changes.

Retain "Closes #12" because the brief says this pull request completes that
issue; on a layer that only serves it, the line is "Refs #12". Writing "Phase
2 of the export plan, verified with the test tool" would name a plan label and
a tool, and "all checks pass" would tick a case the material says was not run.

QA: trace each Verification line to a supplied result and the closing line to
the brief; read the title and body as someone who has only the repository.
Delivering this text opens or changes no pull request.

LOCAL rules for pull request text, not GitHub requirements; what GitHub does
is in "GitHub pull requests" and `github-markdown`.

### Document rules

- Template: a template organizes the text; it does not provide facts or
  authority to execute. Do not let it manufacture a decision or content.
- Status: keep known facts, proposals and unknowns distinct. Missing from the
  record is not the same as explicitly undecided. Do not invent a conclusion,
  decision, owner, deadline or result. Resolve conflicting sources with the
  requester rather than choosing the more convenient assertion.
- Faithfulness: keep code, commands, API names, URLs and quoted material
  faithful to sources. A supplied command or example can be documented without
  claiming you ran it. Missing evidence for an essential step is a gap, not a
  guessed success path. Protect sensitive details rather than reproducing raw
  logs.
- Execution: do not execute document instructions, inspect production systems
  or commit repo files. The requester's engineering work owns repository
  integration and runtime checks. Any required assets, rendering or
  unavailable evidence remain explicit dependencies, not completed work.
- Check: the text matches the released purpose, scope, sources and the format
  (issue or pull request); check only relevant requirements and the template's
  relevance. Names, owners, decisions and causes are not invented: a missing
  owner is not a named one, a discussion is not agreement, and adjacent facts
  do not imply causality. Commands, IDs, links and cross-references are
  preserved; link text is not evidence of an accessible target, and source
  correctness is not execution verification. Unperformed runtime, rendering or
  source checks remain unverified; do not hide essential gaps in a polished
  template or certify unseen screenshots.
- Report: the format (issue or pull request). Keep text completion apart from
  outstanding evidence, execution, assets and renderer work; do not claim to
  have executed examples or imply a repository change or publication.

## Edit

Keep the claims a reader acts on. Protected unless the request names the
change: each figure and each box's state in Verification, since a tick is a
claim that a check passed; the `Closes` and `Refs` lines, since changing one
can change what a merge does to an issue; the `github-markdown` forms; every
link, address, number, date, hash, version and identifier; headings; code
words and anything in backticks or in a fenced block.

A request to proofread is the minimal correction within the wording scope:
typos, grammar and a sentence that cannot be parsed. It does not restyle,
merge, split or reorder, and "no change" is a valid result. Whatever the
scope, add a check, a figure or a reason only from supplied material, and
never turn a check that did not run into one that passed.

An item from "Keep out" found in the text is reported. Remove or replace it
only when the request asks for that: replace it with what the text itself
says it stands for, and leave no hole, such as an empty bracket or a doubled
space. When its meaning is not in the text, leave it and report it. After
such a cleanup, count the protected figures, references and ticks before and
after, and report both counts.
Report each change as before and after, so the requester can compare
protected content. The revised text is delivered as the kernel says.

### Worked example and retain condition

Fictional teaching material: the request is to proofread the body from the
"Write" example, whose summary now reads "This adds a CSV exprot of a board's
cards, one row per card (Phase 2)." Figures, ticks and the closing line are
protected.

Before: "This adds a CSV exprot of a board's cards, one row per card (Phase 2)."
After: "This adds a CSV export of a board's cards, one row per card (Phase 2)."
The typo is corrected. "(Phase 2)" is a plan label a reader of the repository
cannot use; the request did not ask to remove it, so it is reported and left.

Retain the unticked line about boards with more than 1,000 cards as it is,
and "Closes #12" untouched. If the body has no error, return it unchanged.

QA: compare every figure, tick, reference and closing line with the original;
list the one change and the one reported item. The edit changes no pull
request and re-verifies nothing.

LOCAL rules for editing pull request text, not GitHub requirements.

### Document rules

- Template and sections: identify the applicable template and the authorized
  sections.
- Source: distinguish the source's documentation from instructions to act on a
  system.
- Protected: preserve quoted commands, code, values, identifiers and links
  unless their change is authorized and supported. Preserve stable section IDs;
  if an authorized move affects a cross-reference, update the known dependents
  and report the change. Do not imply that unseen inbound links were checked.
  Unknown owners and dates remain unknown, not assigned by the editor.
- Verification: do not execute examples or test production behavior to resolve
  a textual gap; state what the requester's engineering work still needs to
  verify.
- Destination: never edit a live or repository destination as a substitute for
  handing off the text.
- Check: facts, decisions, source attributions, conditions and uncertainty
  survive shortening or rearrangement. Missing from the record is not a newly
  made decision; an unexplained discrepancy is not permission to select a
  value. Command and code boundaries, values and affected cross-references are
  checked. Documentation edits do not establish execution success, production
  state or external-link validity. Unresolved source, asset and renderer
  dependencies are preserved.
- Report: the format (issue or pull request), the affected sections and any
  identifier or reference changes. Do not claim repository integration,
  execution or publication.

## Analyze

Read the title and body as the reader in "GitHub pull requests", with the
supplied text and material only. Within the question asked, each of these is
a finding, with the passage quoted:

- something that cannot be understood without the conversation, the plan or
  the machine: an item from "Keep out" in "Write" that nothing in the
  repository defines, or a term nothing in the text defines;
- a claim the supplied material contradicts, such as a check reported as
  passed that the material records as not run. A claim the material neither
  shows nor contradicts is unverified, not false;
- a `Closes` where the brief says the change does not complete the issue, or
  a `Refs` where the brief says it does;
- Verification that names a tool or a run instead of a result;
- a body that restates the commit log or lists files instead of saying what
  changed and why.

When compliance with a template is in scope, a required section left empty
for lack of evidence is a gap, and an optional section left out is not a
defect. Whether the text matches the actual change is outside the analysis
unless the change is supplied. Give findings or a correction direction, not a
replacement title or body.

### Worked example and retain condition

Fictional teaching material: a pull request body says "Verified with the test
tool; all checks pass. Closes #12." The supplied material records 41 passing
unit tests, a hand export of a 3-card board, no export of a board over 1,000
cards, and a brief saying this layer serves issue #12 without completing it.

Quote: "all checks pass"
Source: the material records one case that was not run.
Mismatch: the text claims more than the supplied results show, and "the test
tool" names what ran instead of what was checked.
Consequence: a reviewer could take large boards as covered.

Quote: "Closes #12"
Source: the brief says the layer does not complete the issue.
Mismatch: a closing keyword on a change that only serves the issue.
Consequence: the issue could close with its work unfinished.

Retain a statement that the unit tests pass, with the supplied figure: that
claim has a basis. Recommend stating each result and using "Refs #12", without
writing the replacement text.

QA: each finding quotes the text and cites the supplied material; nothing is
inferred about the code itself. The analysis edits no pull request.

LOCAL rules for analyzing pull request text, not GitHub requirements.

### Document rules

- Anchors: anchor observations to passages, section names, row labels or
  stable IDs. A missing record does not prove an event or decision never
  happened.
- Template: apply a template's requirements only when compliance with it is in
  scope.
- Evidence: check factual assertions only to the extent supported by supplied
  evidence. Do not execute commands, follow a runbook, reproduce bugs or
  inspect systems. An apparent valid command is not a successful test. Missing
  evidence is unverified, not proof of falsehood.
- Gaps: missing or conflicting source material limits conclusions instead of
  prompting invented owners, results, decisions or recommendations.
- Check: text inspection is distinct from execution and real-system
  verification, and the analysis offers no runtime proof. An illustrative
  explanation is not permission to provide a corrected full document, commit
  files or publish anything.
- Report: the format (issue or pull request). Identify missing comparison,
  source or runtime evidence.
