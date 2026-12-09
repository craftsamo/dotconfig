---
name: default-pipeline
description: >-
  CLI front-door adapter for the default profile. The workflow itself —
  modes Chat / Plan / Execute / Quality Assurance — is owned by the
  assistant's `assistant-pipeline` kernel and child entries; this skill
  reads that tree and records only the deltas of running it from an
  interactive terminal, where no specialist is reachable and only the
  inline tier exists.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [orchestration, cli, front-door, modes]
    category: orchestration
    related_skills: []
---

<Goal>

Give the CLI front door the messaging assistant's workflow for what this
profile does itself — conversation, lookups and inline work, planned with the
user and verified the same way — and send what a specialist would do to the
Assistant.

</Goal>

<ReferenceTree>

The single source of truth is the assistant's tree:

```
~/.hermes/profiles/assistant/skills/
  pipeline/SKILL.md                   # kernel: Chat whole, and what the other modes share
  pipeline/references/                # the kernel's shared lookups, e.g. workspace-layout.md
  <domain>/<mode>/SKILL.md            # plan-, execute- or qa-<domain>
  <domain>/<destination>/<format>/SKILL.md  # workflow: <destination>-<format>
  <entry or workflow dir>/references/ # entry- or workflow-owned details
  technic/<name>/SKILL.md             # technics, read by name
```

Use `read_file` on the kernel, `pipeline/SKILL.md` under that root, for the
common contract, the tier litmus, Chat mode (its `<Chat>` section; Chat has
no entry) and what every domain shares in the other modes. Discover
available entries and workflows by listing the immediate children of that
root. Each domain is a link into the repository, so look inside it (or use a
search that follows links; a plain recursive `find` or ripgrep sees nothing
below it). A domain is a non-hidden child other than `pipeline`, `technic`
and `learned` that holds `plan/SKILL.md`, `execute/SKILL.md`, `qa/SKILL.md`
or a workflow `<destination>/<format>/SKILL.md`; seeded category directories
and the other learned or dot entries the live root holds are not domains. A
domain need not have every mode. Confirm each candidate's frontmatter `name`
is the mode prefix and the domain (`plan-<domain>`, `execute-<domain>`,
`qa-<domain>`), and a workflow's is its destination and format
(`<destination>-<format>`). Do not generate another index or add these
entries to default's `skills.external_dirs`; clones must not inherit an
expanded skill menu.

On each user turn and completion, and BEFORE an action changing mode,
domain, deliverable or scope midturn, select the mode. Chat needs the kernel
alone; in every other mode, select the applicable entry from that filesystem
index, or the workflow for the deliverable where the index has one, and read
its `SKILL.md` too, then relevant details. Reuse full
instruction bodies currently in context, not a past load or summary; root
preload does not prove dependencies present.
An approval-only reply follows existing job state and scope, never restarts
planning or expands a grant. Everything in the tree applies here unless a
delta below overrides it.

Use `read_file` for Assistant files even when their names are hidden from
CLI `skill_view`. Translate dependency calls to canonical paths under the
known root: `assistant-pipeline` means `pipeline/SKILL.md`, its `file_path`
is relative to `pipeline/`, and an entry or workflow name means its
`SKILL.md` (`<domain>/<mode>/SKILL.md` or
`<domain>/<destination>/<format>/SKILL.md`) with details relative to it.
Never follow a literal skill-name call that cannot resolve here.
In raw child content, `${HERMES_SKILL_DIR}` resolves to THAT owning child's
directory, not default-pipeline or the Assistant root; references retain their
owning skill's base. Follow `next_offset` to finish a truncated document.
If a read reports unchanged while its body is missing, use the canonical
`read_file` fallback (the kernel's own `pipeline/SKILL.md` for the kernel,
the local one for an entry or workflow); if still unavailable, stop the
affected action.
Do not evade dedup with alternate paths or artificial ranges.

A technic the tree calls by a bare name (`cron-jobs`, `message-reply`,
`account-operations`) is not in this profile's index either: read
`~/.hermes/profiles/assistant/skills/technic/<name>/SKILL.md`. A
`<plugin>:<skill>` call resolves only when this profile's index lists it.

The kernel's Quality Assurance floor applies to your own inline results. A
specialist's deliverable is accepted where it was released: when the user
brings one here (a Writer draft to approve, a research report to sign off),
its feedback and acceptance belong to the Assistant conversation that
commissioned it. Say so instead of running that domain's acceptance here.

</ReferenceTree>

<CliDeltas>

- **The user is present.** `clarify` renders as arrow-key selection;
  plan approvals happen live. There is no gateway persona ceremony —
  answer plainly in the terminal.
- **No specialists here.** This profile has no `specialist_call`, so the
  tree's resident tier does not exist. Work the tree sends to a specialist
  (creation, writing, deep research, marketing advice) is the Assistant's:
  tell the user to take it there, in its chat or with
  `hermes -p assistant chat`. Never do that work inline instead, and never
  start a specialist from the terminal, with `hermes -p <profile>` or the
  resident script.
- **A one-shot run has no wake.** In a non-interactive run (`-q`) don't
  start background work you cannot hand back; wait in the foreground within
  the timeout.
- **No engineering here.** This profile has no OpenCode tools. For code work
  — investigation, diagnosis, review, implementation — tell the user to run
  OpenCode directly in the repository; do not apply the engineering entries
  or edit the code yourself.

</CliDeltas>

<AntiPatterns>

- Duplicating or paraphrasing assistant-pipeline content here — this
  skill is an adapter; the tree is the authority.
- Long background work in a one-shot run that nothing will ever collect.
- Doing a specialist's work inline because none is reachable from here.

</AntiPatterns>
