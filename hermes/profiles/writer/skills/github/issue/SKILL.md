---
name: github-issue
description: >-
  GitHub issue: holds the inputs and rules for writing, editing or analyzing an
  issue's title and body, with the kernel's procedure for the operation. Not
  pull request text, a tracker's fields or another tracker's issues.
version: 2.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, github, issue]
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

# GitHub issue

Writer's workflow for one deliverable: the title and body of a GitHub issue.
It holds the issue's rules for every operation. The kernel's Write, Edit and
Analyze procedures apply; this workflow holds the issue's inputs and rules for
each operation.
Apply "GitHub issues" and the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not
issue craft.

Every GitHub issue job also requires the `github-markdown` technic: load
`skill_view(name="github-markdown")` unless its full body is in the current
context. If `skill_view` returns unchanged without the earlier body, recover
it with `read_file` on
`${HERMES_SKILL_DIR}/../../technic/github-markdown/SKILL.md`, following
`next_offset`. It holds the forms GitHub renders and how to use, keep and
read them; this workflow holds what an issue adds.

## Inputs

What an issue adds to the kernel's common inputs, per operation. The format is
this workflow, so it is not an input. Required inputs are marked.

**Write**

- `purpose` (required): what the issue should help its reader understand,
  decide or do.
- `reader` (required): the intended readers and their relevant prior knowledge.
- `scope`: the covered tasks, versions, periods or issues, and exclusions.
- `template`: the repository's issue template or form and its conventions; it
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
The report allows inspection of the known path without pretending that Writer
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
statement has support, and uncertainty is retained. Return the edited text;
do not modify a tracker, add invented closing links or run reproduction steps.

Source: fact/interpretation separation adapted from [natural-japanese v1.5.0 writing constitution](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md).
Issue-edit boundaries and the fictional example are local applications, not upstream quotations.

### On GitHub

- **Protected unless the request names the change.** The `github-markdown`
  forms; every link, address, number, date, hash, version and identifier;
  code words and anything in backticks or in a fenced block; headings, whose
  names are the repository's or the requester's.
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
- **Changes.** Report each change as before and after, so the requester can
  compare protected content. The revised text is delivered as the kernel says.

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
