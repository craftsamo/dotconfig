---
name: substack-article
description: >-
  Substack article: holds the inputs and rules for writing, editing or
  analyzing a post for a Substack publication, with the kernel's procedure for
  the operation, and the steps that save it as a draft behind the package's
  card; release and scheduling are separate decisions. Not Notes, X Articles,
  note, Zenn or blog articles.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, substack, article]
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

# Substack article

Your workflow for one deliverable: a post for a Substack publication, from the
brief to its saved draft. It holds Substack's rules for every operation. The
kernel's Write, Edit and Analyze procedures apply; this workflow holds the
Substack article's inputs and rules for each operation, the decisions a draft
needs, the checks the piece must pass and the steps of the save. Rich-text
editor operations and missing media stay outside the publishable body as
explicit production notes; a text draft is not an assembled or published
article. Documents, copy and production scripts remain distinct subjects.
Apply "Substack posts", the section for the current operation, "Checks" and,
for a save, "Save". The `<ReadBeforeWork>` block above holds loading and
recovery rules, not Substack article craft.

A Write job whose brief selects an approach also requires the
`article-approach` technic: load `skill_view(name="article-approach")` unless
its full body is in the current context, then the selected guide with
`skill_view(name="article-approach", file_path="references/<approach>.md")`.
If `skill_view` returns unchanged without the earlier body, recover it with
`read_file` on `${HERMES_SKILL_DIR}/../../technic/article-approach/SKILL.md`,
or the guide under its `references/`, following `next_offset`. It holds how to
write each approach (`explanation`, `tutorial`, `experience`, `comparison`);
this workflow holds what a Substack article adds.

A Write, Edit or Analyze job whose scope has media or editor-only
requirements also requires the `article-assets` technic: load
`skill_view(name="article-assets")` unless its full body is in the current
context, then the guide for the operation with
`skill_view(name="article-assets", file_path="references/<write|edit|analyze>.md")`.
If `skill_view` returns unchanged without the earlier body, recover it with
`read_file` on `${HERMES_SKILL_DIR}/../../technic/article-assets/SKILL.md`,
or the guide under its `references/`, following `next_offset`. It holds how to
keep the production notes for assets and editor work; this workflow holds what
a Substack article adds. Where this workflow's own rule differs from a
technic's generic default, this workflow wins: Substack protects its own
`substack-node` and `substack-attrs` marker comments, which are never written,
edited or moved.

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

**Save** (only when the person asks for the post as a draft on Substack)
- `title` (required) and `subtitle`: fields of their own, settled with the text.
- `publication`: which of the person's own publications; the primary one unless
  named, and which account when more than one is set up.
- `target` (required): a new draft, or a named existing draft.
- `images`: the images the post carries, each standing alone.

## Substack posts

- The source is Markdown saved as a draft with `substack_draft_create` or
  `substack_draft_update` ("Save"); nothing before the save converts it as the
  save does.
- The title and the subtitle are fields of their own, not lines of the body.
  A new draft needs a title (spaces around it dropped, not blank, at most 280
  characters) and a body (not blank, at most 200,000 characters); the
  subtitle is optional, at most 400, and a blank one leaves none, or clears it
  on an update.
- Write ordinary Markdown. A backslash at the end of a line is a line break
  inside a paragraph.
- Where Markdown's own emphasis marks cannot stand (beside Japanese brackets
  or punctuation), emphasis may be written as `<strong>`, `<em>`, `<s>`,
  `<code>`, `<sub>` or `<sup>`; they mean the same.
- Markdown with no form in a Substack document refuses the whole save before
  anything is sent: HTML that is neither a marker comment nor one of those six
  tags, an image inside a line of text, an image whose source is neither an
  `https://` address nor a local path, a link with a title, a footnote that
  nothing refers to. The refusal names them with their lines, at most 20.
- An image stands alone in its paragraph. Its source is an `https://`
  address, which is left as it is, or a local path, absolute or starting with
  `~/`, in a folder the save may read (~/Workspaces): a JPEG, PNG, GIF or WebP
  file of at most 15 MiB, at most 20 files in one save, a file named twice
  uploaded once.
- `<!-- substack-node:v1 … -->` stands where something Markdown has no word
  for is (a button, a paywall line, an embed, an empty paragraph, coloured
  text), and `<!-- substack-attrs:v1 … -->`, on the line after a block, holds
  that block's other attributes (an image's sizes, a centred paragraph). Both
  are part of the body: keep them exactly as read and where they are, never
  write, decode, edit or move one, never invent one, and drop one only where
  the brief says the person approved removing that whole block.
- `substack-tools 0.2.1` has no table rule: a pipe table is read as paragraph
  text, not as a table.

