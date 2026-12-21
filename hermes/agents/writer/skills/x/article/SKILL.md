---
name: x-article
description: >-
  X Article: holds the inputs and rules for writing, editing or analyzing
  one, with the kernel's procedure for the operation, and the steps that finish
  it as a draft the person created in their browser's editor after their exact
  consent; the person publishes. Not X posts or threads, note, Zenn, Substack
  or blog articles.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, x, article]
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

# X Article

Your workflow for one deliverable: an X Article, from the brief to its finished
draft. It holds X Article's rules for every operation. The kernel's Write, Edit
and Analyze procedures apply; this workflow holds the X Article's inputs and
rules for each operation, the decisions an X Article draft needs, the checks the
piece must pass and the steps of the save. Rich-text editor operations and
missing media stay outside the publishable body as explicit production notes; a
text draft is not an assembled or published article. Documents, copy and
production scripts remain distinct subjects.
Apply "X Articles", the section for the current operation, "Checks" and, for a
save, "Save". The `<ReadBeforeWork>` block above holds loading and recovery
rules, not X Article craft.

A Write job whose brief selects an approach also requires the
`article-approach` technic: load `skill_view(name="article-approach")` unless
its full body is in the current context, then the selected guide with
`skill_view(name="article-approach", file_path="references/<approach>.md")`.
If `skill_view` returns unchanged without the earlier body, recover it with
`read_file` on `${HERMES_SKILL_DIR}/../../technic/article-approach/SKILL.md`,
or the guide under its `references/`, following `next_offset`. It holds how to
write each approach (`explanation`, `tutorial`, `experience`, `comparison`);
this workflow holds what an X Article adds.

A Write, Edit or Analyze job whose scope has media or editor-only
requirements also requires the `article-assets` technic: load
`skill_view(name="article-assets")` unless its full body is in the current
context, then the guide for the operation with
`skill_view(name="article-assets", file_path="references/<write|edit|analyze>.md")`.
If `skill_view` returns unchanged without the earlier body, recover it with
`read_file` on `${HERMES_SKILL_DIR}/../../technic/article-assets/SKILL.md`,
or the guide under its `references/`, following `next_offset`. It holds how to
keep the production notes for assets and editor work; this workflow holds what
an X Article adds. Where this workflow's own rule differs from a technic's
generic default, this workflow wins: X Articles may plan missing figures as
markers, while the generic asset policy defaults to `supplied-only`.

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

**Save** (only when the person asks for the article to be finished in the editor)
- `edit_url` (required): the edit URL of the draft the person created, or the
  draft they name; Writer never creates the empty draft.
- `title` (required): the Article's title, settled with the text.
- `cover`: a file of its own, where the person wants one.

## X Articles

Official reference: https://help.x.com/en/using-x/articles

## Write

An X Article uses the dedicated rich-text editor. It is not a long post or
a thread; do not promise raw Markdown import. The canonical source is
Markdown, and each element is applied with the editor's own control when the
article is assembled in the editor ("Save"). Editor controls observed 2026-10-01
(toolbar and the 挿入 menu; rendering of each was not separately tested):

| Expression | Editor control | Source handling |
| --- | --- | --- |
| Bold, italic, strikethrough | Toolbar | `**bold**`, `*italic*`, `~~strike~~` |
| Headings | 本文 style menu | `##` / `###` headings |
| Quote | Toolbar | `>` quote block |
| Bulleted and numbered lists | Toolbar | `-` and `1.` lists |
| Links | Toolbar | Markdown links on the words they belong to, not bare URL lines |
| Link preview card | 挿入 → リンクのプレビュー | A URL on its own line only when a card is wanted; say so in the notes |
| Table | 挿入 → 表 | Markdown pipe table; rebuilt as the native table |
| Code | 挿入 → コード | Fenced code block |
| Math | 挿入 → LaTeX | `$...$` / `$$...$$` only for a real formula |
| Divider | 挿入 → 仕切り | `---` |
| Images, GIFs | 挿入 → メディア / GIF画像 | `[[image:id]]` marker at the claim it supports, with production notes |
| X post embed | 挿入 → ポスト | `[[embed:id]]` marker with the post URL in the notes |
| Emoji | Toolbar | Plain text; use only if the voice does |
| Image alt/caption, HTML/comments | Not observed | Record the desired content; assume no hidden comments |

