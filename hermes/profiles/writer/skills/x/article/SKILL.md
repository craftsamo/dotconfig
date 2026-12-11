---
name: x-article
description: >-
  X Article: holds X's rules for writing, editing or analyzing one, read with
  the article leaf for the operation. Not X posts or threads, note, Zenn,
  Substack or blog articles.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, x, article]
---

<ReadBeforeWork>

When executing an article leaf's X Article rules as Writer, require the full
`writer-pipeline` kernel, this workflow and the leaf for the operation in the
current context. Load a missing kernel with
`skill_view(name="writer-pipeline")`; a past load or summary is not its body.
Re-evaluate the operation, subject and selected workflow on each turn and
before a scope-changing action. Reuse bodies still present; reading does not
restart a released unit, expand a grant or replace protected text.
If `skill_view` returns unchanged without the earlier body, use `read_file` on
`${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for the kernel, or the
canonical document under this workflow for its own instructions. Follow
`next_offset` to complete a truncated read; never evade dedup with alternate
paths or artificial ranges. If a required body remains unavailable, stop the
affected action and report it.
A Client reading a form, reference or workflow for briefing does not execute
this procedure or inherit Writer's role.

</ReadBeforeWork>

# X Article

Writer's workflow for one deliverable: an X Article. It holds X Article's
rules for every operation. The leaf owns the form, Procedure, QA and Report:
`write-article` to draft, `edit-article` to revise, `analyze-article` to
evaluate. This workflow adds X Article's rules and does not repeat the leaf.
Apply "X Articles" and the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not X
Article craft.

## X Articles

Official reference: https://help.x.com/en/using-x/articles

## Write (`write-article`)

An X Article uses the dedicated rich-text editor. It is not a long post or
a thread; do not promise raw Markdown import. The canonical source is
Markdown, and each element is applied with the editor's own control when the
article is assembled. Editor controls observed 2026-10-01 (toolbar and the
挿入 menu; rendering of each was not separately tested):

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

Keep the opening understandable outside the article's full context, but do
not turn every article into a promotional hook. Preserve useful headings
and complete reasoning; do not split the draft into posts to fit an assumed
limit. A request for a thread belongs to the Post family instead.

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

## Edit (`edit-article`)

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

## Analyze (`analyze-article`)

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
