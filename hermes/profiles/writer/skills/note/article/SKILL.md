---
name: note-article
description: >-
  note article: holds the inputs and rules for writing, editing or analyzing
  one, with the kernel's procedure for the operation. Not X Articles, Zenn,
  Substack or blog articles.
version: 2.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, note, article]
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

# note article

Writer's workflow for one deliverable: an article on note. It holds note's
rules for every operation. The kernel's Write, Edit and Analyze procedures
apply; this workflow holds the note article's inputs and rules for each
operation. Rich-text editor operations and missing media stay outside the
publishable body as explicit production notes; a text draft is not an
assembled or published article. Documents, copy and production scripts remain
distinct subjects.
Apply "note articles" and the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not
note article craft.

A Write job whose brief selects an approach also requires the
`article-approach` technic: load `skill_view(name="article-approach")` unless
its full body is in the current context, then the selected guide with
`skill_view(name="article-approach", file_path="references/<approach>.md")`.
If `skill_view` returns unchanged without the earlier body, recover it with
`read_file` on `${HERMES_SKILL_DIR}/../../technic/article-approach/SKILL.md`,
or the guide under its `references/`, following `next_offset`. It holds how to
write each approach (`explanation`, `tutorial`, `experience`, `comparison`);
this workflow holds what a note article adds.

A Write, Edit or Analyze job whose scope has media or editor-only
requirements also requires the `article-assets` technic: load
`skill_view(name="article-assets")` unless its full body is in the current
context, then the guide for the operation with
`skill_view(name="article-assets", file_path="references/<write|edit|analyze>.md")`.
If `skill_view` returns unchanged without the earlier body, recover it with
`read_file` on `${HERMES_SKILL_DIR}/../../technic/article-assets/SKILL.md`,
or the guide under its `references/`, following `next_offset`. It holds how to
keep the production notes for assets and editor work; this workflow holds what
a note article adds. Where this workflow's own rule differs from a technic's
generic default, this workflow wins: note refuses unresolved insertion
markers, so a draft that carries one stays needs-assets and fails the check.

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

## note articles

Official references:
- https://www.help-note.com/hc/ja/articles/360012426133
- https://www.help-note.com/hc/ja/articles/4410617032217

## Write

A note draft is saved from Markdown in the `note` tool's dialect, so the
source draft is written in it; the requester saves it, never Writer. The
tool's description lists the dialect, and its `check` action (`path` = the
draft file, or `body`) says whether a save would accept the format, without
contacting note or the user's account.

The title is not part of the body: name it separately (the requester passes
it as `title`). The body starts at its first `##` heading or paragraph, never
a `#` title line.

| Expression | Source handling |
| --- | --- |
| Headings | `##` and `###` only; a deeper level becomes `###` or bold text |
| Lists | Flat only; a nested point becomes its own item or a sentence |
| Images | A line of its own, `![caption](/absolute/path "alt text")`, from a supplied local file under ~/Workspaces; never a web address |
| Italic, inline code, HTML, footnotes | No note form: saved as typed. Use bold, plain words or a code block |
| Tables | No note form, and a table row is refused: a list, or a separate image-of-table asset job |
| Embeds, files, sounds, a paid line | The user adds them in the browser after the save: record them as editor operations |

Write image paths in full: a relative path is read from ~/Workspaces, not
from the draft's folder. Unresolved `[[image:id]]`, `[[embed:id]]` and
`[[table:id]]` markers keep the draft needs-assets and are refused by a save;
`check` lists them under `markers`. Never drop one to make the check pass.

Follow the requested voice rather than a stereotype of the platform. An
experience-led article requires real supplied experiences. Do not add a
personal anecdote, emotional confession or subscription appeal by default.

Sources: the official references in "note articles".

### Give the Story Appropriate Space

If the brief asks for an experience-led piece, let a supplied turning point
carry more detail than routine transitions. If it asks for an explanation,
make the reader's question easy to locate instead. The requested voice and
reader govern section pacing; note itself does not require intimacy.
Keep epistemic strength intact when making an opening or heading more direct.

Locally authored example (illustrative supplied-account scenario):
Account: "I moved the desk near the window. I felt less distracted that day.
I do not know whether the move helped."
Draft: "I moved the desk near the window. That day I felt less distracted,
though I do not know whether moving the desk made the difference."
Reason: the event and the participant's observation stay connected without
turning one day into proof. "A new desk position restored my focus" would
invent both certainty and a stronger personal story.

Retain: an intentional pause, modest heading or unresolved ending that fits
the supplied voice. Do not force a conclusion-first opening, confession or
equal paragraph lengths. An independent list can remain a list rather than
being expanded into a narrative the source does not contain.
This is a source draft; story polish does not show how the saved page reads.

QA evidence: quote the event, the attributed interpretation and the limiting
phrase, then check the title and section headings for a stronger assertion.
Explain why the longest section deserves that space for the stated reader.
Run `check` on the delivered file and report its result: `ready` with no
`markers`, or each error and marker with its line, and each `as_typed` item
either kept on purpose or rewritten in a note form. Without the `note` tool
in this run, say the format check was not run. Report needed editor
operations separately from reader-visible prose; a passed check is a format
verdict, not a page-render one.

