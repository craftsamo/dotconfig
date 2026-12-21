---
name: build-product
description: "Build product: new screens or stored data, or a new product: agreed as purpose, then capabilities, screens and data as HTML mocks from an OpenCode design run, then a roadmap of units, each built by an OpenCode build run to its PR or stack."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: pipeline
    tags: ["build", "product", "engineering"]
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

# Build: product

A new product, or a feature that adds screens or stored data, planned and built
through OpenCode. Its case in the technic's "What goes to OpenCode" table: "New
product, or a feature that adds screens or stored data" · QA `new-product`.
Every product build job also requires the `engineering-commissioning` technic:
load `skill_view(name="engineering-commissioning")` unless its full body is in
the current context (its file is
`${HERMES_SKILL_DIR}/../../../technic/engineering-commissioning/SKILL.md`). It
holds what every engineering job shares; this workflow holds what a product
build adds. Load each kind technic that applies by name, as the technic's "Client guides"
table assigns them: `content-site`, `stateful-webapp` or `script-automation`
for the kind of software, and `rendered-web-ui` when a page's look changes. Its
questions go into Plan, and at acceptance its QA row applies beside this
workflow's.

For a new product, and for a feature of an existing one that adds screens or
stored data. The user must be able to say what people will do with it before
anyone fixes how it is built, so the stages run in this order and each ends
with the user's choice. A stage the user already settled (they handed over a
mock, a spec, a schema) is recorded in the decision log and skipped.

| Stage | OpenCode | The user |
| --- | --- | --- |
| 1. Purpose and use | nothing yet, or a short `plan` turn on an existing repository | Who uses it, for what, a first real use; in their words |
| 2. Capabilities, screens, data | an `opencode_run_start` run with `role` design returns HTML mocks and diagrams in its reply, which you save in the job directory | Opens the HTML, corrects it, answers what only they can decide |
| 3. Roadmap | an `opencode_run_start` run with `role` plan: stack, hosting and the units (each one PR or one stack that lands once) | Approves the order and content of the units; they are filed on GitHub |
| 4. Each unit | a fork of the plan trunk plans that unit's layers, its issue is Fixed, then it builds | Approves the unit, then tries what it delivers |

Each `design` or `plan` turn here picks its model by `engineering-commissioning`'s "Models"
rule: Fable when its answer rests on facts outside the code, such as how the
people of stage 1 work. When the trunk ran on Fable, a stage 4 turn that only
plans a unit's technical layers names the default again.

## 1. Purpose and use

Ask what the user wants to stop doing or start doing, who else touches it
(clients, other people, other agents) and the first real occasion they will use
it for. Write their words into the decision log. Your own opinions about the
product (what to leave out, what matters) go in as your proposals and are put
to the user as such; never as their decision because they did not object.

## 2. Capabilities, screens and data

Start `opencode_run_start` with `role` design on the repository (or a starter
the user already chose) with a brief of what the user wants and the decision
log; without a `design` role (`opencode_service_read` `status` lists the
roles), a `plan` turn returns the mocks the same way. Its reply holds, and
you save them into a `design/` subdirectory of the job directory:

- `index.html`: who uses the product, what each of them can do, the screen map
  and the main flows.
- one page per screen, in its main states.
- `data.html`: what is stored, who can see or change it, and the choices that
  are hard to undo later (ownership, versions, what a shared link points to).

Send the user `index.html` (and the screen pages it links to) as files; they
open in the chat. Say in a few lines what the mock proposes and which parts are
proposals, then ask in one round what only they can decide: missing or unwanted
capabilities, the look, the hard-to-undo data choices. Revise on the same design
session until the user says it describes what they want; record what they
chose. Technical structure is not shown or asked here.

## 3. Roadmap

On a plan session (a new one, pointed at the design directory and the log),
ask OpenCode for the technical plan and the units: each unit one PR or one
stack that lands once, with what people can do when it lands and how the user
will try it, the first one letting the user try the main flow end to end. Show
the units whole and get the user's approval of the roadmap, then file it on
GitHub as `engineering-commissioning`'s "Tracking" says; hosting, paid services and the first
deployment are separate approvals.

## 4. Each unit

Follow the "Units and Phases" section of `engineering-commissioning`: a fork of the trunk per
unit, its layers shown and approved before its build (its issue Fixed), progress
reported per step, and its PR or stack delivered with how to try it, together
with the next unit's plan for approval.

Acceptance: each unit's PR delivers what its plan said people can do, shown
the way the user will try it, and its screens match the approved mock or the
difference is explained by a later decision.