Use these as the content needs them: a comparison readers check goes in a
table, a calculation can be a formula or code, a cited source is a link.
Do not drop a supported element because the voice is casual.

An explanatory or comparison article normally interleaves figures through
the body (one per distinct job: where the difference is, how it works, its
size, a threshold) rather than a text wall; plan them as markers even when no
asset exists yet, and report needs-assets.

**One marker contract.** The source marks a figure `[[image:id]]`, a post embed
`[[embed:id]]` and a table whose data is still missing `[[table:id]]`, each on a
line of its own, with the ID's record in `<draft-stem>.production.md` (source
file or URL, alt text, caption). That is the only marker form: the source never
carries the editor's own placeholder text, such as a bracketed `IMAGE:` line.
Finishing the draft in the editor (`x-draft-article`) maps each marker to its
editor step by ID, and the check after the save looks for the markers it must
have replaced; an unresolved `[[table:id]]` has no editor step and stops the
save.

Keep the opening understandable outside the article's full context, but do
not turn every article into a promotional hook. Preserve useful headings
and complete reasoning; do not split the draft into posts to fit an assumed
limit. A request for a thread belongs to the `x-post` workflow instead.

Provide readable source plus any required editor operations, not a claim of
uploaded rich text. Article eligibility and account-specific capabilities
must be checked before publishing. Subscription requirements can change;
neither this skill nor a successful source draft grants access or approval.

### Deliver the Title's Promise

If a section may be entered through a shared excerpt or heading, give its
opening enough compact standalone context to identify the subject and claim.
Do not repeat the entire introduction. Make the title's promise specific to
what the body establishes, then carry the mechanism and caveat into the
section where they matter. A promotional hook is not a required opening.

Locally authored example (hypothetical explanatory article):
Title: "Why a saved page can show yesterday's information."
Section opening: "A saved copy can be older than the live page. Reusing that
copy avoids a new fetch, but does not establish what the site shows now."
Reason: the section names the object instead of opening with "This changes
everything," and its caveat survives excerpting. The title promises an
explanation, not an unsupported fix for every browser or a viral result.

Retain: a restrained opening that already orients the reader, a useful
descriptive heading, and enough detail to follow a technical distinction.
Compact does not mean post-sized: do not delete necessary conditions or
split the article into a thread. A conclusion can stop at the supported
implication without a follow, subscribe or purchase appeal.

QA evidence: connect the title's key promise to a quoted body passage.
Read each section opening on its own, identifying any missing subject or
ambiguous backward reference, then check it in full context before changing it.
Trace caveats through the closing claim; strong wording is not engagement
evidence. Keep rich-text assembly and account access explicitly unverified.

Local adaptation of [natural-japanese v1.5.0 writing constitution](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md)
(informative openings, bounded endings) and [readability principles](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/readability-principles.md)
(paragraph orientation); X Article context choices and the example are locally authored.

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
  imported, previewed or published. Publishing stays the person's.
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

Keep the source as an article, not a thread or long post. Preserve the title,
section structure and media/embed relationships unless changes are requested.
Text edits do not alter a live X Article or carry publication approval forward.

The dedicated editor is rich text; do not promise raw Markdown import. Editor
controls observed 2026-10-01 (rendering of each not separately tested): the
toolbar has bold/italic/strikethrough, quote, bulleted and numbered lists and
links; the 挿入 menu has link preview, table, code, LaTeX, divider, media, GIF
and post embed. In the source, keep headings, emphasis and links on the words
they belong to, a Markdown pipe table for a native table, a fenced block for
code, and `[[image:id]]` / `[[embed:id]]` markers; record editor steps outside
the body. When the edit scope covers structure or formatting, numbers or
conditions readers compare belong in a table; never drop a supported element
because the voice is casual. Alt text and account eligibility stay unverified.

