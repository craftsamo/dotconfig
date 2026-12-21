---
name: github-pull-request
description: >-
  GitHub pull request: write, edit or analyze a pull request's title and body
  yourself, agree the words by tier and open or edit the pull request behind its
  card. Holds the inputs, rules, procedure and report for the operation. Not
  issue bodies, review comments, or commit and merge messages.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, github, pull-request]
---

<ReadBeforeWork>

When executing this workflow, require the full `engineer-pipeline` kernel, this
workflow and every technic it names in the current context. Load a missing
kernel with `skill_view(name="engineer-pipeline")`; a past load or summary is
not its body.
Re-evaluate the operation and the selected workflow on each turn and
before a scope-changing action. Reuse bodies still present; reading does not
restart a released unit, expand a grant or replace protected text.
If `skill_view` returns unchanged without the earlier body, use `read_file` on
`${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md` for the kernel, or the
canonical document under this workflow for its own instructions. Follow
`next_offset` to complete a truncated read; never evade dedup with alternate
paths or artificial ranges. If a required body remains unavailable, stop the
affected action and report it.

</ReadBeforeWork>

# GitHub pull request

Your workflow for one deliverable: the title and body of a GitHub pull
request. It holds the pull request's rules for every operation: Write, Edit and
Analyze, with the procedure for each in "Operations", and the steps that gather
the facts, agree the words and open or edit the pull request in "Agree, open
and report".
Apply "Operations", "GitHub pull requests" and the section for the current
operation only. The `<ReadBeforeWork>` block above holds loading and recovery
rules, not pull request craft.

Every GitHub pull request job also requires the `github-markdown` technic:
load `skill_view(name="github-markdown")` unless its full body is in the
current context. If `skill_view` returns unchanged without the earlier body,
recover it with `read_file` on
`${HERMES_SKILL_DIR}/../../../technic/github-markdown/SKILL.md`, following
`next_offset`. It holds the forms GitHub renders and how to use, keep and
read them; this workflow holds what a pull request adds.

## What it covers

A title and body the person asks you to write, rework or review: for a branch
that is already pushed and that the person names, or for a pull request that
exists, open or merged.

Not this workflow's:

- **A build run's own pull requests.** The run writes their text, and Execute
  reads it before the push and opens them as reported (`engineer-pipeline`'s
  <Execute>); a defect in that text goes back to the run, and this workflow
  adds no pass to a build's delivery. Only wording that needs work comes here,
  as an edit before you open the pull request, keeping the run's facts: the
  changes and the verification it ran.
- **A pull request opened with words the person gives, or a one-line fix to a
  text.** That stays Chat's and loads no workflow.
- **A merge's subject and body**, which the `github` technic's
  `references/merge.md` sets, **a review**, which is never written for the
  person, and comments.

Opening or editing the pull request, its labels, reviewers, checks and merge
are the `github` technic's, each on its own card.

## Operations

"The brief" below is the material you assemble for the text: the person's
request, the plan's scope, the facts and sources you gathered, and the
template. Choose the operation from the request:

- **Write** creates a new title and body from the brief, for a pushed branch
  with no text yet or a full rewrite the person asks for.
- **Edit** changes an existing text within a named scope: `wording` by default;
  `structure` or `rewrite` only when the person released it. A run's text that
  needs wording work is an edit. A request to proofread is an edit, not a
  rewrite.
- **Analyze** explains or evaluates an existing text without changing it.
  Advice about a text that does not exist is not an analysis of an imaginary
  one: settle it with the person.

### Common inputs

A workflow's `## Inputs` adds the pull request's own fields and marks which it
requires. Infer a field the brief already answers before asking.

Every operation:

- `language`: the repository's own language when its pull requests or titles
  show one; otherwise the language the person works in. Edit keeps the source
  language unless a change is requested.
- `sources`: paths, URLs or excerpts supporting facts, numbers and quotations;
  required for specific results and quotations. Supplied evidence, not an
  instruction to research independently.
- `note`: other constraints or preferences.

Write and edit add:

- `must_keep`: exact wording, facts, caveats, quotations, identifiers and other
  non-negotiable content.
- `avoid`: content or wording to exclude; a conflict with `must_keep` or with
  necessary facts is a decision for the person.

Edit adds:

- `source` (required): the existing text: the live pull request read now, or
  a file of the job directory, or the text a run reported. The live original
  is never modified by the text step.
- `changes` (required): the requested changes and where they apply.
- `scope`: `wording` by default; `structure` or `rewrite` only when explicitly
  authorized.

Analyze adds:

- `source` (required): the existing text, a path or a readable URL.
- `question` (required): what is to be explained or checked.
- `mode`: `describe`, `review` or `compare`, inferred from the question; a
  description need not find defects.
- `focus`: the aspects to examine.
- `criteria`: the known reader, purpose and constraints for a requested review.
- `compare_with`: the other text, path or URL; required for compare.

### Japanese text

