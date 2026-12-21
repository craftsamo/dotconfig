---
name: github-issue
description: >-
  GitHub issue: write, edit or analyze an issue's title and body yourself, agree
  the words by tier and file them behind their card. Holds the inputs, rules,
  procedure and report for the operation. Not pull request text, a tracker's
  fields or another tracker's issues.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, github, issue]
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

# GitHub issue

Your workflow for one deliverable: the title and body of a GitHub issue. It
holds the issue's rules for every operation: Write, Edit and Analyze, with the
procedure for each in "Operations", and the steps that agree the words and file
them in "Agree, file and report".
Apply "Operations", "GitHub issues" and the section for the current operation
only. The `<ReadBeforeWork>` block above holds loading and recovery rules, not
issue craft.

Every GitHub issue job also requires the `github-markdown` technic: load
`skill_view(name="github-markdown")` unless its full body is in the current
context. If `skill_view` returns unchanged without the earlier body, recover
it with `read_file` on
`${HERMES_SKILL_DIR}/../../../technic/github-markdown/SKILL.md`, following
`next_offset`. It holds the forms GitHub renders and how to use, keep and
read them; this workflow holds what an issue adds.

## What it covers

An issue body an engineering job files (a parent, a unit at Draft, a unit
rewritten to Fixed), or one the person asks you to write, edit or analyze. What
a parent, a unit at Draft and a unit at Fixed must hold, and what a body may
carry, are the `github-tracking` technic's ("Issue bodies", "Background",
"Which links a body may carry"); when each is filed is
`engineering-commissioning`'s. A single issue the person asks for with words of
their own, worded on its card, stays Chat's and loads no workflow.

Writing is not OpenCode's: a run reads the issue and never drafts, proofreads
or writes it. Filing the body, the board and the job's tracking are separate
steps on their own cards.

## Operations

"The brief" below is the material you assemble for the text: the person's
request, the plan's scope, the facts and sources you gathered, and the
template. Choose the operation from the request:

- **Write** creates a new text from the brief.
- **Edit** changes an existing text within a named scope: `wording` by default;
  `structure` or `rewrite` only when the person or the plan released it. A
  request to proofread an existing body is an edit, not a rewrite.
- **Analyze** explains or evaluates an existing text without changing it.
  Advice about a text that does not exist is not an analysis of an imaginary
  one: settle it with the person.

### Common inputs

A workflow's `## Inputs` adds the issue's own fields and marks which it
requires. Infer a field the brief already answers before asking.

Every operation:

- `language`: the repository's own language when its issues or titles show
  one; otherwise the language the person works in. Edit keeps the source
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

- `source` (required): the existing text: the live issue read now, or a file
  of the job directory. The live original is never modified by the text step.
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

1. Respect the released unit: the text the person asked for, or the unit the
   plan released. Read the brief, sources and context before drafting; ask one
   `clarify` only for an unresolved decision. Conflicting constraints go to the
   person.
2. Apply "GitHub issues", the section "Write" below and `github-markdown`.
3. Never invent claims, positions, results, quotations, decisions or
   commitments; a factual gap is not filled by fluent prose or a style
   example. Preserve source status: missing from a record does not mean
   explicitly undecided, and an unknown owner, date or outcome stays unknown.
4. Draft in the language above. Politeness or warmth does not add an apology,
   agreement, promise or stance nobody decided.