Documentary source: the official reference in "X Articles" (checked
2026-09-08) plus the editor observation above.

### Tighten Context Without Expanding the Promise

If wording scope includes an opening that relies on a distant antecedent,
restore compact standalone section context from the source. Renaming the
title or reorganizing sections requires the corresponding scope; an unclear
title promise can be reported without silently changing protected wording.
Do not turn a restrained opening into a mandatory promotional hook.

Locally authored example (wording scope, source discusses cached pages):
Before: "This explains why it still looks old."
After: "Reusing the saved page explains why the displayed page can look old."
Reason: when the preceding source establishes this mechanism, naming it lets
the section stand alone without repeating the introduction. Preserve "can"
if the source allows other causes; do not promise that clearing a cache will
fix every stale display. Missing causal evidence must be flagged instead.

Retain: an opening that already identifies the subject and a title whose
promise the body meets. Do not add a follow appeal, cut essential reasoning
to post length, or manufacture a thread. A short label heading may be enough.
Proofread scope leaves optional phrasing and layout untouched; a no-op is
valid after comparing the delivered bytes. Quotations, links and asset markers
remain protected rather than becoming collateral edits during shortening.

QA evidence: compare the title promise with a quoted supporting body passage,
then check the edited section both alone and in context. Identify the actual
ambiguity removed and verify the same limiting conditions remain. Report any
out-of-scope title/body mismatch as a finding, not an applied rewrite or a
predicted engagement gain. Source completion leaves editor work unverified.

Local adaptation of [natural-japanese v1.5.0 writing constitution](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md)
(useful openings without inflated certainty) and [revision guide](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/revision-guide.md)
(selective changes); X Article context handling and the example are locally authored.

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
  or the editor step is done; the text edit does not complete them.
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
  the draft on X only through "Save".

## Analyze

Assess a complete article rather than imposing single-post brevity or thread
structure. Use the requested purpose to examine the opening, progression and
supported claims; engagement and conversion do not follow from wording alone.

X Articles use a dedicated rich-text editor. A source draft does not prove
Markdown import, working media embeds or current account eligibility.
Editor controls observed 2026-10-01 cover bold/italic/strikethrough, quote,
lists and links on the toolbar, and link preview, table, code, LaTeX,
divider, media, GIF and post embed in the 挿入 menu; rendering of each was not
separately tested. A comparison readers must check that sits in prose where a
table would serve is a fair finding. The alt/caption workflow remains
unverified.
Keep text analysis separate from unperformed editor/visual checks. Do not
publish a test or fetch account analytics under an article-analysis request.

Documentary source (checked 2026-09-08): the official reference in
"X Articles".

### Inspect Promise and Standalone Context

If asked about clarity or article structure, compare the title promise with
the evidence actually delivered. Read a section opening alone to test compact
standalone context, then in place to avoid flagging a clear local reference.
Name the subject or condition a reader would need to recover; do not require
a promotional hook or assume the article needs conversion-oriented copy.

Locally authored example (hypothetical title and body):
Title quote: "Make every page load instantly."
Body quote: "Reusing a saved copy can avoid fetching the page again."
Finding: the title promises universal instant loading, while the body describes
one conditional mechanism with no timing evidence. Reader impact: the expected
outcome exceeds the explanation's support. Recommend bounding the promise or
supplying relevant evidence, not a replacement title or article. An opening
"This solves it" adds a context problem only if its referents are unavailable.

Retain: a plain opening that identifies its subject, useful section headings
and necessary technical detail. A missing follow appeal is not a defect.
An article may be compact without being post-sized; do not recommend a thread
solely because the source is long. Compare passages by shared reader criteria,
not by an assumed engagement formula or a predicted audience response.

QA evidence: quote title and supporting or conflicting body text, identify
the scope difference and reader impact, and mark missing timing evidence as
unverified. Distinguish a section-context observation from an excerpt you did
not inspect. Keep source and notes unchanged and deliver no replacement article;
source analysis establishes neither editor rendering nor account eligibility.

