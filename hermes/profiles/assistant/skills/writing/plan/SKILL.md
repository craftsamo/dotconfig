---
name: plan-writing
description: "Plan writing: prose, documents, scripts and storyboards. Frame the client brief, released units and sources; use Writer consultation for decisions, not media production, artifact acceptance or publishing."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["plan", "writing"]
---

<ReadBeforeWork>

Re-evaluate the entry when the request, mode or domain changes, including within a turn.
Reuse full-body instructions only while present in the current context, not a past load or summary.
When the kernel body is missing, load:

```text
skill_view(name="assistant-pipeline")
```

These dependencies also apply to direct entry. Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../pipeline/SKILL.md`.
Recover this entry and its own references from ${HERMES_SKILL_DIR} likewise.
Follow next_offset until the whole required document is available; do not invent alternate paths or ranges to evade dedup.
If the required instructions remain missing, stop the affected action and report it, never infer a pass.
Read only applicable detail references below.

</ReadBeforeWork>

# Writing — plan

Every writing job also requires the `writer-commissioning` technic: load
`skill_view(name="writer-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../technic/writer-commissioning/SKILL.md`). It
holds what every type shares: the editor-in-chief model, units, the
decision core, consultation and boundaries. This entry picks the type
leaf and holds what each type adds.

For the article pilot, [article.md](references/article.md) interprets the technic's decision core by operation.

## Leaves — pick by type

| Deliverable | Leaf |
| --- | --- |
| Marketing copy — LP body, promotional announcement, promotional mail | `references/copy.md` |
| Article / tutorial / book chapter — read start-to-finish | `references/article.md` |
| Document — README, guide, reference, report, minutes, proposal, slide outline, release notes | `references/documentation.md` |
| Message — email, chat reply, notification, UI or error wording | `references/message.md` |
| Producer-facing script — comic, storyboard, screenplay, timed/TTS | `references/script.md` |
| Instagram feed/reel caption | `references/post.md` |

X posts and threads, X Articles and GitHub Issue bodies are their own
workflows, `x-post`, `x-article` and `github-issue`: select those instead of
this entry.

Each leaf names its QA contract; the validator enforces the
mapping. A text class fitting no leaf is a decision with the user,
grounded by a writer consultation — never a generic brief.

Technical and business documents use `write-document`, `edit-document` or
`analyze-document` through `references/documentation.md`. Existing documentation and
business-document briefs keep their meaning. Factual release notes route
there; a promotional announcement remains copy. An existing document to
analyze is not a request to produce a new one. Pre-document advice remains
a planning consultation.

Message wording uses `write-message`, `edit-message` or `analyze-message`
through `references/message.md`. The requester supplies the relevant context and intended
stance; Writer neither resolves contacts nor sends the resulting text. Public
social posts and promotional mail retain their own routes.

Promotional copy uses `write-copy`, `edit-copy` or `analyze-copy` through
`references/copy.md`, including existing marketing-copy briefs. The selected leaf owns
destination guidance and QA. Keep approved claims, offer terms and disclosures;
do not infer a new campaign or turn analysis into replacement copy.

Production text uses `write-script`, `edit-script` or `analyze-script` through
`references/script.md`. The producer's actual fields and text representation govern the
handoff; a script analysis is a report, not speech input. Do not assume arbitrary
storyboards are supported by a media tool, or treat text acceptance as production
approval. Plain narration does not require scene fields.

## Boundaries

- Instagram text uses Writer's `write-post`, `edit-post` or `analyze-post`
  leaf (`references/post.md`). Marketing Execute consumes accepted bodies unchanged
  and owns platform inspection, remote-save consent and draft operations. Other unmigrated
  platform-post channels retain their existing drafting owner; never improvise integration.