Local adaptation of [natural-japanese v1.5.0 genre notes](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md)
(essay latitude) and [revision guide](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md)
(selective depth, preserved author stance); note pacing and the example are locally authored.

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

A note draft's source is Markdown in the `note` tool's dialect (`##`/`###`
headings, flat lists, quotes, code blocks, bold, strike, links, alignment
arrows, images on their own line; the tool's description lists it). A draft
read from note marks embeds, files and sounds as `[label](note-block:…)`
lines: keep each where it is, since removing the line removes the block.
Keep its image lines with `https://assets.st-note.com/…` addresses as they
are too: an update keeps such an image only where the draft already has it.
Preserve existing editor intent when revising a source draft: link targets,
quote/code boundaries, headings, captions and alt text are distinct content,
not decorative punctuation to strip indiscriminately.

Italic, inline code, HTML and footnotes have no note form and are saved as
typed; tables, HTML comments and unresolved insertion markers are refused by
a save. Do not introduce any of them. One already in the source stays unless
the scope covers it, and is reported: an existing table needs the requester's
choice of a list or an image, not a silent conversion. Do not remove
meaningful emphasis or a data table merely to make the source look cleaner.

A request for a warmer voice does not authorize a new anecdote or personal
emotion. Keep actual experiences and the original level of certainty.

Documentary sources (checked 2026-09-08): the official references in
"note articles".

### Preserve the Voice While Clarifying

If the requested wording pass covers a tangled recollection, clarify who
observed what without strengthening the interpretation. A structure edit may
give a supplied turning point more space and shorten routine transitions;
wording scope does not authorize moving sections or changing story pacing.
Use the known reader and voice, not a presumed preference for emotional prose.

Locally authored example (wording scope, unprotected narrative prose):
Before: "What I thought was that the shorter meeting perhaps helped."
After: "I thought the shorter meeting might have helped."
Reason: removing the empty framing makes the interpretation easier to follow
while preserving its epistemic strength. "The shorter meeting helped everyone"
would invent certainty and other people's experience. A warmer tone request
does not authorize that change or a new anecdote.

Retain: a meaningful pause, colloquial quotation or short transitional section
that carries the author's voice. Do not impose equal section lengths or
conclusion-first storytelling. In proofread scope, leave grammatical style
choices alone; with no qualifying errors, deliver a verified byte-identical
no-op, including line breaks. Protected text is not a polishing opportunity.
The output remains a source draft, not a saved or live note edit.

QA evidence: quote the original observation and qualifier beside the revision;
check that headings and the ending do not claim more than the source does.
For authorized pacing changes, explain the particular reader benefit and
verify chronology survived. Run the `note` tool's `check` on the revised file
(or say it was not available) and report errors, markers and `as_typed` items
with their lines; a no-op is checked too but never changed to pass. Separate
applied corrections, uncertainties and optional suggestions; keep editor work
outside reader-visible narrative.

Local adaptation of [natural-japanese v1.5.0 genre notes](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md)
(essay latitude) and [revision guide](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md)
(retain voice, do not invent stance); note-specific handling and the example are local.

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

Analyze the article's actual account and voice, not a presumed note genre.
Quote the passages that support an observation about intimacy, restraint or
progression. Do not infer sincerity, biographical truth or the audience's
reaction from prose alone.

A note draft's source is Markdown in the `note` tool's dialect; an article
the requester read from note with its `note` tool is already note's stored
form, a source file is not.
When the question covers format, the tool's `check` action is the evidence:
errors a save would refuse (tables, HTML comments, `#`/`####` headings,
nested lists), unresolved insertion markers, and Markdown saved as typed
(italic, inline code, HTML, footnotes), each with its line. Embeds, sounds and
a paid line are added in the browser and are not judged from the source.

Documentary sources (checked 2026-09-08): the official references in
"note articles".

### Read Voice and Pacing as Evidence

If the question concerns story progression, identify which supplied event
receives space and what change in understanding it supports. Relate that
section pacing to the known reader and purpose. An essay may defer its point;
an explanatory article may need an earlier answer. Neither choice licenses
an inference about sincerity or an imagined reader reaction.

Locally authored example (hypothetical account and heading):
Quote from the body: "I felt less distracted that day, though I do not know
whether moving the desk helped." Heading: "Moving the desk restores focus."
Finding: the heading raises the body's epistemic strength from a tentative
single-day observation to a general causal assertion. Reader impact: someone
skimming headings could take an uncertain experience as advice backed by proof.
Recommend aligning the claim's scope; do not write a replacement narrative
or invent a participant's emotion to make the account more persuasive.

Retain: the body's uncertainty, an intentional pause, a short transition or
an unresolved ending when it serves the supplied voice. Do not demand equal
section lengths or conclusion-first storytelling. In description mode,
describe how the account develops without manufacturing an editorial defect.
A passed format check is not evidence of how the published page reads.

QA evidence: pair the relevant event, interpretation and heading quotes;
state the textual difference and its likely reading consequence separately.
Attribute descriptions of supplied experience rather than certifying biography.
Keep article and notes unchanged, deliver no replacement article, and state
which page/editor evidence is unavailable instead of inferring rendered pacing.

Local adaptation of [natural-japanese v1.5.0 genre notes](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/genre-notes.md)
(essay latitude) and [writing constitution](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md)
(headings must preserve certainty); note assessment and the example are locally authored.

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
