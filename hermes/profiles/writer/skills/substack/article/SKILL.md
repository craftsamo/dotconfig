---
name: substack-article
description: >-
  Substack article: holds Substack's rules for writing, editing or analyzing a
  post for a Substack publication, read with the article leaf for the
  operation. Not Notes, X Articles, note, Zenn or blog articles.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: writing
    tags: [writing, substack, article]
---

<ReadBeforeWork>

When executing an article leaf's Substack article rules as Writer, require the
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

# Substack article

Writer's workflow for one deliverable: a post for a Substack publication. It
holds Substack's rules for every operation. The leaf owns the form, Procedure,
QA and Report: `write-article` to draft, `edit-article` to revise,
`analyze-article` to evaluate. This workflow adds Substack's rules and does not
repeat the leaf.
Apply "Substack posts" and the section for the current operation only.
The `<ReadBeforeWork>` block above holds loading and recovery rules, not
Substack article craft.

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

## Write (`write-article`)

Write the body to "Substack posts" and deliver the title and the subtitle apart
from it. Nothing in Writer's run converts the source as the save does, so the
report says the source was checked against that section by reading; the
requester's save is the first conversion, and its refusal names refused
constructs with their lines.

## Edit (`edit-article`)

An edit of a saved draft starts from its whole Markdown as the requester read
it from Substack, never from a read whose body was clipped: a body over 40,000
characters is cut at the end of a block, and the rest of the draft would be
lost. A changed body replaces the whole old one, so the delivered body is
complete and keeps every marker line exactly as read and where it was, apart
from a block the brief says the person approved removing; the save refuses
any other loss, change or addition of a block carried whole in a
`substack-node` marker. A title or a subtitle is delivered only when the edit
changes it.

## Analyze (`analyze-article`)

Where the question covers format, name each construct the save would refuse,
with its line, and each marker line as one to keep.