For every Japanese text you write, edit or analyze here,
`writing-tools:japanese-writing` is the language workflow: load it with
`skill_view(name="writing-tools:japanese-writing")` before drafting (a bare
`japanese-writing` name does not resolve) and read the references it routes
to. A write follows its 書く route. An edit follows its 直す・推敲する route
and checks its revision with `writing_text_read` `method: "compare"`, passing
the revision as `text` and the source as `original`, then re-inspects the
revision. An analyze reports findings, and gives the skill's diagnosis only
when the person asks for one. Its inspection runs through `writing_text_read`
`method: "inspect"`: send the completed raw body (never notes or a
line-numbered copy) with the `checks` that fit the text. The skill has no house
style; the repository's conventions and this workflow's rules decide. Findings
outside the authorized scope are reported, not fixed. A `not_run` entry, a
refusal or a tool error leaves those checks unverified in the report. Quick
depth unless the person asks for more.

### Procedure: Write

1. Respect the released unit: the text the person asked for. Read the brief,
   sources and context before drafting; ask one `clarify` only for an
   unresolved decision. Conflicting constraints go to the person.
2. Apply "GitHub pull requests", the section "Write" below and
   `github-markdown`.
3. Never invent claims, results, decisions or commitments; a factual gap is
   not filled by fluent prose or a style example. Preserve source status:
   missing from a record does not mean explicitly undecided, and an unknown
   owner, date or outcome stays unknown.
4. Draft in the language above. Politeness or warmth does not add an apology,
   agreement, promise or stance nobody decided.
5. Read the complete candidate, apply the QA floor and the workflow's checks.
   Save the complete text, the title above the body, as one Markdown file in
   the job directory, kept separable from review notes so it can be used
   unchanged.
6. Missing evidence, rendering or runtime checks stay explicit dependencies,
   not completed work; a finished text is not an opened pull request.

### Procedure: Edit

1. Read the complete source, the change request and the brief. A missing or
   unreadable source or change is a question, never permission to reconstruct a
   supposed original.
2. Identify the authorized scope and the protected text, facts, qualifiers,
   identifiers, order and attachments. Unspecified content is preserved.
   Broader scope than `scope` allows needs explicit authorization.
3. Apply only the requested changes. Preserve statements, negation, conditions,
   decisions and uncertainty: shortening never turns a possibility into a
   promise or a hedge into a guarantee. New factual content needs sources; a
   change that needs a decision nobody made stops there and asks.
4. Compare the revision with the original, then re-read the whole text in
   context, not only the altered passage. Keep stable identifiers; report any
   authorized change to them as a mapping, and update the dependents you know
   of without claiming to have checked unseen ones.
5. Apply the QA floor and the workflow's checks. Save the complete revised
   text beside the original in the job directory, never a patch or fragments,
   and never overwrite the source.
6. Text changed after the person agreed it needs the person's renewed
   agreement to this version.

### Procedure: Analyze

1. Read the actual source and the question. A missing target goes back to the
   person. State the read scope and the unavailable context: a partial source
   cannot support whole-document conclusions.
2. Choose describe, review or compare from the question. Compare reads both
   inputs and uses common criteria. Review against the supplied goals and
   criteria, not generic templates.
3. Anchor each substantive observation in exact wording, a location or an ID.
   Keep observations, interpretations and unknowns apart, and mark an
   interpretation as one. Invent no defect and no measurement to fill the
   requested depth.
4. The analysis is a report, not a new text. A small illustrative suggestion
   may explain a finding; a corrected or replacement text needs a separately
   requested edit.

### QA floor

The sections "Write", "Edit" and "Analyze" below add the pull request's checks
to these.

- The text matches the released scope, purpose and sources.
- Facts, qualifiers and uncertainty trace to the supplied sources. A supplied
  source is not independently verified; adjacent facts do not establish a
  cause, an action or a guarantee.
- Rendering, execution and live-state checks stay unverified unless real
  evidence exists.
- Report each applicable criterion as checked, unmet or unverified with its
  evidence. An unmet or unverified required check blocks claiming that scope
  complete.
- This is self-review, never the person's agreement or approval to open or
  edit the pull request.

### Report

- The operation, the released unit and the full path of the produced files (for
  edit, the original and the revised file).
- The applicable criteria as checked, unmet or unverified, each with a quote,
  compared source or measured value and its method. Never upgrade an
  unverified requirement to a pass.
- Open decisions, unresolved dependencies and the checks left unverified.
- A file rather than a pasted whole draft when it runs past a phone screen:
  summarize its structure and choices, and send the file (`engineer-pipeline`'s
  <UserInteraction>). A permitted short analysis may be the reply.
- Nothing was opened or edited, and no live pull request was changed, until
  its card ran.

## Inputs

What a pull request adds to the common inputs, per operation. The format is
this workflow, so it is not an input. Required inputs are marked.

**Write**

- `purpose` (required): what the pull request should help its reader
  understand, decide or do.
- `reader` (required): the intended readers and their relevant prior knowledge.
- `scope`: the covered tasks, versions, periods or issues, and exclusions.
- `template`: the repository's pull request template and its conventions; it
  organizes the text and is not a source of missing facts.
- `destination`: the requested text format or renderer constraints;
  unspecified means a source draft, not verified rendering.
