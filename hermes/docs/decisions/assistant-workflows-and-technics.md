# A workflow holds the steps; a technic holds how to do one well

Status: in force
Owner doc: docs/profiles/assistant.md "Assistant workflow routing"; the
Assistant's technic shelf (`profiles/assistant/skills/technic/`)

## Decision

The Assistant's skills are of three kinds, kernel, workflow and technic; the
hands' are leaves, and Writer's are workflows, its kernel and its technics.
Each kind has one home and one naming rule:

| Kind     | Holds                                                                                                                                                            | Lives at                                                                                                      | Named                                                                                                                                                      |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Kernel   | the lifecycle every request shares: Chat whole, and what every domain shares in Plan, Execute and QA                                                             | the Assistant's `pipeline/`                                                                                   | `assistant-pipeline`                                                                                                                                       |
| Workflow | one deliverable from planning to handoff: its steps, who does each, and which technic each step uses; Writer's holds one deliverable's rules for every operation | the Assistant's `<domain>/<destination>/<format>/`; Writer's `<destination>/<format>/` beside its `pipeline/` | `<destination>-<format>`; research, engineering, creative and marketing: `<verb>-<object>` (creative: `commission-<subject>`; marketing: Marketer's names) |
| Technic  | how to do one step well, for every workflow that has the step                                                                                                    | the Assistant's `technic/<name>/`, or its private shelf; Writer's `technic/<name>/`                           | what it does (`writer-commissioning`, `x-draft-post`)                                                                                                      |
| Leaf     | one form of a hands specialist's work                                                                                                                            | the specialist's `pipeline/<subject>/<verb>/`                                                                 | `<verb>-<subject>`                                                                                                                                         |

- In the Assistant, every domain is workflows: its kernel selects the
  workflow the index lists for the deliverable (engineering, creative,
  writing, research and marketing; creative by hands subject, marketing by
  Marketer's workflow). Each domain's shared procedure is a technic
  (`engineering-commissioning`, `creative-commissioning`,
  `writer-commissioning`, `research-commissioning`,
  `marketing-commissioning`). Where the kernel names a start for what no
  workflow covers, it is a section of that technic: writing's own writing (a
  deliverable no Writer workflow serves is written by the Assistant itself, in
  its own turn; no Writer commission applies), creative's choosing the
  conversation, marketing's Plan.
- Marketing's workflows mirror Marketer's
  ([Assistant workflow routing](../profiles/assistant.md#assistant-workflow-routing)),
  so the Assistant's side of a Marketer deliverable has one place. A Marketer
  workflow and its Assistant workflow land together, even before the
  Assistant's has rules of its own.
- A creative workflow is named `commission-<subject>`: the hands' leaves are
  `<verb>-<subject>` with the verbs create, generate, edit, source and
  analyze, and the Assistant's workflow and a hands leaf appear in one skill
  index, so the verb `commission` tells them apart.
- A workflow names its technics by skill name and never copies them: finding
  a topic is a step of a workflow; knowing where one account's topics come
  from is a technic.
- What concerns a private account, business or person is a technic on the
  private shelf; the workflow stays public and names it only.
- Commissioning Writer (the brief, units, the resident session, the
  requester's acceptance contract in its `references/acceptance/` and the
  revision budget) is the Assistant's technic `writer-commissioning`, the same
  for every writing workflow; it also holds the procedure for a deliverable
  no Writer workflow serves, which the Assistant writes itself.
- What an article needs whatever its destination (choosing the Writer
  workflow and operation, the decisions for new or existing text, reference
  examples, acceptance of the actual text, the unit loop and the handoff of a
  source draft) is the technic `article-commissioning`, which each article
  workflow loads beside `writer-commissioning`; the workflow holds what its
  destination adds.
- The hands specialists keep their leaves in `pipeline/`, the one
  `skills.external_dirs` root their callers read. Writer has no `pipeline/`
  leaves and no caller mounts it: a Writer job is commissioned as Writer's
  `<destination>-<format>` workflow with the operation write, edit or analyze,
  and Writer's kernel loads that workflow
  ([Writer workflows](../profiles/writer.md#writer-workflows)).
- Saving an approved package as an unpublished draft on a service, when the
  user asks for one, is the technic `service-drafts`; it holds the consent, the
  route per destination, the proof of the save and the report, and the service
  drafts rules.
- A Writer workflow names a technic for what its destination's formats share:
  how GitHub renders a reference is one fact for an issue and for a pull
  request. Writer loads the technic with the workflow that names it and never
  selects it on its own.

## Why

- An entry per domain and mode held every type of the domain in one file and
  its references. (Entries were one domain in one mode, `plan-<domain>` and
  `execute-<domain>`.) A skill per deliverable grows its own steps and technics
  without touching the others, and the user asks for work by deliverable
  ("an X post").
- A step recurs across deliverables (commissioning Writer, saving a draft in
  the browser). As a technic it has one text, and after a compaction it is
  reloaded by name, which a reference cannot be.
- A save the user asks for ends deliverables of several kinds, not only a
  marketing job's. Held by the marketing Execute entry, an article's save (note,
  Zenn, Substack) ran through a marketing step and could be reloaded after a
  compaction only through that entry's name; as a technic it has one text, reloaded by its own
  name, as the bullet on recurring steps says.
- The two marketing entries held what every marketing job shares and one short
  pointer per Marketer workflow. Marketer grows by workflow like the other
  specialists; mirrored, each of its workflows has a place on the Assistant's
  side, as research mirrors Researcher and Searcher, while the shared part is
  one technic.
- The decisions, references and acceptance every article needs do not depend
  on its destination. Held by each article workflow they would drift apart;
  as one technic they have one text, and a new destination adds only its own
  decisions and handoff.
- Creative's entries held every subject's guide and commissioning in one Plan
  file and one Execute file with a reference per subject. A workflow per hands
  subject holds that subject's guide and commissioning together and mirrors
  the hands' own cut, so a new subject adds one Assistant workflow and copies
  none of the shared procedure; what the subjects share (reference research,
  UI design, inspection, media operations) is one technic with one text.
- Destination before format puts a destination's formats together in the
  skill index (`writing/x:`), where the Assistant chooses.
- Writer's workflows hold the per-deliverable rules of writing, so a per-type
  guide on the Assistant's side duplicated them; a skill per deliverable plus
  one procedure for the rest keeps each rule in one place.
- One Writer workflow per deliverable, applied with the kernel's procedure
  for the operation, keeps a deliverable's rules in one file rather than one
  per operation, and lines up with the Assistant's workflow for that
  deliverable.
- The requester's acceptance contract belongs to the requester: it lives with
  the Assistant's `writer-commissioning`, which judges the result, and Writer
  needs no mount from its caller to be commissioned.
- Moving the hands' leaves out of their `pipeline/` would change the root
  their callers read, and hands subjects stay unique only across that one list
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
  own; until then the domain's technic serves them (for writing, the
  Assistant's own writing under its section). Marketing's mirror of Marketer
  is the exception: each Marketer workflow has its Assistant workflow.
- Copy a technic's or the kernel's text into a workflow.
- Commission Writer for a deliverable none of its workflows serves.
- Put one deliverable's rule into a Writer technic, or a rule its workflows
  state with different force.