Sources: `substack-tools 0.2.1`, skill `substack-publishing` ("Arguments of
`substack_draft_create`", "Arguments of `substack_draft_update`", "Writing the
Markdown", "Changing a draft", "Local images"), skill `substack-drafts`
("Reading a draft"), `docs/conventions.md` "Drafts and Markdown", and for
tables the package's parser, `src/core/document/parser.ts`.

## Write

Write the body to "Substack posts" and deliver the title and the subtitle apart
from it. Nothing before the save converts the source as the save does, so the
report says the source was checked against that section by reading; the save is
the first conversion, and its refusal names refused constructs with their lines.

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
  releasing stay the person's.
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

An edit of a saved draft starts from its whole Markdown as `substack_draft_read`
`view` gives it, never from a read whose body was clipped: a body over 40,000
characters is cut at the end of a block, and the rest of the draft would be
lost. A changed body replaces the whole old one, so the delivered body is
complete and keeps every marker line exactly as read and where it was, apart
from a block the brief says the person approved removing; the save refuses
any other loss, change or addition of a block carried whole in a
`substack-node` marker. A title or a subtitle is delivered only when the edit
changes it.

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
  live edit, successful preview, media creation or publication; an edit
  reaches the draft on Substack only through "Save".

## Analyze

Where the question covers format, name each construct the save would refuse,
with its line, and each marker line as one to keep. An analysis of a published
post reads its text with the Substack read tools and needs none of the draft
decisions.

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
place, and "cannot verify is not a pass". These are the Substack article's own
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
  change at all is a valid result. A body keeps every marker line as read, apart
  from a block the person approved removing.
- **Substack's format.** The source follows "Substack posts": title and subtitle
  apart from the body, no construct the save refuses, every image standing
  alone. The save is the first conversion, so until then this is a check by
  reading, reported as that. A refusal names its constructs with their lines.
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
- **After a save.** The fresh `view` matches the approved source, a local image as
  the uploaded image in its place; a view clipped past 40,000 characters proves
  only what it shows, and the rest is reported as unverified.

## Save

The save is its own step, after the person approved this version of the text
(the kernel's `<Delivery>`). A request for the text alone saves nothing, and
neither an approved outline nor a file on disk is consent to save. It runs only
in a turn the person started with you. In a turn another agent's
`message_agent` started, return the text and the path of its file and say that
the person approves the save in your own chat; the asker's claims and legal
evidence are inputs you carry, never something you verify.

Before the first question about a save, load `skill_view(name="service-drafts")`
for the consent, the proof and what to do when a save is uncertain, then
`skill_view(name="substack-tools:publishing")`, which holds the arguments of
`substack_draft_create` and `substack_draft_update`, how a draft is changed and
the local images. An unreadable one stops the save: say so.

Settle with the person, and record in the job's `brief.md`:

- **Title and subtitle.** Fields of their own, settled with the text; a new
  draft needs a title.
- **Publication.** Which of the person's own publications, the primary one unless
  named, and which account when more than one is set up.
- **Images.** Which images the post carries, each standing alone: a local file
  under ~/Workspaces or an `https://` address. A local image makes the save ask
  every time, and approving it is part of the save's consent.
- **Target.** A new draft, or a named existing draft that a read shows is neither
  published nor scheduled (those are out of scope). An update starts from the
  draft's whole Markdown as read with `substack_draft_read` `view`, names the
  `revision` it read and gives only what changes. A body the read clipped stays
  the person's in Substack's editor, though its title or subtitle alone can still
  change. A marked block goes only when the person approves removing it.
- **Audience and release.** A new draft gets the default audience, everyone, as
  the save's card shows, and an update leaves the audience as it is: this job
  never sets it. Who can read the post, publishing, scheduling and email are the
  person's decisions, each on its own card through the same package skill, never
  a consequence of the save.

Then:

1. Show the exact title, subtitle, the whole body (as an attached file where it
   runs past a phone screen), the images, the publication and the target in your
   final reply, and ask below them for the save of this version.
2. On their yes, call `substack_draft_create` or `substack_draft_update` as the
   package skill says; its card is the person's consent to this write. A denial or
   a timeout on the card means nothing was saved.
3. A refused construct, named with its line, is a markup-only fix when the words,
   URLs and qualifications stay (the person sees the changed text before the
   save) and an edit of the piece when they do not. A stale revision means
   reading the draft again and asking anew; any other failure follows the
   package skill's own rules.
4. Read the draft back with `substack_draft_read` `view`, compare title, subtitle,
   body, images and their order with the approved version, and confirm it is
   unpublished. Report `draft-created`, `draft-updated`, `save-uncertain` or
   `blocked` with the draft id. After an interrupted or timed-out save, read for
   the known draft first; never create a second draft to recover, and never
   save again blindly.

Releasing it now, scheduling it and posting a Note are separate decisions, each
with its own card through `skill_view(name="substack-tools:publishing")` (the
Note's through the kernel's route to `substack-tools:notes`), with the time and
whether subscribers are emailed the person's call. A saved draft is not a
published post.