5. Read the complete candidate, apply the QA floor and the workflow's checks.
   Save the complete text, the title above the body, as one Markdown file in
   the job directory (a roadmap's parent and every unit may share it), kept
   separable from review notes so it can be filed unchanged.
6. Missing evidence, rendering or runtime checks stay explicit dependencies,
   not completed work; a finished text is not a filed issue.

### Procedure: Edit

1. Read the complete source, the change request and the brief. A missing or
   unreadable source or change is a question, never permission to reconstruct a
   supposed original.
2. Identify the authorized scope and the protected text, facts, qualifiers,
   identifiers, order and attachments. Unspecified content is preserved.
   Broader scope than `scope` allows needs explicit authorization; do not
   reopen an approved structure in a wording edit.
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

The sections "Write", "Edit" and "Analyze" below add the issue's checks to
these.

- The text matches the released scope, purpose and sources.
- Facts, qualifiers and uncertainty trace to the supplied sources. A supplied
  source is not independently verified; adjacent facts do not establish a
  cause, an action or a guarantee.
- Rendering, execution and live-state checks stay unverified unless real
  evidence exists.
- Report each applicable criterion as checked, unmet or unverified with its
  evidence. An unmet or unverified required check blocks claiming that scope
  complete.
- This is self-review, never the person's agreement or approval to file.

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
- Nothing was filed, and no live issue was changed, until its card ran.

## Inputs

What an issue adds to the common inputs, per operation. The format is this
workflow, so it is not an input. Required inputs are marked.

**Write**

- `purpose` (required): what the issue should help its reader understand,
  decide or do.
- `reader` (required): the intended readers and their relevant prior knowledge.
- `scope`: the covered tasks, versions, periods or issues, and exclusions.
- `template`: the repository's issue template or form and its conventions; it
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

## GitHub issues

Documentary check: 2026-12-10.

Official references:
- https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/about-issue-and-pull-request-templates
- https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms
- https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/adding-sub-issues
- https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/managing-issue-types

A repository can supply issue templates and issue forms; a form's answers are
converted to Markdown in the issue's body.
An issue's parent and sub-issues and its type are GitHub's own relations and
fields, set outside its text.

## Write

Determine whether the supplied request is a bug report, feature request or
task. For a bug, distinguish observed behavior, expected behavior, supplied
reproduction steps and the environment in which observations were made.
For a feature/task, state the desired outcome and constraints instead of
inventing a bug reproduction.

Keep hypotheses separate from demonstrated causes. A log excerpt can support
an observation without proving why it occurred. Include only relevant,
sanitized excerpts; do not expose tokens, personal data or internal paths
merely because they were present in the input.

Missing versions, reproduction steps or acceptance conditions remain gaps.
Do not run code, inspect a production system or assign a diagnosis to make
the report look complete. Use the supplied issue template where applicable.

### Make the report inspectable

For a bug, lead with the observed failure and affected task rather than a
suspected component. Separate the expected outcome and its basis from the
actual observation. Order supplied reproduction steps so another reader can
identify the starting state, action and failure point; do not claim those
steps are reproducible when necessary conditions are missing.

Attach environment and sanitized evidence to the observation they describe.
Label a reporter's hypothesis as a hypothesis even when a log mentions the
same component. Describe missing steps or versions as evidence gaps, not
guessed defaults. For a feature or task, use the desired outcome and supplied
acceptance conditions instead; bug sections are guides, not mandatory slots.

### Worked example and retain condition

Fictional teaching material: a reporter used app v3.2 on macOS, opened an
existing board, selected Archive and saw "Request timed out." The supplied
help says archiving should change the board's status to Archived. The exact
OS version and request log are absent; "cache issue?" is the reporter's guess.

A report passage can read: "Archive shows Request timed out on an existing
board in app v3.2 on macOS. Supplied steps: open an existing board, select
Archive. Observed: Request timed out. Expected from the help: status changes
to Archived. Exact OS version and request log were not supplied. Reporter
hypothesis: a cache issue; cause not established."
The report allows inspection of the known path without pretending that you
reproduced it or that the timeout proves a cache defect.

Retain "Add CSV export so analysts can reuse board data" as a feature goal
when that is the request. Inventing a failing export sequence or a confirmed
fix would make the issue less reliable, not more complete.

QA: for the requested issue type and released section, trace observations and
expectations separately; missing runtime evidence limits reproduction claims.

QA: the issue can be understood within its stated evidence and scope, observed
and expected states are distinct, and no unsupported fix or closing link is
invented. Delivering issue text does not create or edit a tracker entry.

Source: fact/interpretation separation adapted from [natural-japanese v1.5.0 writing constitution](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md).
Issue construction and the fictional example are local applications, not upstream quotations.

### On GitHub

- **Title.** For a feature or a task, an action phrase in the repository's
  language; for a bug, the observed failure, as above. Detail belongs to the
  body. No status or phase label in a title.
- **Sections.** They come from the brief: its template or draft, or the
  repository's issue template or form when supplied; use its section names
  and order. A section the template requires but the material cannot fill is
  a gap to report, not a section to drop or pad. With no template, the kind
  of issue (bug, feature or task) decides the sections, as above. Do not
  import a form from another repository or from memory.
- **No standing in the text**, unless the supplied template asks for it. A
  body is the report or specification as it stands: no status line, no dated
  update log, no "Parent: #n", no phase or wave numbering. GitHub's relations
  and fields carry order, parentage and standing.
- **Checks.** Acceptance and done criteria, and steps someone will carry out
  and tick, are a task list, one check per line, worded so that a reader
  outside the conversation could carry it out. A bug's reproduction steps are
  not checks and take no boxes.
- **Sources.** A fact that came from somewhere names where, in a form from
  `github-markdown`. A fact with no supplied source is a gap to report, not a
  claim to write.

LOCAL rules for issue text, not GitHub requirements.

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

Keep observed and expected behavior, reproduction conditions, feature goals
and proposed solutions distinguishable. Clarifying a report must not invent
a reproduction, elevate a hypothesis to root cause or imply a fix was tested.

Preserve relevant IDs, versions and sanitized evidence. Redact secrets or
personal data without replacing their absence with a fictitious log result.
An issue template may organize the report but cannot supply missing facts.

### Clarify evidence without diagnosing

For a bug, repair the released observed/expected distinction or the ordering
of supplied reproduction steps, without inventing a starting state. Keep
environment and evidence attached to the observation. Reordering sections
needs structure scope; clarifying a title need not redesign the report.
For features/tasks, retain desired outcomes rather than adding bug sections.

Leave untouched sections and protected content unchanged. A no-op is legitimate
when the report is already clear. A hypothesis stays a hypothesis even when
it suggests a plausible fix; an unprovided log cannot become proof of cause.
These are editing guides, not authority to reproduce the bug or operate a tracker.

### Worked example and retain condition

Fictional teaching material: the request permits correcting only the title's
unsupported diagnosis. The reporter's v3.2 steps end with "Request timed out"
after Archive. "Cache issue?" is a guess; expected Archived status comes
from supplied help. Sanitized evidence and environment fields are protected.

Before: "Cache corruption prevents archiving."
After: "Archive shows Request timed out in v3.2."
The title now states the observation the report supports rather than its
unestablished cause. The steps, expected status, environment and evidence stay
unchanged; the edit does not imply successful reproduction or a tested fix.

Retain "Possible cache issue" in an explicitly labeled hypothesis section.
If only spelling corrections were authorized, flag the title's diagnosis as
outside scope rather than silently replace it. A feature request with a clear
desired outcome needs no fabricated observed failure to qualify as complete.

QA: inspect changed claims against their specific supplied evidence and scope;
preserve uncertainty and do not widen a partial report into a runtime verdict.

QA: changes remain within the requested editing scope, each new factual
statement has support, and uncertainty is retained. Deliver the edited text;
do not modify a tracker, add invented closing links or run reproduction steps.

Source: fact/interpretation separation adapted from [natural-japanese v1.5.0 writing constitution](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md).
Issue-edit boundaries and the fictional example are local applications, not upstream quotations.

### On GitHub

- **Protected unless the request names the change.** The `github-markdown`
  forms; every link, address, number, date, hash, version and identifier;
  code words and anything in backticks or in a fenced block; headings, whose
  names are the repository's or the person's.
- **A request to proofread is the minimal correction within the wording
  scope.** Typos, grammar and a sentence that cannot be parsed; it does not
  restyle, merge, split or reorder.
- **Replace or add.** When it is unclear whether a line replaces another or
  adds to it, leave both as they are and report it.
- **What reads unclear as a specification**, when the brief asks for it, is
  reported and not rewritten: a requirement that reads two ways; a check
  nobody outside the conversation could carry out; a claim stronger than the
  evidence beside it; a count, a list or a name that disagrees with another
  place in the body; one word used for two things, or two words for one.
- **Changes.** Report each change as before and after, so the person can
  compare protected content. The revised text is delivered as "Operations"
  says.

LOCAL rules for editing issue text, not GitHub requirements.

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
- Destination: never edit the live issue as a substitute for the text step:
  changing a live issue is `github_issue_edit`, on its own card.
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

Distinguish a bug report, feature request and task before judging completeness.
For a bug, inspect observed/expected behavior, reproduction conditions and
environment. For a feature, inspect the desired outcome and constraints.

Quote the evidence behind a claimed ambiguity or unsupported diagnosis.
Logs may show a failure without proving its cause. Missing reproduction
information is not evidence that the bug cannot occur. Do not execute steps,
access production systems or research a diagnosis under this writing task.

### Evaluate what the report establishes

For bugs, trace the observed versus expected outcome, supplied ordered steps,
environment and sanitized evidence. Check whether the expectation has a stated
basis and whether reproduction claims exceed the supplied conditions. For
features/tasks, inspect the desired outcome instead. These guides do not
require bug fields for every issue or authorize reproducing supplied steps.

Build a finding from quote to source/evidence, mismatch and consequence for
triage. Separate an actual defect in the text from missing evidence and
optional preference for another template. Distinguish a hypothesis from an
established cause, even if plausible. Give findings or a correction direction,
not a replacement draft, system diagnosis or tracker operation.

### Worked example and retain condition

Fictional teaching material: an issue title says "Cache corruption prevents
archiving." The supplied v3.2 report describes selecting Archive and seeing
"Request timed out." Help establishes expected Archived status; the reporter
asks "Cache issue?" and supplies no causal investigation.

Quote: "Cache corruption prevents archiving."
Source: the timeout observation and reporter's question establish failure and
a hypothesis, not cache corruption.
Mismatch: the title elevates that hypothesis to a confirmed cause.
Consequence: triage could be steered toward an unproved component. Recommend
separating observed failure from suspected cause without rewriting the issue
or claiming to have reproduced the timeout.

Retain "Possible cache issue" when labeled as a hypothesis. Missing exact OS
version limits reproduction confidence, not the possibility of the bug.
An alternate issue template is optional preference unless explicitly required;
missing logs mean missing evidence, not proof that the reported failure is false.

QA: ground only the requested textual findings in the supplied report; do not
turn a clarity review into root-cause research or new reproduction evidence.

QA: the report answers the requested textual question, sanitizes quoted
sensitive evidence, and separates hypotheses from facts. It does not require
a new issue template of its own or create, edit or close a tracker entry.

Source: fact/interpretation separation adapted from [natural-japanese v1.5.0 writing constitution](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md).
Issue-analysis decisions and the fictional example are local applications, not upstream quotations.

### On GitHub

- **Sections.** When compliance with a template, a form or the brief is in
  scope, a section that does not apply is not a defect; a required section
  left empty for lack of evidence is a gap.
- **As a specification**, when the question asks how the body reads as one, a
  finding quotes the passage and names one of: a requirement that reads two
  ways; a check nobody outside the conversation could carry out; a claim
  stronger than the evidence beside it; a count, a list or a name that
  disagrees with another place in the body; one word used for two things, or
  two words for one. Say what a builder or a triager would do wrong because
  of it.
- **Standing written into the text** (a status line, a dated update log,
  phase numbering, "Parent: #n") is a finding when the question covers the
  body's form and no supplied template or convention asks for it: it goes
  stale, and GitHub's relations and fields already carry it.

LOCAL rules for analyzing issue text, not GitHub requirements.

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

## Agree, file and report

What comes before the text, and after it, in an engineering job.

### Gather the material

The facts come from your own reads and from what the job already holds: the
conversation, the decision log, `github_issue_read` and `github_repo_read`, a
comment thread, and what an OpenCode read run reported (you never read target
code yourself). The issue's conditions are observed and expected behavior or
the feature goal, the reproduction and environment as supplied, and sanitized
evidence. Another issue used as a style example is not evidence. A missing
fact that prevents the requested result is a gap, not permission to fill a
plausible answer, and conflicting sources go back for clarification, not a
silent reconciliation. Investigating a bug is a job of its own
(`diagnose-failure`), never part of this text step.

### Before it goes anywhere

Read the draft once as a specification, by the list under "As a
specification" in Analyze. A technical gap goes back to the OpenCode plan
session that holds the code, as its own call (a run start is behind its card,
in a turn the person started); with no plan session, to the person or the owner
of the evidence. A decision goes to the person. Fold the answers in: one
round, not a second proofreading.

### Wording from Writer

No Writer pass is required: you write the text. When you want wording for a
passage, ask Writer with `message_agent` from your Bot Chat, as
`engineer-pipeline`'s <Coordination> sets out: a message complete on its own,
with the passage, the protected content (every address, link, number, date,
identifier and code word, untouched) and what you need back; dispatch, end the
turn, resume on the wake. What returns is checked for fit with the brief and
the protected content only.

### Agree the words, by tier

Name the tier of the place the issue is written, the repository, as the
`github-tracking` technic's "Tiers" says (load it with
`skill_view(name="github-tracking")` unless its body is in the current
context), and apply its "Before writing, by tier":

