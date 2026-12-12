---
name: substack-article
description: >-
  Substack article: holds the inputs and rules for writing, editing or
  analyzing a post for a Substack publication, with the kernel's procedure for
  the operation. Not Notes, X Articles, note, Zenn or blog articles.
version: 2.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, substack, article]
---

<ReadBeforeWork>

When executing this workflow as Writer, require the full `writer-pipeline`
kernel, this workflow and every technic it names, where its condition below
applies, in the current context. Load a missing kernel with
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
A Client reading this workflow for briefing does not execute
this procedure or inherit Writer's role.

</ReadBeforeWork>

# Substack article

Writer's workflow for one deliverable: a post for a Substack publication. It
holds Substack's rules for every operation. The kernel's Write, Edit and
Analyze procedures apply; this workflow holds the Substack article's inputs
and rules for each operation. Rich-text editor operations and missing media
stay outside the publishable body as explicit production notes; a text draft
is not an assembled or published article. Documents, copy and production
scripts remain distinct subjects.
Apply "Substack posts" and the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not
Substack article craft.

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

## Substack posts

- The source is Markdown the requester saves as a draft through its own tools;
  Writer has no Substack tool and cannot run the save's conversion.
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
  `~/`, in a folder the requester's save may read: a JPEG, PNG, GIF or WebP
  file of at most 15 MiB, at most 20 files in one save, a file named twice
  uploaded once.
- `<!-- substack-node:v1 … -->` stands where something Markdown has no word
  for is (a button, a paywall line, an embed, an empty paragraph, coloured
  text), and `<!-- substack-attrs:v1 … -->`, on the line after a block, holds
  that block's other attributes (an image's sizes, a centred paragraph). Both
  are part of the body: keep them exactly as read and where they are, never
  write, decode, edit or move one, never invent one, and drop one only where
  the brief says the person approved removing that whole block.
- `substack-tools 0.2.0` has no table rule: a pipe table is read as paragraph
  text, not as a table.

Sources: `substack-tools 0.2.0`, skill `substack-publishing` ("Arguments of
`substack_draft_create`", "Arguments of `substack_draft_update`", "Writing the
Markdown", "Changing a draft", "Local images"), skill `substack-drafts`
("Reading a draft"), `docs/conventions.md` "Drafts and Markdown", and for
tables the package's parser, `src/core/document/parser.ts`.

## Write

Write the body to "Substack posts" and deliver the title and the subtitle apart
from it. Nothing in Writer's run converts the source as the save does, so the
report says the source was checked against that section by reading; the
requester's save is the first conversion, and its refusal names refused
constructs with their lines.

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
  imported, previewed or published. Approval and assembly stay with the
  requester/producer.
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
  states, not independent acceptance. Claim no publication, working embed,
  live preview or asset-generation result.

## Edit

An edit of a saved draft starts from its whole Markdown as the requester read
it from Substack, never from a read whose body was clipped: a body over 40,000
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
  `Q<n>:` question, not a silent pick. A findings-only request ("what's wrong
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
  or editor actions remain needs-assets / needs-editor until completed by the
  responsible producer; the text edit does not complete them.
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
  live edit, successful preview, media creation or publication.

## Analyze

Where the question covers format, name each construct the save would refuse,
with its line, and each marker line as one to keep.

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