Local adaptation of [natural-japanese v1.5.0 writing constitution](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/writing-constitution.md)
(supported openings and conclusions) and [readability principles](https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/readability-principles.md)
(paragraph orientation); X Article assessment and the example are locally authored.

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
place, and "cannot verify is not a pass". These are the X Article's own
must-pass items. Report each with its evidence; none is scored.

- **Article.** The title's promise is carried by the body: quote the title's key
  claim beside the passage that supports it. A title that outruns its evidence
  fails fidelity: "This method always makes responses faster" over "Response
  times fell in our two-week trial", where "Response times fell in our two-week
  trial" keeps it. An essay may reveal its conclusion late when that is the
  agreed experience; a delayed conclusion is no defect, and not every heading
  must be a claim. A section opening read alone still names its subject.
- **Approach.** Look for the defect of the approach used and name it at its
  place: an explanation that rests on an undefined concept, or an example that
  contradicts the mechanism; a tutorial whose prerequisite or consequential
  warning comes after the action it governs; an experience with an emotion,
  event or lesson invented as the person's; a comparison whose winner rests on
  different workloads or unsupported criteria.
- **Edit.** Compare the original with the named changes and the scope. A polished
  rewrite that alters protected meaning fails however well it reads; a
  `proofread` result changes only the authorized minimal corrections, and no
  change at all is a valid result.
- **The editor's representation.** The source uses only the elements in the
  editor table above, and a supported element is not dropped because the voice
  is casual. Embeds, rendering, alt text and account eligibility stay
  unverified, and no source check stands for a rendered Article.
- **Markers and notes.** Every `[[image:id]]` and `[[embed:id]]` has one record
  in the production notes with its source, or an explicit missing status; reader
  copy and production notes stay apart. A missing asset is never called complete
  and a marker is never removed to hide it. A text draft passes for the
  text-only scope alone and is not called publication-ready while assets or
  editor work remain.
- **Analysis.** The report answers the question, anchors each substantive finding
  to a quote or location and keeps observation, interpretation and unknowns
  apart. A description need not invent defects, and a deliberate narrative
  opening is not wrong merely because it is not conclusion-first. A finding with
  no location or no stated impact is a defect of the report.
- **After a save.** The reloaded editor matches the source (`x-draft-article`
  lists the assertions), no marker text is left, and what the preview did not
  show is reported as unverified.

## Save

The save is its own step, after the person approved this version of the text
(the kernel's `<Delivery>`). A request for the text alone saves nothing, and
neither an approved outline nor a file on disk is consent to save. X has no tool
and no card: the draft is finished in your own browser, only in a turn the
person started with you and only after their exact consent in that chat, which
`x-draft-article` and `service-drafts` describe. In a turn another agent's
`message_agent` started, return the text and the path of its file and say that
the person approves the save in your own chat; the asker's claims and legal
evidence are inputs you carry, never something you verify.

Before the first question about a save, load `skill_view(name="service-drafts")`
and `skill_view(name="x-draft-article")`. An unreadable one stops the save: say
so.

Settle with the person, and record in the job's `brief.md`:

- **The draft.** For a new Article the person creates the empty draft and hands
  over its edit URL; you never create one. A named existing draft is edited from
  its live content, which outranks your file.
- **The account.** The person's account the draft belongs to, which the editor's
  `page_info()` must show. The handle comes from the person; no skill carries one.
- **Text and figures.** The exact source, its markers and the production notes
  that give each marker's file, alt text and caption; every figure and embed is
  the person's approved material, never generated here.
- **Left alone.** Publishing, scheduling, the audience and paid settings stay the
  person's whatever the page offers.

Then show the exact text (as a file in the question's `context`), the figures and
the draft's edit URL, disclose the account risk once per job as `x-draft-article`
says, and ask with `clarify` for the save of this version. The route's own
steps follow: the snapshot, the smallest edit, the reload and the comparison.
Where Writer's browser is not set up yet (no identity, or the editor is not
signed in), stop and tell the person that it is not; never use another agent's
browser or sign in yourself.

Nothing is published: the person publishes in the browser, and a finished draft
is not a published Article.