- `own`: nothing beyond the card.
- `shared`: agree the exact words of the title and body before the call: write
  them to a Markdown file in the job directory and ask with `clarify`, the
  file as `MEDIA:` in its `context` and a few lines of summary in the question;
  then file exactly those words. In a turn the person did not start with you,
  where `clarify` reaches no one, return the exact proposed words instead and
  say that the person agrees them in your own chat.
- `other`: the same, and say first that it is someone else's tracker and who
  will be notified. A bug report to someone else's repository is one issue
  there, in its template: no draft on the person's board, no parent, and no fix
  unless the person asks for one.

What the body may link to, what it may say about other people and private
sources, and what of this machine it rewrites are `github-tracking`'s
"Background" and "Which links a body may carry". A secret value or a key's
location never goes in an issue, on any tier.

### File it behind its card

Acceptance is not filing. File only when the person asked for the issue to be
filed, or the approved job's tracking includes it; a request to draft or rework
the text ends with the text returned to the person. Filing is
`github_issue_create` for a new issue and
`github_issue_edit` for an existing body, one call, one card, with the agreed
words unchanged, in a turn the person started with you
(`engineer-pipeline`'s <Accounts>). In a turn another agent's `message_agent`
started, a group-chat turn, a Kanban run or a cron run, say what you would
file, with the exact content, and that the person approves it in your own
chat. The parent, sub-issues, blocked-by, kind, milestone and board fields are
the calls' own arguments (`github-tracking`), never body text. Read the issue
fresh right before `github_issue_edit`: when its text changed since the copy
you worked from, stop and take the difference to the person instead of
overwriting it, and keep the replaced text in the job directory.

An analysis ends with its findings to the person and publishes nothing: it is
decision input, never a body to file.

### Boundaries

- Repository and GitHub actions, the board and the job's tracking stay on
  their own cards.
- This workflow covers an issue body only. A pull request's title and body are
  the `github-pull-request` workflow's.
