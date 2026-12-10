# A workflow holds the steps; a technic holds how to do one well

Status: in force
Owner doc: docs/profiles/assistant.md "Assistant entry routing"; the
Assistant's technic shelf (`profiles/assistant/skills/technic/`)

## Decision

The Assistant's skills are of four kinds; a specialist's are leaves, and
Writer's also workflows and technics. Each kind has one home and one naming
rule:

| Kind     | Holds                                                                                                                                                            | Lives at                                                                                                      | Named                                                 |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| Kernel   | the lifecycle every request shares: Chat whole, and what every domain shares in Plan, Execute and QA                                                             | the Assistant's `pipeline/`                                                                                   | `assistant-pipeline`                                  |
| Entry    | one domain in one mode                                                                                                                                           | the Assistant's `<domain>/<mode>/`                                                                            | `<mode>-<domain>` (`plan-`, `execute-`, `qa-`)        |
| Workflow | one deliverable from planning to handoff: its steps, who does each, and which technic each step uses; Writer's holds one deliverable's rules for every operation | the Assistant's `<domain>/<destination>/<format>/`; Writer's `<destination>/<format>/` beside its `pipeline/` | `<destination>-<format>`                              |
| Technic  | how to do one step well, for every workflow or entry that has the step                                                                                           | the Assistant's `technic/<name>/`, or its private shelf; Writer's `technic/<name>/`                           | what it does (`writer-commissioning`, `x-draft-post`) |
| Leaf     | one form of a specialist's work                                                                                                                                  | the specialist's `pipeline/<subject>/<verb>/`                                                                 | `<verb>-<subject>`                                    |

- In the Assistant, a domain cut by deliverable has workflows: its kernel
  selects the workflow the index lists for the deliverable's destination and
  format, and the domain's entries serve what no workflow covers. Writing is cut entirely by
  deliverable and has no entries: the section of `writer-commissioning` for
  a deliverable no workflow covers serves it. The other domains keep their
  entries, which still serve what no workflow covers.
- A workflow names its technics by skill name and never copies them: finding
  a topic is a step of a workflow; knowing where one account's topics come
  from is a technic.
- What concerns a private account, business or person is a technic on the
  private shelf; the workflow stays public and names it only.
- Commissioning Writer (the brief, units, the resident session, acceptance
  against Writer's contract and the revision budget) is the Assistant's
  technic `writer-commissioning`, the same for every writing workflow; it also
  holds the procedure for writing no workflow covers.
- What an article needs whatever its destination (choosing the leaf, the
  decisions for new or existing text, reference examples, acceptance of the
  actual text, the unit loop and the handoff of a source draft) is the
  technic `article-commissioning`, which each article workflow loads beside
  `writer-commissioning`; the workflow holds what its destination adds.
- The specialists keep their leaves in `pipeline/`, the one
  `skills.external_dirs` root their callers read. Writer adds workflows beside
  it, which callers never read; a Writer leaf loads its workflow where it
  would read that option's reference
  ([Writer workflows](../profiles/writer.md#writer-workflows)).
- A Writer workflow names a technic for what its destination's formats share:
  how GitHub renders a reference is one fact for an issue and for a pull
  request. Writer loads the technic with the workflow that names it and never
  selects it on its own.

## Why

- An entry per domain and mode held every type of the domain in one file and
  its references. A skill per deliverable grows its own steps and technics
  without touching the others, and the user asks for work by deliverable
  ("an X post").
- A step recurs across deliverables (commissioning Writer, saving a draft in
  the browser). As a technic it has one text, and after a compaction it is
  reloaded by name, which a reference cannot be.
- The decisions, references and acceptance every article needs do not depend
  on its destination. Held by each article workflow they would drift apart;
  as one technic they have one text, and a new destination adds only its own
  decisions and handoff.
- Destination before format puts a destination's formats together in the
  skill index (`writing/x:`), where the Assistant chooses.
- Writer's own leaf forms and public acceptance contract already hold the
  per-type rules of writing, so a per-type guide on the Assistant's side
  duplicated them; a skill per deliverable plus one procedure for the rest
  keeps each rule in one place.
- Per-operation copies of a destination's rules restate the same facts in
  three files per format. One Writer workflow per deliverable keeps them in
  one place, states once only what every operation says alike, and lines up
  with the Assistant's workflow for that deliverable.
- Moving a specialist's leaves out of its `pipeline/` would change the root
  its callers read, and hands subjects stay unique only across that one list
  of roots.
- Writer has one domain, so a domain level above the destination told nothing
  apart: its workflows sit at `<destination>/<format>/`, and its skill index
  lists each under its destination. The Assistant keeps the domain level,
  where the domain decides the commissioning rules and what serves a
  deliverable no workflow covers.
- A destination's formats share facts about the destination itself. Stated in
  each Writer workflow they drift apart; as a technic they have one text,
  which holds only what those workflows would state alike.
- A convention two runtimes need has a home in each, since a Hermes profile
  and an OpenCode run read only their own skills: Writer's pull request
  workflow restates the pull request convention of the OpenCode `pullrequest`
  skill, and a test holds their structure equal
  ([Writer document family](../profiles/writer.md#writer-document-family)).

## Do not

- Write a step's know-how into a workflow, or a workflow's steps into a
  technic.
- Put account-, business- or person-specific knowledge into a public skill.
- Add a workflow before its destination and format have decisions of their
  own; until then the domain's entry serves them, or for writing the
  technic's section.
- Copy a technic's or the kernel's text into a workflow.
- Copy a leaf's form, Procedure, QA or Report into a Writer workflow.
- Put one deliverable's rule into a Writer technic, or a rule its workflows
  state with different force.