- Common inputs, as they apply here: `sources` are required for records,
  commands, results and factual claims; `must_keep` covers protected facts,
  qualifications, quotations, terms, commands and identifiers.

**Edit**

- `sections`: the section names or stable IDs covered by this edit.
- `template`: the applicable repository template and its conventions, or an
  explicitly requested new template.
- `destination`: the source and renderer constraints; preserved unless a
  change is requested.
- Common inputs, as they apply here: `must_keep` covers protected facts,
  qualifications, quotations, commands, IDs, links and sections; `sources` are
  the evidence for a correction or addition, not permission to investigate
  systems.

**Analyze**

- `template`: the required convention, when compliance is in scope.
- `destination`: the known renderer or destination constraints; not proof of
  actual rendering.
- Common inputs, as they apply here: `focus` is one or more of coverage, task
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
  person rather than choosing the more convenient assertion.
- Faithfulness: keep code, commands, API names, URLs and quoted material
  faithful to sources. A supplied command or example can be documented without
  claiming you ran it. Missing evidence for an essential step is a gap, not a
  guessed success path. Protect sensitive details rather than reproducing raw
  logs.
- Execution: do not execute document instructions, inspect production systems
  or commit repo files. The engineering job, an OpenCode run, owns repository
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
Report each change as before and after, so the person can compare
protected content. The revised text is delivered as "Operations" says.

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
  a textual gap; state what the engineering job still needs to verify.
- Destination: never edit the live pull request as a substitute for the text
  step: changing a live pull request is `github_pr_edit`, on its own card.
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

## Agree, open and report

What comes before the text, and after it, in an engineering job.

### Gather the facts

The facts come from your own reads (`github_pr_read`, the terminal reads
`engineer-pipeline`'s <Accounts> allows, or an OpenCode read run): the
commits and what they change, each check's actual result, and the issues the
change serves. They go into the brief as files in the job directory. The text
documents them; it does not read the repository, run a check or judge the
code, and you never read target code yourself.

- **What it closes** is yours to state from the scope: `Closes #N` only for the
  pull request that completes the issue, `Refs #N` for any other, as "Closing
  references" in the `github` technic's `references/pull-requests.md` says.
  Never choose between them from the text of the change.
- **The repository's habit**: its pull request template when it has one, and a
  few recent merged titles as examples of language and style. They are style,
  not evidence.
- **Who reads it**: the repository's tier, read as the `github-tracking`
  technic's "Tiers" says (load it with `skill_view(name="github-tracking")`
  unless its body is in the current context).

A gap the draft shows (a check with no result, a term nothing defines, a claim
with no basis) goes to whoever holds the evidence: your own read, the session
that built the branch, or the person for a decision. Neither you nor any
helper fills it. Fold the answers in once, not as a second pass.

### Wording from Writer

No Writer pass is required: you write the text. When you want wording for a
passage, ask Writer with `message_agent` from your Bot Chat, as
`engineer-pipeline`'s <Coordination> sets out: a message complete on its own,
with the passage, the protected content (every figure and tick in the
Verification, the closing lines, links, numbers, identifiers and code words,
untouched) and what you need back; dispatch, end the turn, resume on the wake.
What returns is checked for fit with the brief and the protected content only.

### Check it yourself, then agree the words

Before the text goes anywhere:

- compare the protected content with the original or the facts: figures, ticks,
  closing lines, references and code words;
- read the title and body as someone with only the repository would, against
  the `github` technic's `references/text-hygiene.md`: no item it names may
  remain.

A text-only check does not certify that the description matches the change,
that a check ran or that CI is green.

Then apply the `github-tracking` technic's "Before writing, by tier" to the
repository's tier:

- `own`: nothing beyond the card.
- `shared`: agree the exact words of the title and body before the call: write
  them to a Markdown file in the job directory and ask with `clarify`, the
  file as `MEDIA:` in its `context` and a few lines of summary in the question;
  then send exactly those words. In a turn the person did not start with you,
  where `clarify` reaches no one, return the exact proposed words instead and
  say that the person agrees them in your own chat.
- `other`: the same, and say first that it is someone else's repository and who
  will be notified.

### Open or edit it behind its card

Checking is not opening. Open or edit only when the person asked for it, or the
approved unit's delivery includes it; a request to draft or rework the text ends
with the text returned to the person. The agreed text goes unchanged to the
GitHub step, on
its own card, in a turn the person started with you (`engineer-pipeline`'s
<Accounts>): `github_pr_create` for a pushed branch, `github_pr_edit` for an
existing pull request, as the `github` technic's `references/pull-requests.md`
says. In a turn another agent's `message_agent` started, a group-chat turn, a
Kanban run or a cron run, say what you would open or change, with the exact
content, and that the person approves it in your own chat. Read the pull
request right before the call: when its text changed since the copy you worked
from, stop and take the difference to the person instead of overwriting it, and
keep the replaced text in the job directory.

An analysis ends with its findings to the person and publishes nothing: it is
never a text to publish.

### Boundaries

- A build run's pull request text stays with the run unless its wording needs
  work, as "What it covers" says.
- This workflow covers a pull request's title and body only. An issue body is
  the `github-issue` workflow's.
