---
name: execute-writing
description: "Execute writing: supervise and accept released units against Writer's shared contract, with bounded revisions. Do not patch text, publish or send messages."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["execute", "writing"]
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

# Writing — execute

Every writing job also requires the `writer-commissioning` technic: load
`skill_view(name="writer-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../technic/writer-commissioning/SKILL.md`). It
holds the resident session, the unit loop, acceptance against Writer's
contract, the revision budget and the pitfalls. This entry holds what
each type adds to the loop and where its accepted part goes.

## The unit loop

Served post work selects `write-post`, `edit-post` or `analyze-post` under
`../plan/references/post.md`. Its receipt is the leaf name, actual artifact
path (or a permitted short analysis reply), post IDs/media mapping and
applicable checks with checked / unmet / unverified evidence. Do not require
the legacy four-pass receipt, old lint, or automatic humanizer for that unit.
Served articles similarly select `write-article`, `edit-article` or
`analyze-article` under `../plan/references/article.md`. Their evidence names
the released unit, selected destination and any same-stem production notes.
Text acceptance is separate from asset/editor finishing or publication fit.
For articles, carry the requested edit scope unchanged: proofreading is minimal
correction, wording is polishing, and findings-only work is analysis. An article
edit or analysis uses the existing text as its unit, not a new outline release
solely because it is long. The new-writing outline and full-draft instructions
in `writer-commissioning` do not add requirements to a bounded article
correction or report. Accept a checked no-change result; do not request
another pass merely to obtain edits.
Return scope conflicts to Plan, not a silently broader writing job.
Served documents select `write-document`, `edit-document` or `analyze-document`
under `../plan/references/documentation.md`. Their receipt identifies format,
scope, released unit, sources and applicable checked / unmet / unverified
evidence. Edits also name the original and authorized changes. Document analysis
is a report, not a replacement document requiring its target's template.
Do not require legacy lint, four passes or automatic humanizer for these units.
Served messages select `write-message`, `edit-message` or `analyze-message`
under `../plan/references/message.md`. Require the actual draft/report, channel,
authorized intent/edit scope and applicable criterion evidence. Read only the
necessary context; a receipt must not expose private records or secret values.
Text acceptance is not sending, UI implementation or verified delivery.
Message analysis is a report, not a reply draft. No legacy review is added.
Served copy selects `write-copy`, `edit-copy` or `analyze-copy` under
`../plan/references/copy.md`. Inspect the actual draft/report, sources and
applicable checked / unmet / unverified evidence; edits also name the original
and authorized changes. Preserve approved claims, commercial conditions and
disclosures. Copy analysis is a report, not a new sales page needing a CTA.
No legacy lint, four-pass receipt or automatic humanizer is added to this unit.
Served scripts select `write-script`, `edit-script` or `analyze-script` under
`../plan/references/script.md`. Their receipt names format, released unit,
master/raw-text paths, production notes and applicable criterion evidence.
Read originals for edits and targets for analysis. The script QA contract has
separate draft and analysis branches; do not require new dialogue/units from
an analysis report or add legacy lint, four passes or automatic humanizer.

## Part handoff

QA-passed text is a **part** for other capabilities, carried as
`writer-commissioning` says ("When no workflow covers the deliverable"):

- Scripts → the actual named producer after independent writing QA and required
  approval. For Creator/audio-creator speech, pass only the approved raw spoken
  file, never a structured master, labels or `.production.md` notes. Map raw
  exports to unit/speaker and verify agreement with the master. Consumer bounds
  come from its actual contract; sectioning or new takes need their own release.
  Text edits require renewed approval and may invalidate prior audio/timing.
  An analyze-script report is decision input, never a production part. Do not
  claim synchronized captions or rendered footage from a written script alone.
- Promotional copy → the marketing job's message units or named web-content
  consumer after independent writing QA. Preserve exact body fields, offer
  conditions and disclosures; no local shortening or humanizer rewrite.
  Corrections return to Writer and changed approved text needs renewed approval.
  Text acceptance is not legal clearance, rendered fit or publication approval.
  An analyze-copy report is decision input, not publishable copy.
- Instagram post drafts → marketing Execute unchanged, with post IDs and
  attachment assignments, after writing QA. Analyze results are decision input, never
  publishable post text. Missing media or required unverified checks block
  a complete publishable-unit claim; feedback returns to Writer.
- Repo docs → an engineering unit commits them; the writer never
  touches the repo.
- Document text → the named consumer with source gaps and unperformed checks
  intact. Text acceptance is not execution, reproduced research or a rendered
  deck. Keep known decisions distinct from missing records; request missing
  evidence rather than assigning owners, deadlines or results during handoff.
- Message drafts → the owner `writer-commissioning` names ("When no workflow
  covers the deliverable"), with recipient-facing text separate from field
  labels and QA notes. Acceptance
  never dispatches a message. Changed approved text needs renewed approval;
  consumer corrections return to Writer rather than altering the accepted part.
  A message-analysis report must not be sent as a reply on the user's behalf.
- Article source drafts → the named consumer with production notes and
  unresolved asset/editor dependencies intact. No marker is deleted to make
  a draft look final. Arrange authorized media/assembly work separately and
  verify the assembled result before claiming publication readiness.
