---
name: zenn-article
description: >-
  Zenn article: holds the inputs and rules for writing, editing or analyzing
  one, with the kernel's procedure for the operation, and the steps that save
  it as an unpublished personal Article in the person's browser after their
  exact consent; the person publishes. Not X Articles, note, Substack or blog
  articles.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, zenn, article]
---

<ReadBeforeWork>

When executing this workflow, require the full `writer-pipeline` kernel, this
workflow and every technic it names, where its condition below applies, in the
current context. Load a missing kernel with
`skill_view(name="writer-pipeline")`; a past load or summary is not its body.
Re-evaluate the operation and the selected workflow on each turn and
before a scope-changing action. Reuse bodies still present; reading does not
restart a released unit, expand a grant or replace protected text.
If `skill_view` returns unchanged without the earlier body, use `read_file` on
`${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for the kernel, or the
canonical document under this workflow for its own instructions. Follow
`next_offset` to complete a truncated read; never evade dedup with alternate
paths or artificial ranges. If a required body remains unavailable, stop the
affected action and report it.

</ReadBeforeWork>

# Zenn article

Your workflow for one deliverable: an article on Zenn, from the brief to its
saved draft. It holds Zenn's rules for every operation. The kernel's Write,
Edit and Analyze procedures apply; this workflow holds the Zenn article's
inputs and rules for each operation, the decisions a Zenn draft needs, the
checks the piece must pass and the steps of the save. Rich-text editor
operations and missing media stay outside the publishable body as explicit
production notes; a text draft is not an assembled or published article.
Documents, copy and production scripts remain distinct subjects.
Apply "Zenn articles", the section for the current operation, "Checks" and, for
a save, "Save". The `<ReadBeforeWork>` block above holds loading and recovery
rules, not Zenn article craft.

A Write job whose brief selects an approach also requires the
`article-approach` technic: load `skill_view(name="article-approach")` unless
its full body is in the current context, then the selected guide with
`skill_view(name="article-approach", file_path="references/<approach>.md")`.
If `skill_view` returns unchanged without the earlier body, recover it with
`read_file` on `${HERMES_SKILL_DIR}/../../technic/article-approach/SKILL.md`,
or the guide under its `references/`, following `next_offset`. It holds how to
write each approach (`explanation`, `tutorial`, `experience`, `comparison`);
this workflow holds what a Zenn article adds.

A Write, Edit or Analyze job whose scope has media or editor-only
requirements also requires the `article-assets` technic: load
`skill_view(name="article-assets")` unless its full body is in the current
context, then the guide for the operation with
`skill_view(name="article-assets", file_path="references/<write|edit|analyze>.md")`.
If `skill_view` returns unchanged without the earlier body, recover it with
`read_file` on `${HERMES_SKILL_DIR}/../../technic/article-assets/SKILL.md`,
or the guide under its `references/`, following `next_offset`. It holds how to
keep the production notes for assets and editor work; this workflow holds what
a Zenn article adds. Where this workflow's own rule differs from a technic's
generic default, this workflow wins: Zenn keeps the source apart from a
preview, so a source check never stands for a rendered page.

## Inputs

These add to the kernel's common inputs; "(required)" marks a required one.

**Write**
- `topic` (required): the subject and scope of the article.
- `reader` (required): the intended reader and relevant prior knowledge.
- `purpose` (required): what the reader should understand or be able to do.
- `approach`: `explanation`, `tutorial`, `experience` or `comparison`; choose
  from the brief, or a described approach is equally valid.
- `approved_outline`: approved outline/version for a piece unit; a path alone
  is not approval.
- `assets`: asset IDs, kinds, supplied paths/URLs, known descriptions and
  intended placement.
- `asset_policy`: `supplied-only` (default) or `plan-missing`; plan-missing
  allows explicit insertion requirements, not asset generation.
- `length`: a target or hard bound with units; no universal platform limit is
  assumed.

**Edit**
- `changes`: name the affected sections.
- `scope`: also `proofread`, only when proofreading is actually requested;
  the default is `wording`, and broader changes require explicit
  authorization.
- `approved_outline`: approved outline/version; a path alone is not approval.
- `production_notes`: existing asset/editor notes or their path; required
  when unresolved markers need interpretation.
- `assets`: supplied replacement assets and approved descriptions, not
  permission to generate.
- `must_keep`: protected claims, caveats, quotations, code, links and asset
  IDs.

**Analyze**
- `focus`: one or more of proofreading, reasoning, evidence, structure, voice,
  audience fit or markup.
- `production_notes`: existing insertion/editor requirements and their
  unresolved states.
- `assets`: actual media or attributed descriptions, with IDs and provenance.

**Save** (only when the person asks for the article as a draft on Zenn)
- `title` (required): settled with the text.
- `type_and_topics`: settled with the person, never invented.
- `images`: each image's file with its alt text and, where wanted, a caption
  kept apart from it.
- `target` (required): a new draft, or a named existing draft.

## Zenn articles

Official reference:
- https://zenn.dev/zenn/articles/markdown-guide

## Write

Input is Markdown source. Documentary check: 2026-09-08, against the official
guide below; no editor preview or publishing test was performed.

| Expression | Source handling |
| --- | --- |
| Headings, ordered/unordered lists, quotes | Standard Markdown forms |
| Bold, italic, links | Markdown emphasis and `[label](https://…)` |
| Code | Fenced code; language/filename annotations only in the documented format |
| Tables | Markdown tables; preserve data and explanatory qualifications |
| Images | Markdown image with actual source and descriptive alt text |
| Captions | Follow the guide's caption convention; keep distinct from alt text |
| Embeds/cards | Only documented URL/service forms; unknown services remain unverified |
| Arbitrary HTML | Not assumed supported; use documented syntax or another representation |
| HTML comments | Even where supported, never use them to conceal unresolved production work |

Explain the technical setting and relevant versions before relying on them.
Separate runnable project-specific examples, illustrative snippets and
actual observed output. Do not invent successful command output or require
Zenn CLI frontmatter when the delivery is an editor-bound article. Repository
metadata follows the supplied publishing workflow, which Writer does not run.

Prefer a small explanatory example to unexplained code volume. Keep warnings
near the operation they constrain. Verify currently needed custom syntax
against the guide; no memorized character or image cap is a platform guarantee.

Source: the official reference in "Zenn articles".

### Connect Code to the Claim

If a paragraph depends on code, establish the relevant technical context
and explain exactly which expression supports which claim. Introduce an
unfamiliar operation through what it does, then name it. Keep environment
conditions beside the result they qualify, not in a distant closing note.
Do not expand a small example into an undocumented project setup.

Locally authored example (illustrative Python, not an executed run):
For `names = ["Ada", "Bo"]` and `len(names)`, explain: "Here `len(names)`
counts the two list entries. It does not measure the characters in each name."
Reason: the prose points to the exact expression and bounds its meaning.
An accompanying "this speeds up processing" would need separate evidence;
neither a correct snippet nor its code fence demonstrates performance.
When describing supplied output, attribute the run and its actual environment.

Retain: valid supplied Markdown, a useful table, and an already clear code
fence. Do not flatten them for an abstract preference for prose or add CLI
frontmatter to simulate technical completeness. A known term need not receive
a beginner definition when the brief establishes an expert audience.
Explain a tricky branch more fully than a familiar assignment.

QA evidence: pair each technical claim with the relevant snippet, source or
attributed output. Identify unsupported conclusions separately from syntax
issues; check whether shortened prose still carries version and input limits.
Quote an ambiguous referent such as "this" and name the competing code objects.
Source-level checks do not certify execution or a rendered Zenn page.

Local adaptation of [natural-japanese v1.5.0 readability principles](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/readability-principles.md)
(nearby referents, reader knowledge) and [genre notes](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md)
(technical precision); Zenn decisions and the example are local, not upstream platform advice.

Article write rules:
- Write the article so the title/opening promise is supported by the body.
  Choose the explanation order for the actual topic; do not require every
  article to start with a conclusion or end with a CTA. Distinguish source
  facts, interpretation and unknowns. Tutorials use supplied/verified
  behavior; writing code snippets does not prove they were executed.
- Assets: keep supplied media, source evidence and style examples distinct.
  Missing assets under `supplied-only` (the default) require a decision;
  `plan-missing` permits an explicitly incomplete draft with insertion
  requirements. Never generate, capture or upload media.
- For rich-text destinations, distinguish the readable source draft from
  required editor operations. Do not claim a Markdown source file was
  imported, previewed or published. Adding the editor-only blocks and
  publishing stay the person's.
- Check: the purpose, title promise and explanation against the supplied
  sources. Do not judge an outline as a completed manuscript.
- Check: quotations, numerical claims, examples and personal experiences
  retain their actual evidential status. A sample execution is not a verified
  run. Adjacent facts do not establish an action/result guarantee: do not add
  "even after changing X" or invent the comparison baseline of "unchanged".
- Check: used syntax against the destination's capability notes. Unsupported
  or unverified formatting needs a named alternative or editor step, not a
  claim of successful rendering. Hard limits need an actual reliable
  measurement and method, otherwise remain unverified.
- Check: every insertion marker resolves to a uniquely identified production
  note. Missing assets, unfinished embeds or required editor work remain
  visible dependencies. Text completion is not publication readiness. Never
  hide notes in HTML comments or silently discard unresolved requirements.
- Report: the destination and approach; if present, the same-stem
  production-notes path and unresolved IDs. State text complete, needs-assets,
  needs-editor or the actual blocker as appropriate; these are artifact
  states, not a verdict on publication. Claim no publication, working embed,
  live preview or asset-generation result.

## Edit

Preserve existing fenced code, link destinations, image sources and article
metadata unless the requested change includes them. A prose edit does not
authorize changing code behavior or adding fabricated execution output.

Zenn accepts Markdown, including tables and documented extensions. Verify
any extension actually needed against the guide rather than assuming generic
HTML support. Moving a heading can invalidate internal links; check their
meaning and known anchors without claiming a rendered preview.

If the source is repository-managed, preserve its supplied frontmatter and
file conventions. If it is editor-bound, do not add an unrequested CLI layout.
Unresolved image/table/embed IDs remain production dependencies.

Documentary source (checked 2026-09-08; no preview test): the official
reference in "Zenn articles".

### Clarify the Code's Meaning

If authorized prose edits cover an explanation with an ambiguous code
reference, name the exact expression and what it does under the supplied
technical conditions. Keep code behavior, language/version qualifiers and
claim strength unchanged. A mismatch between a claim and protected code
is a finding to resolve, not permission to repair either by inference.

Locally authored example (wording scope, supplied `len(names)` expression):
Before: "This counts them."
After: "`len(names)` counts the list entries."
Reason: if the surrounding source already establishes that `names` is a
list, the sentence gives "this" and "them" exact referents without changing
the snippet. It does not establish an executed result or improved performance.
If the source does not establish the type, flag the missing context instead
of adding "list". Do not apply this stylistic clarification in proofread scope.

Retain: valid supplied Markdown, code fences, documented callouts, tables
and technical repetition that keeps names stable. Do not normalize code,
URLs, identifiers or quotations without item-specific permission, even when
the surrounding wording changes. A no-op preserves source bytes and layout.
An expert passage need not acquire beginner definitions during polishing.

QA evidence: compare before/after prose with the exact code object and its
source explanation. Check that technical context and the code/claim relationship
survive shortening; quote conflicts separately from optional style suggestions.
Verify protected spans unchanged, and distinguish a source check from an
unperformed run or Zenn preview. Clearer prose cannot supply missing evidence.

Local adaptation of [natural-japanese v1.5.0 readability principles](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/readability-principles.md)
(referent proximity) and [revision guide](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md)
(selective changes); Zenn preservation rules and the example are local adaptations.

Article edit rules:
- Select the edit scope from the request: proofreading, typo-only or similar
  names `proofread`; polishing wording without changing structure is
  `wording` (the default); reorganizing sections is `structure`; a broad
  rewrite is `rewrite`. An explicit `scope` that conflicts with the request
  text (for example `scope: wording` beside "just fix the typos") is a
  question to the person, not a silent pick. A findings-only request ("what's wrong
  with this") is an analysis, not an edit. Wording edits do not reopen an
  approved structure. A bounded proofreading or wording pass on an existing
  article needs no new outline, tone or reader research.
- For `proofread` scope, limit changes to minimal, clearly identifiable
  errors: typos, duplicated or missing characters, unambiguous grammar,
  punctuation or bracket-matching mistakes, and inconsistencies against an
  agreed house notation. Preserve the author's voice, meaning, order and
  intentional stylistic variation; `writing-tools:japanese-writing` has no
  house style and checks the document's own consistency and the configured
  spacing, which is not permission to restyle the original. Quotations, code,
  URLs, identifiers, asset markers and any `must_keep` content stay unchanged
  absent explicit, item-specific authorization; a blanket normalization
  request is not such authorization. Line breaks, blank lines, indentation
  and a trailing newline are the source's existing form, not errors to tidy.
  An unfamiliar proper noun, a suspicious number or a fact inconsistent with
  the rest of the source is flagged, not silently corrected by inference.
- For `proofread` scope, `writing_text_read` `method: "inspect"` may be
  called on the exact source text, never a `read_file`-wrapped copy,
  restricted to the `notation`, `readability` and `terms` checks; a candidate
  only becomes an applied change when it also meets the minimal, in-scope
  correction bar above, and an unconfirmed or merely stylistic candidate is
  left untouched rather than auto-rewritten. Finding nothing in scope is a
  valid no-op. A `not_run`, `cut`, refused or errored result leaves those
  checks unverified; keep reading the source directly for the rest and never
  report a complete machine check.
- For Japanese technical/explanatory articles, read
  `writing-tools:japanese-writing`'s `references/inspection.md` before
  interpreting `writing_text_read`. Outside `proofread`, select the
  expression/notation/readability/outline/terms checks and `compare` relevant
  to the authorized edit.
- Preserve stable IDs in `[[image:id]]`, `[[embed:id]]` and `[[table:id]]`
  and their source/placement requirements. Do not invent URLs, discard an
  unresolved marker, or claim missing media is now available. If a placement
  changes, update the corresponding note and report the mapping. Missing
  notes needed to interpret a marker are a blocker for that change. Inspect
  notes only to the extent the actual scope touches them: an unrelated marker
  with unavailable notes is reported, not a blocker for an unrelated typo
  fix, and notes are never fabricated or altered to manufacture resolution.
- Compare changes with the original, then re-read the article in context.
  Check section references, code/text boundaries and whether the title still
  matches the body. A substantial new purpose or stance needs a new decision,
  not a broad rewrite disguised as polishing.
- Save changed production notes beside the revised article as
  `<draft-stem>.production.md`. Finding no qualifying errors is a legitimate
  no-op: when a new output path was requested, copy the source to it exactly,
  including its existing line breaks and trailing newline, leave the original
  untouched, and report that no changes were made. Compare the delivered file
  with the source before calling it unchanged; never report an identical copy
  you did not verify, and a retyped article is not a copy.
- Check: used syntax matches known destination capabilities; rich-text
  editor work and a successful source edit are distinct. Current rendering
  and hard limits remain unverified without actual supporting evidence.
- Check: marker IDs and production-note records still agree. Required assets
  or editor actions remain needs-assets / needs-editor until the asset exists
  or the person has done the editor step; the text edit does not complete them.
- Check: a bounded proofread or wording pass does not add new fact-checking,
  source research or unrelated editor evidence as completion requirements.
  Explicitly requested factual checks still need evidence; a recorded
  uncertainty documents a limit and does not certify facts, rendering or
  publication.
- Check: confirmed corrections, uncertain issues and optional style
  suggestions stay in three distinct groups; do not fold an unsolicited style
  suggestion into an applied change.
- Check: a no-op (no qualifying errors found within the authorized scope) is a
  valid outcome, not a failure to report; the delivered text and any new-path
  output remain byte-identical to the source, layout included, and the report
  names the checked scope and the empty result.
- Check: unrequested layout changes count as edits: reflowed paragraphs, added
  or removed blank lines and a dropped trailing newline all fail a correction
  scope even when the wording is untouched.
- Report: the changed sections and any asset-ID or note changes. For
  `proofread` scope, include a short before/after and reason for corrections
  in this reply report; group repeated corrections rather than duplicating the
  whole article. This is not a new mandatory sidecar file. Do not imply a
  live edit, successful preview, media creation or publication; an edit reaches
  the draft on Zenn only through "Save".

## Analyze

Separate technical reasoning from Markdown syntax and verified execution. An
analysis of a published Zenn article reads it as a public page through the web
tools, as `zenn-dev` says, and needs none of the draft decisions.
Check whether stated prerequisites, versions, snippets and reported results
support the requested conclusion. Do not run code merely because it appears
in the article, or infer that a fenced example was tested.

The official guide documents Markdown and Zenn extensions. Compare syntax
against that guide where relevant; a syntactically plausible source is not
an observed preview. Missing images or an unresolved embed remain outside
visual assessment even if the surrounding explanation is clear.
Documented source forms include headings, lists, bold/italic, links, fenced
code, tables, quotes, images and supported-service embeds. Arbitrary HTML
is not assumed; a documented syntax feature is not an executed preview.

Documentary source (checked 2026-09-08): the official reference in
"Zenn articles".

### Test the Explanation Against Its Snippet

If the requested analysis concerns a technical claim, identify the exact
code expression, input and version context it depends on. Assess what the
source shows separately from what it claims was run. Undefined terms or
ambiguous referents matter when they prevent this reader from following the
code/claim relationship, not because technical writing must avoid jargon.

Locally authored example (hypothetical Python excerpt, no execution):
Quote: "`len(names)` counts the letters in each name." The supplied snippet
defines `names = ["Ada", "Bo"]`.
Finding: the expression counts list entries rather than characters within
each entry. Reader impact: someone following the explanation would choose
the wrong operation for per-name lengths. Cite both the expression and the
claim; report the mismatch without editing code or providing a replacement
article. This semantic reading is not a measured run or performance result.

Retain: valid supplied Markdown, accurate technical repetition and a fence
that already has enough explanation for its stated expert audience. Do not
recommend replacing all tables or callouts with prose. If a snippet merely
illustrates an idea and is labeled accordingly, lack of run output is not
automatically a defect unless the article promises reproducible execution.

QA evidence: quote each disputed claim with its relevant code and technical
conditions, state the reasoning and reader impact, and name unknown runtime
facts. Distinguish a definite mismatch from uncertain library behavior that
needs documentation. Leave source and production notes unchanged; source
syntax, semantic reasoning and an unperformed Zenn preview remain separate.

Local adaptation of [natural-japanese v1.5.0 readability principles](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/readability-principles.md)
(clear referents, fact versus inference) and [genre notes](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md)
(technical precision); Zenn analysis choices and the example are local adaptations.

Article analyze rules:
- For an outline-only source, the `outline` check of `writing_text_read` may
  help if useful; a completed-prose full-text run is never required.
- Distinguish the argument's structure, evidence and stated uncertainty.
  Describe voice without inventing author identity, experience or intent. If
  asked only for a description, do not manufacture defects or rankings.
- When the question or `focus` requests proofreading (typos, grammar,
  punctuation, notation consistency), report each finding with its quote or
  location, the reason it is flagged and a suggested correction where
  warranted. Distinguish a definite error from an uncertain issue or an
  optional style suggestion; do not merge them into one list.
  `writing_text_read` may be called on the exact source text, never a
  `read_file`-wrapped copy, to substantiate a finding under review — it never
  rewrites the target. Report each such finding as an observation (the tool's
  quoted candidate and location) distinct from your interpreted defect and
  its explained impact; a `not_run`, `cut`, refused or errored result leaves
  those checks unverified rather than a completed check. This report never
  edits the source and delivers no replacement article; a match verified only
  against supplied material is reported as checked against that material, not
  as independently verified fact, and no finding is fabricated to fill out
  the requested depth.
- Inspect production notes only to the requested extent. An unresolved
  insertion marker shows planned content, not an image that can be analyzed.
  A source file does not prove successful rendering or working embeds.
  Attribute supplied descriptions and report unavailable evidence.
- For Japanese technical/explanatory articles, read
  `writing-tools:japanese-writing`'s `references/inspection.md` and use the
  `writing_text_read` checks relevant to the requested question (such as
  `outline`, `readability` or `expression`), not only proofreading.
- Do not access live analytics or execute code from the article.
- Check: markup intent, documented platform support and actual rendering are
  separate. An unseen image, untested embed or unspecified CMS cannot pass a
  visual/platform check by resemblance or a file extension.
- Check: original text and production notes are unchanged.
- Report: preserve missing-source and rendering limits. Do not pretend to
  have inspected absent media.

## Checks

The kernel's `<QualityAssurance>` holds the common floor: read the piece whole,
purpose and fidelity, the source trace, a named voice, defects named at their
place, and "cannot verify is not a pass". These are the Zenn article's own
must-pass items. Report each with its evidence; none is scored.

- **Article.** The title's promise is carried by the body: quote the title's key
  claim beside the passage that supports it. A title that outruns its evidence
  fails fidelity: "This method always makes responses faster" over "Response
  times fell in our two-week trial", where "Response times fell in our two-week
  trial" keeps it. An essay may reveal its conclusion late when that is the
  agreed experience; a delayed conclusion is no defect, and not every heading
  must be a claim.
- **Approach.** Look for the defect of the approach used and name it at its
  place: an explanation that rests on an undefined concept, or an example that
  contradicts the mechanism; a tutorial whose prerequisite or consequential
  warning comes after the action it governs; an experience with an emotion,
  event or lesson invented as the person's; a comparison whose winner rests on
  different workloads or unsupported criteria.
- **Edit.** Compare the original with the named changes and the scope. A polished
  rewrite that alters protected meaning fails however well it reads; a
  `proofread` result changes only the authorized minimal corrections, and no
  change at all is a valid result. Protected code, links, image sources and
  metadata stay as they were unless the scope includes them.
- **Code and claim.** The source's Markdown syntax, the code-to-claim reasoning
  and anything actually run are reported apart: a fenced example is not a test,
  and no run output is invented. Zenn's Markdown is not note's, X's or
  Substack's editor features: the syntax follows the official guide, and an
  untested embed stays unverified.
- **Assets and notes.** Every insertion ID maps to a supplied file or an
  explicit missing status, and reader copy and production notes stay apart. A
  missing asset is never called complete and a marker is never removed to hide
  it. A text draft passes for the text-only scope alone and is not called
  publication-ready while assets or editor work remain.
- **Analysis.** The report answers the question, anchors each substantive finding
  to a quote or location and keeps observation, interpretation and unknowns
  apart. A description need not invent defects, and a deliberate narrative
  opening is not wrong merely because it is not conclusion-first. A finding with
  no location or no stated impact is a defect of the report.
- **After a save.** A source-level check certifies neither execution nor a
  rendered Zenn page: the draft's rendered page is seen only in `zenn-dev`'s
  proof after the save, and what it did not show is reported as unverified.

## Save

The save is its own step, after the person approved this version of the text
(the kernel's `<Delivery>`). A request for the text alone saves nothing, and
neither an approved outline nor a file on disk is consent to save. Zenn has no
tool and no card: a draft is saved in your own browser, only in a turn the
person started with you and only after their exact consent in that chat, which
`zenn-dev` and `service-drafts` describe. In a turn another agent's
`message_agent` started, return the text and the path of its file and say that
the person approves the save in your own chat; the asker's claims and legal
evidence are inputs you carry, never something you verify.

Before the first question about a save, load `skill_view(name="service-drafts")`
and `skill_view(name="zenn-dev")`. An unreadable one stops the save: say so.

Settle with the person, and record in the job's `brief.md`:

- **Kind.** A personal Article for the browser editor, so no Zenn CLI frontmatter
  is added (a repository-managed source keeps its own). This route never saves a
  Scrap, a Book or GitHub-synchronized content. No Publication: an article
  affiliated with one can notify its members even unpublished, so it is the
  person's separate decision.
- **Type and topics.** Settled with the person, never invented, and no expertise
  or tags added to reach more readers.
- **Images.** Which images the article carries, each with its alt text and, where
  wanted, a caption kept apart from it; an update keeps the images and supported
  embeds the draft already holds, unless the agreed change covers them. Approving
  them is part of the save's consent. A required asset or construct the editor
  does not support goes back to the person, never silently removed.
- **Target.** A new draft, or a named existing draft. An update starts from that
  draft's current Markdown, given by the person or read without opening the
  editor; without it the update waits, and your edit starts from that text.

Then show the exact Markdown (as a file in the question's `context` where it runs
past a phone screen), the images, your browser's account, the target and the
title, and ask with `clarify` for the save of this version. The route's own steps
follow: the last confirmation right before the editor opens, the save, the reload
and the comparison with the approved version. Where Writer's browser is not set
up yet (no identity, or the editor is not signed in), stop and tell the person
that it is not; never use another agent's browser or type credentials.

Nothing is published: the person publishes in the browser, and a saved draft is
not a published article.
