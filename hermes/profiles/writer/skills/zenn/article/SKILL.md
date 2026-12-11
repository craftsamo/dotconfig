---
name: zenn-article
description: >-
  Zenn article: holds Zenn's rules for writing, editing or analyzing one, read
  with the article leaf for the operation. Not X Articles, note, Substack or
  blog articles.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, zenn, article]
---

<ReadBeforeWork>

When executing an article leaf's Zenn article rules as Writer, require the
full `writer-pipeline` kernel, this workflow and the leaf for the operation in
the current context. Load a missing kernel with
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

# Zenn article

Writer's workflow for one deliverable: an article on Zenn. It holds Zenn's
rules for every operation. The leaf owns the form, Procedure, QA and Report:
`write-article` to draft, `edit-article` to revise, `analyze-article` to
evaluate. This workflow adds Zenn's rules and does not repeat the leaf.
Apply "Zenn articles" and the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not
Zenn article craft.

## Zenn articles

Official reference:
- https://zenn.dev/zenn/articles/markdown-guide

## Write (`write-article`)

Input is Markdown source. Documentary check: 2026-09-08, against the official
guide below; no editor preview or publishing test was performed.

| Expression | Source handling |
| --- | --- |
| Headings, ordered/unordered lists, quotes | Standard Markdown forms |
| Bold, italic, links | Markdown emphasis and `[label](URL)` |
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

## Edit (`edit-article`)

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

## Analyze (`analyze-article`)

Separate technical reasoning from Markdown syntax and verified execution.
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
