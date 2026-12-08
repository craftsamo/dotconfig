# New product - Client guide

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

Each `design` or `plan` turn here picks its model by the entry's "Models"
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
GitHub as the entry's "Tracking" says; hosting, paid services and the first
deployment are separate approvals.

## 4. Each unit

Follow the "Units and Phases" section of the entry: a fork of the trunk per
unit, its layers shown and approved before its build (its issue Fixed), progress
reported per step, and its PR or stack delivered with how to try it, together
with the next unit's plan for approval.

Acceptance: each unit's PR delivers what its plan said people can do, shown
the way the user will try it, and its screens match the approved mock or the
difference is explained by a later decision.
