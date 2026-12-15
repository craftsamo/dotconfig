---
name: x-post
description: "X post or thread: settle, commission and accept the text with Writer, then hand it to marketing. Not X Articles, Instagram or publishing."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["x", "post", "writing"]
---

<ReadBeforeWork>

Re-evaluate the workflow when the request, mode or deliverable changes, including within a turn.
Reuse full-body instructions only while present in the current context, not a past load or summary.
When the kernel body is missing, load:

```text
skill_view(name="assistant-pipeline")
```

These dependencies also apply to direct entry. Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md`.
Recover this workflow and its own references from ${HERMES_SKILL_DIR} likewise.
Follow next_offset until the whole required document is available; do not invent alternate paths or ranges to evade dedup.
If the required instructions remain missing, stop the affected action and report it, never infer a pass.

</ReadBeforeWork>

# X post

Writer type `post` · QA `prose` · one post or ordered thread per released
unit. X Articles are the `x-article` workflow; private replies are not feed
posts.

Every X post job also requires the `writer-commissioning` technic: load
`skill_view(name="writer-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/writer-commissioning/SKILL.md`). It
holds what every writing job shares; this workflow holds what an X post adds,
in Plan and in Execute.

Commission Writer's `x-post` workflow with the operation: write for new
text, edit for scoped changes to existing text, analyze for a description,
review or comparison without rewriting. Do not treat analysis as a
publishable body. No source text yet is not an analysis of an imagined
draft: settle the brief first.

## Settle before release

- The message, audience and format: X single or long post, or thread.
  Claims and offers come from the client's decisions.
- Grounding sources or fact-ledger entries, not style examples treated as
  evidence. Missing facts return to the evidence owner rather than Writer.
- Tone (including the positioning record's voice anchors and required/banned
  terms for marketing work), length target or hard constraint, exact handles/tags if required,
  action if any, protected wording and exclusions. Infer answered fields.
- Supplied media IDs/paths and their intended post IDs. Post text does
  not create an image or authorize media generation. Missing required media
  is a separate dependency with an owner, not a silent placeholder deletion.
- Edit: original text, requested changes and protected IDs/order. Analyze:
  target, question and any comparison target or requested review criteria.
- `humanizer` only when explicitly requested; default off. Never request
  the old lint score or a four-pass receipt from Writer's `x-post` workflow.

## The unit loop

Served X post work is commissioned as Writer's `x-post` workflow (write,
edit or analyze) under this workflow. Writer's report is the actual artifact
path (or a permitted short analysis reply), post IDs/media mapping and
applicable checks with checked / unmet / unverified evidence. Do not require
the legacy four-pass receipt, old lint, or automatic humanizer for that unit.

## Receive and hand off

Writer returns the complete draft at the released destination and reports
post IDs, media mapping and applicable criterion evidence as checked / unmet
/ unverified. A short analysis may be returned in the reply; it is findings,
not a new post. Required unverified constraints remain open.

Read the actual artifact under the writing QA gate, then use accepted text
and media as parts of the marketing job. The `plan-campaign` workflow checks actual
platform fit, facts and legal constraints (Marketer's review is advice on
these), and the `service-drafts` technic obtains exact-content remote-save
approval. It saves service drafts only; the user publishes.
A Writer draft or an A2A reply grants no publication authority.
Text defects return to Writer; consumers never rewrite the body themselves.

X post drafts → the `plan-campaign` workflow unchanged, with post IDs and
attachment assignments, after writing QA. Analyze results are decision input, never
publishable post text. Missing media or required unverified checks block
a complete publishable-unit claim; feedback returns to Writer.

## Boundaries

- X text uses Writer's `x-post` workflow (write, edit or analyze).
  The `plan-campaign` workflow consumes accepted bodies unchanged
  and owns platform inspection; remote-save consent and draft operations are
  the `service-drafts` technic's, and an X
  draft is saved through the `x-draft-post` technic.
