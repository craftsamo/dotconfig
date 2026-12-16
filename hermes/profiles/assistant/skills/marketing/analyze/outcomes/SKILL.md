---
name: analyze-outcomes
description: "Analyze outcomes: Marketer collects and interprets measured outcomes and recommends the next decision; you send the question, scope, available records and relevant decisions, and execute the agreed next step. No automatic cron, budget change or new draft. Not artifact review or content creation. Marketer advises; the user decides."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["analyze", "outcomes", "marketing"]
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

# Analyze: outcomes

Collected and interpreted results with a recommended next decision. Marketer
serves it through its `analyze-outcomes` workflow. Every outcome analysis job
also requires the `marketing-commissioning` technic: load
`skill_view(name="marketing-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/marketing-commissioning/SKILL.md`). It
holds what every marketing job shares; this workflow holds what an outcome
analysis adds.

Marketer collects observations and interprets them through its `analyze-outcomes`
workflow, reading the same tools you do. Send the requested question, scope,
available records and relevant decisions; do not duplicate its analysis.
The user decides commitments and experiments, and you execute the agreed next
step. No automatic cron, budget change or new draft is authorized merely by
requesting a review.

Check source/period/definition, zero versus unavailable or failed measurement,
facts versus hypotheses and the usefulness of the proposed next decision. Sparse
data can remain inconclusive; zero proposals is legitimate. Do not impose a
fixed sample/window or turn one success into a universal rule. Keep reader trust,
relationships and enjoyable work distinct from immediate sales when relevant.

For journey diagnosis, see [funnel](../../../technic/marketing-commissioning/references/funnel.md).
