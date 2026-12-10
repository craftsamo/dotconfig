---
name: note-article
description: >-
  note article: holds note's rules for writing, editing or analyzing one, read
  with the article leaf for the operation. Not X Articles, Zenn, Substack or
  blog articles.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, note, article]
---

<ReadBeforeWork>

When executing an article leaf's note article rules as Writer, require the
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

# note article

Writer's workflow for one deliverable: an article on note. It holds note's
rules for every operation. The leaf owns the form, Procedure, QA and Report:
`write-article` to draft, `edit-article` to revise, `analyze-article` to
evaluate. This workflow adds note's rules and does not repeat the leaf.
Apply "note articles" and the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not
note article craft.

## note articles

Official references:
- https://www.help-note.com/hc/ja/articles/360012426133
- https://www.help-note.com/hc/ja/articles/4410617032217

## Write (`write-article`)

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

## Edit (`edit-article`)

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

## Analyze (`analyze-article`)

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
