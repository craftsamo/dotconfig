# A workflow holds the steps; a technic holds how to do one well

Status: in force
Owner doc: docs/profiles/assistant.md "Assistant entry routing"; the
Assistant's technic shelf (`profiles/assistant/skills/technic/`)

## Decision

The Assistant's skills are of four kinds, and the specialists' of one, each
with one home and one naming rule:

| Kind     | Holds                                                                                                | Lives at                                                | Named                                                 |
| -------- | ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------- | ----------------------------------------------------- |
| Kernel   | the lifecycle every request shares: Chat whole, and what every domain shares in Plan, Execute and QA | the Assistant's `pipeline/`                             | `assistant-pipeline`                                  |
| Entry    | one domain in one mode                                                                               | the Assistant's `<domain>/<mode>/`                      | `<mode>-<domain>` (`plan-`, `execute-`, `qa-`)        |
| Workflow | one deliverable from planning to handoff: its steps, who does each, and which technic each step uses | the Assistant's `<domain>/<destination>/<format>/`      | `<destination>-<format>`                              |
| Technic  | how to do one step well, for every workflow or entry that has the step                               | the Assistant's `technic/<name>/`, or its private shelf | what it does (`writer-commissioning`, `x-draft-post`) |
| Leaf     | one form of a specialist's work                                                                      | the specialist's `pipeline/<subject>/<verb>/`           | `<verb>-<subject>`                                    |

- A domain cut by deliverable has workflows: the kernel selects the workflow
  the index lists for the deliverable's destination and format, and the
  domain's entries serve what no workflow covers. Writing is cut entirely by
  deliverable and has no entries: the section of `writer-commissioning` for
  a deliverable no workflow covers serves it. The other domains keep their
  entries, which still serve what no workflow covers.
- A workflow names its technics by skill name and never copies them: finding
  a topic is a step of a workflow; knowing where one account's topics come
  from is a technic.
- What concerns a private account, business or person is a technic on the
  private shelf; the workflow stays public and names it only.
- Commissioning Writer (the brief, units, the resident session, acceptance
  against Writer's contract and the revision budget) is the technic
  `writer-commissioning`, the same for every writing workflow; it also holds
  the procedure for writing no workflow covers.
- The specialists keep their shape: their callers read each specialist's
  `pipeline/` as one `skills.external_dirs` root.

## Why

- An entry per domain and mode held every type of the domain in one file and
  its references. A skill per deliverable grows its own steps and technics
  without touching the others, and the user asks for work by deliverable
  ("an X post").
- A step recurs across deliverables (commissioning Writer, saving a draft in
  the browser). As a technic it has one text, and after a compaction it is
  reloaded by name, which a reference cannot be.
- Destination before format puts a destination's formats together in the
  skill index (`writing/x:`), where the Assistant chooses.
- Writer's own leaf forms and public acceptance contract already hold the
  per-type rules of writing, so a per-type guide on the Assistant's side
  duplicated them; a skill per deliverable plus one procedure for the rest
  keeps each rule in one place.
- Moving a specialist's leaves out of its `pipeline/` would change the root
  its callers read, and hands subjects stay unique only across that one list
  of roots.

## Do not

- Write a step's know-how into a workflow, or a workflow's steps into a
  technic.
- Put account-, business- or person-specific knowledge into a public skill.
- Add a workflow before its destination and format have decisions of their
  own; until then the domain's entry serves them, or for writing the
  technic's section.
- Copy a technic's or the kernel's text into a workflow.
