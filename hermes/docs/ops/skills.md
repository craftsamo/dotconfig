# Skills: placement, creation and worker approvals

Where each kind of skill lives in the tree, how runtime-created skills are kept
out of the maintained set, how upstream skills are attached, and what a worker
terminal approval lets through. Read it before adding or moving a skill, after
`hermes update`, or when writing a worker playbook.

Part of the Hermes mechanics docs — entry: [`README.md`](../../README.md).

`~/.hermes/skills` and each profile's `skills/` are real machine-local
directories holding one link per tracked entry of this repo
(`pipeline`, `technic`, and the Assistant's domain directories); `learned/`
and Hermes' bookkeeping sit beside those links, never in the repo. Nothing
inside the repo's skill trees is a link. `scripts/validate-profile-skills.py` enforces
the placement rules below. How an
entry skill is loaded at runtime is in [`../topology.md`](../topology.md)
"Entry loading contract"; the maintainer rules for plugin-shipped skills are in
[`../../AGENTS.md`](../../AGENTS.md) "Skills".

## Skill placement

Shared `skills/` holds only `pipeline/` (and, in `~/.hermes/skills`,
the `learned/` Hermes writes); every other skill lives under its profile's
`skills/`.

- **One root pipeline skill per worker**, `<profile>-pipeline` in `pipeline/` (lifecycle +
  capability router, auto-loaded by its operating contract). Entry and leaf
  shapes per profile are in the per-profile docs ([`../profiles/`](../profiles/)).
  Creator's kernel carries its two procedures; its workflows sit at
  `advise/<subject>/` beside `pipeline/`
  ([`../profiles/creator.md`](../profiles/creator.md)).
  Researcher's, Searcher's and Marketer's kernels carry their stages or modes;
  their workflows sit at `<mode>/<deliverable>/` and `<method>/<deliverable>/`
  beside `pipeline/` and load technics (`technic/<source>-evidence`,
  `technic/<platform>-retrieval`, Marketer's `technic/<name>`)
  ([`../profiles/research.md`](../profiles/research.md) "Technics",
  [`../profiles/marketer.md`](../profiles/marketer.md)).
- **Directly selectable leaf technics** sit exactly one directory below
  `skills/technic/` (flat canonical leaves) and are pinned by name. A technic's
  references are modes only when tools, spend class and QA stay the same;
  styles, presets and formats remain references. Creator has no technics: new
  creative capability is a hands leaf ([`../broker.md`](../broker.md)).
  Writer's, Researcher's, Searcher's and Marketer's technics are not directly
  selectable: a workflow names one, and the profile loads it only with that
  workflow ([`../profiles/writer.md`](../profiles/writer.md) "Writer workflows",
  [`../profiles/research.md`](../profiles/research.md) "Technics",
  [`../profiles/marketer.md`](../profiles/marketer.md)).
- **A core agent's skills** sit at `agents/<agent>/skills/workflow/<name>/` and
  `agents/<agent>/skills/technic/<name>/`, and the tree starts without either.
  Searcher and Researcher are built so; when one is added:
  [decision](../decisions/core-agents.md).
- **Writer's workflows** sit at `profiles/writer/skills/<destination>/<format>/`,
  named `<destination>-<format>`: each destination is a directory of Writer's
  skills root, beside `pipeline/` and not inside it. No caller mounts any of
  Writer's skills through `skills.external_dirs`: the Assistant commissions a
  workflow by name and Writer loads it. `install.sh` links each destination like any other entry (design,
  and what a new destination needs:
  [`../profiles/writer.md`](../profiles/writer.md) "Writer workflows").
- **A plugin ships the skill for its own tool** under
  `plugins/<group>/<name>/skills/<skill>/` (`SKILL.md` and `references/`),
  registered as `<plugin>:<skill>` for the profiles in its `SKILLS` table (for
  example `youtube-access:read` for every profile with the `youtube` tool and
  `youtube-access:configure-studio` for the Assistant alone). These are not part of
  any profile's `skills/`, so the validator checks them separately (`plugin
skills=` in its summary) and `skills list` does not show them;
  `skill_view(name="<plugin>:<skill>")` does. Tool mechanics for the Assistant's
  accounts and wallets live there; `technic/` keeps what has no plugin.
- **What the Assistant adds around an account tool is one technic,
  `account-operations`**: what an answer on a card covers, where a write may
  not run, how specialists and files meet the accounts, the routes opened
  on purpose beside a service's tools, and running a project's own scripts
  that call a service's command line. The kernel requires it before the first
  account call in any mode. It restates no plugin skill and is no table of
  which one to load: it tells the Assistant to load the skill the index lists
  for the work, and the kernel keeps no list of examples beside it (a workflow
  still names a plugin skill its own step requires). A rule every holder of
  a tool needs goes into that tool's plugin skill instead.
- **Which home an Assistant text gets** (a technic such as `cron-jobs` or
  `message-reply`, a workflow reference, the kernel or a plugin skill) follows
  the order in [`../profiles/assistant.md`](../profiles/assistant.md)
  "Assistant workflow routing".
- **The Assistant's `assistant-pipeline`** is tracked here like every other
  pipeline: the kernel, its shared lookups (including the workspace layout)
  and its tests live in `pipeline/`, its workflows beside it at
  `<domain>/<destination>/<format>/` (research's at
  `research/<mode>/<deliverable>/`, engineering's at
  `engineering/<verb>/<object>/`, creative's at
  `creative/commission/<subject>/`, marketing's at
  `marketing/<verb>/<object>/`). Only the private technic
  shelf, `config.yaml` and `SOUL.md` live in the overlay (see
  [`tracking.md`](./tracking.md) "Tracked vs ignored"). Its tests
  (`profiles/assistant/skills/pipeline/tests/`) read the private `config.yaml`
  only through an explicit `HERMES_PRIVATE_ROOT`.
- **The Assistant's private technic shelf** holds knowledge that must not be
  public — account names, businesses and people the pipeline routes to by name
  only: the overlay's `hermes/profiles/assistant/skills/technic/` (same flat
  leaf shape as `technic/`), read through one `skills.external_dirs` entry in
  its private `config.yaml`. Never link it into the public `technic/` (its
  names would show in `git status`) and never use an ancestor that also
  contains the kernel or any workflow directory (that indexes it twice; the
  validator checks both). The runtime index
  groups such a leaf under its own name rather than `technic`; loading by name
  is unchanged. The validator checks its shape, its `external_dirs` entry and
  that each name is unique across every source the Assistant reads.
- **`learned/` is never a dispatch or Git ownership surface.** It lives in the
  profile home (`~/.hermes/profiles/<name>/skills/learned/`), outside the
  repository; the validator reads it there.

## Skills

- **Runtime creates land in `learned/`.** Every `config.yaml` sets
  `skills.create_dir: skills/learned` (`HERMES_HOME`-relative,
  validator-enforced), which `skill_manage` consults on every create —
  background review, curator, `/learn`, the `/skills approve` replay, flat or
  `operations[]` call shape — so new skills land at
  `HERMES_HOME/skills/learned/[<category>/]<name>`. The `skill-topology` plugin
  does not do this placement; it only drops a redundant `category: learned`,
  which would otherwise nest `learned/learned/<name>`. The validator accepts one
  category level on every profile, hands included.
- **Runtime edits stay in `learned/` too.** `skill_manage` finds the skill it
  edits by name across every `skills.external_dirs` root, and upstream lets it
  edit whatever it finds — the post-turn background review improves skills in
  place that way. The `skill-topology` plugin resolves each edit (every action
  but `create`, flat or in `operations[]`) with the tool's own lookup and
  refuses it unless the skill lives under the profile's `skills.create_dir`, so
  this repo's trees, the private overlay, the upstream clone and
  `~/.agents/skills` are read-only at runtime. A procedure that no longer fits
  is reported in the reply; a lesson worth keeping is promoted by a person
  ([`tracking.md`](./tracking.md) "Promoting a learned skill").
- **What an agent writes as a skill waits for the person.** Every `config.yaml`
  sets `skills.write_approval: true` (validator-enforced for the root home and
  the agents), so a create, an edit or a delete by `skill_manage` — in a
  conversation, in the review after it, from `/learn` — is stored under the
  home's `pending/skills/` and changes no skill yet; the work that wrote it
  goes on. The person answers in the chat of the agent that wrote it, in the
  Hermes app too: `/skills pending` lists what waits, `/skills diff <id>` shows
  it, `/skills approve <id>` applies it and `/skills reject <id>` drops it.
  Hermes tells nobody what the review left waiting, so the Assistant's
  `pending-skills` job (`scripts/pending-skills.py`) sends one alert each
  morning that lists what waits in every profile, until it is answered, and
  none when nothing waits. A new skill the person accepted stays until they
  remove it: the curator archives unused skills an agent made by itself, not
  one that was accepted. Memory is written without this step
  ([decision](../decisions/skill-writes-wait.md)).
- **Only `skill_manage` writes a home's own skills.** The runtime's file tools
  do not ask that approval, so `skill-topology` refuses `write_file`, `patch`
  and a literal shell write into the `skills/` of any Hermes home. What a
  program run in a terminal writes there is not seen.
- **Bundled skills stay out of the repo.** Seeding is disabled:
  `hermes skills opt-out --remove` writes a `.no-bundled-skills` marker, tracked
  here and linked by `install.sh` so the opt-out reproduces on a fresh machine.
  `skills.external_dirs` points at the agent clone
  (`~/ghq/github.com/NousResearch/hermes-agent/skills`), so bundled skills are
  read in place (read-only, refreshed by `hermes update`).
- **Upstream wiring is `external_dirs`-only.** Official `skills/` libraries
  attach per category directory, `optional-skills/` per individual skill
  directory, pruned via `skills.disabled` (see each profile's `config.yaml`).
  Never run `hermes skills install` — it copies into `~/.hermes/skills`, i.e.
  this repo. The setup-gated candidate backlog is the "Upstream wiring pattern"
  paragraph in [`../topology.md`](../topology.md).
- **Upstream still seeds past the opt-out.** Each gateway launch writes
  `autonomous-ai-agents/DESCRIPTION.md` into the running profile's skill root,
  and an upgrade that changes a bundled skill copies the whole skill in. A lone
  `DESCRIPTION.md` is harmless (ignored, no `SKILL.md`; deleting it only invites
  it back). A seeded `SKILL.md` fails `validate-profile-skills.py` with
  `unexpected skill root`. So **after every `hermes update`**, run the validator
  and delete any seeded category directory under `profiles/*/skills/`: a real
  directory, not a link into this repo. Keep every link the installer placed
  (each tracked top-level directory of the profile's `skills/`: `pipeline`,
  `technic`, and the Assistant's domain directories) and `learned`; the
  deleted skills stay readable via `skills.external_dirs`.
- **Private and shared stores.** The data-skill cluster of the private working
  area lives in the private overlay and is read through `skills.external_dirs`
  as `~/ghq/github.com/craftsamo/private-dotconfig/hermes/skills`. HyperFrames / `media-use` playbooks and
  the curated `media-craft-*` skills are read from `~/.agents/skills` via
  `external_dirs`, never copied or linked into a profile
  ([`../../AGENTS.md`](../../AGENTS.md) "Skills"). A fresh machine needs
  `hyperframes skills update` before Creator can load them.

## Worker terminal approvals

Worker sessions cannot answer an approval prompt — a flagged command just
fails: `approvals.mode: manual` reaches EOF, denies, and the tool returns
`status: "blocked"`.

- **The guard reads only the outer command**, never inside a script. These pass:
  `./scripts/x.sh`, `bash x.sh`, `python3 script.py`, `opencode run`,
  `npx hyperframes …`, `ffmpeg`, `git commit`, non-force `git push`,
  `gh pr create`, `xurl`.
- **What trips it:** inline interpreters (`bash -c`, `python3 -c`, `node -e`),
  `find -delete`, `chmod +x … && ./…`, recursive `rm -rf`, `git reset --hard`,
  `git clean -f`, force push. Write worker playbooks around scripts and wrapper
  CLIs, never inline one-liners.
- **`command_allowlist` holds no command, on purpose.** It is the escape hatch (exact
  match or fnmatch glob against the whole command; skipped when the command
  contains `&&` `|` `>` `;`), and allowing e.g. `bash -c *` would reopen exactly
  what the guard exists to catch. It also holds the answers a person keeps for
  a plugin's cards (`plugin_rule:…`), which match no command: Engineer's private
  config keeps those of the OpenCode tools
  ([`../opencode-tools.md`](../opencode-tools.md) "Cards").
- The hardline floor (`rm -rf /`, `$HOME`, system dirs) blocks regardless.
