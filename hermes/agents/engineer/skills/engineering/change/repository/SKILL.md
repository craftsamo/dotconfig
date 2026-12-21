---
name: change-repository
description: "Change repository: a change adding no screens or stored data (another feature, a fix, refactor, migration or performance work, a typo or one config value) to an existing repository, planned by an OpenCode plan run and built by a build run on the same session to its PR."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["change", "repository", "engineering"]
---

<ReadBeforeWork>

Re-evaluate the workflow when the request, mode or deliverable changes, including within a turn.
Reuse full-body instructions only while present in the current context, not a past load or summary.
When the kernel or the commissioning technic body is missing, load:

```text
skill_view(name="engineer-pipeline")
skill_view(name="engineering-commissioning")
```

Loading does not restart an approved plan or expand a grant.
If a tool returns unchanged while the earlier body is unavailable, use read_file on `${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md` for the kernel and on `${HERMES_SKILL_DIR}/../../../technic/engineering-commissioning/SKILL.md` for the technic.
Recover this workflow and its own references from ${HERMES_SKILL_DIR} likewise.
Follow next_offset until the whole required document is available; do not invent alternate paths or ranges to evade dedup.
If the required instructions remain missing, stop the affected action and report it, never infer a pass.

</ReadBeforeWork>

# Change: repository

A change to an existing repository, planned and built through OpenCode. Its
cases in the technic's "What goes to OpenCode" table: "Other feature, change,
refactor, migration, performance" and "Typo, one config value" ·
QA `existing-change`. Every repository change job also requires the
`engineering-commissioning` technic: load
`skill_view(name="engineering-commissioning")` unless its full body is in the
current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/engineering-commissioning/SKILL.md`). It
holds what every engineering job shares; this workflow holds what a repository
change adds. Load each kind technic that applies by name, as the technic's "Client guides"
table assigns them: `content-site`, `stateful-webapp` or `script-automation`
for the kind of software, and `rendered-web-ui` when a page's look changes. Its
questions go into Plan, and at acceptance its QA row applies beside this
workflow's.

Supply the requested behavior or question, current symptoms, scope exclusions,
known reproduction steps and acceptance expectations. An existing Issue, plan
or PR is context; do not rewrite or split it before OpenCode can investigate.
Issue registration/updates require an explicit user request for this job.

Assessing, adding to or improving managed hands reference catalogs is
existing-repository maintenance, not media production. Brief OpenCode with the
desired outcome, known target and evidence, distinguishing assessment-only from requested changes
and observations from suggestions. If the leaf or field is unknown, OpenCode
investigates from the purpose or a bounded inventory; do not demand technical
filenames or fields from the user or invent them. Findings alone never authorize
repairs or factual-status upgrades. OpenCode owns the procedure, from the
repository's own maintainer rules, validator and audit script.

Taking motion names or expressions from a source (an article, a motion
catalogue, a post) into the shared motion vocabulary is the same kind of
maintenance. Hand over the source as given (link or supplied text) and say
what you want adopted from it; OpenCode's `motion-vocabulary-upkeep` skill owns the
procedure, including keeping the source's wording out.

OpenCode owns code-grounded planning. Do not prescribe per-file
changes, a fixed unit count or an approach already supplied by OpenCode's skills.
Preserve meaningful distinctions: a refactor keeps behavior, a bug fix addresses
the reported symptom, performance work needs measured comparison, and a rebuild
must preserve data and provide a recovery path.

One implementation approval releases the agreed change through PR delivery.
Scope changes return to the user; routine sequencing remains OpenCode's.
Acceptance checks the observed requested outcome, regression evidence, scope
and unresolved risks. A findings-only review or diagnosis does not authorize fixes.
