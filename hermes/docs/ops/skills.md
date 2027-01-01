# Skills: where they lie, and who writes them

Where each kind of skill lies, how the ones an agent writes itself are kept out of
the maintained set, how upstream skills are attached, and what becomes of a command
that nobody can approve. Read it before adding or moving a skill, or after
`hermes update`.

Part of the Hermes mechanics docs — entry: [`README.md`](../../README.md).

`~/.hermes/skills` and each agent's `skills/` are real machine-local directories.
They hold one link per tracked skill, of this repo and of the overlay; `learned/`
and Hermes' bookkeeping sit beside those links, never in a repository. Nothing
inside the repo's skill trees is a link. `scripts/validate-profile-skills.py`
enforces the placement rules below. The maintainer rules for the skills that plugins
ship are in [`../../AGENTS.md`](../../AGENTS.md) "Skills".

## Skill placement

- **An agent starts without a skill and earns each one.** A tracked one lies at
  `agents/<agent>/skills/workflow/<name>/` or `agents/<agent>/skills/technic/<name>/`,
  here or in the overlay. When one is added and which of the two it is:
  [decision](../decisions/core-agents.md).
- **A plugin ships the skill for its own tool** under
  `plugins/<group>/<name>/skills/<skill>/` (`SKILL.md` and `references/`),
  registered as `<plugin>:<skill>` for the agents that can do what it describes (for
  example `hyperliquid-access:read` for every agent with the tool and
  `hyperliquid-access:trade` for the plugin's owner alone). These are not part of
  any agent's `skills/`, so the validator checks them separately (`plugin skills=`
  in its summary) and `skills list` does not show them;
  `skill_view(name="<plugin>:<skill>")` does.
- **What an agent adds around a tool stands in its contract**: what an answer on a
  card covers, where a write may not run, when it is called done. A rule every
  holder of a tool needs goes into that tool's plugin skill instead.
- **`learned/` is never a Git ownership surface.** It lies in the home
  (`~/.hermes/profiles/<agent>/skills/learned/`), outside the repository; the
  validator reads it there.

## Skills

- **Runtime creates land in `learned/`.** Every `config.yaml` sets
  `skills.create_dir: skills/learned` (`HERMES_HOME`-relative,
  validator-enforced), which `skill_manage` consults on every create —
  background review, curator, `/learn`, the `/skills approve` replay, flat or
  `operations[]` call shape — so new skills land at
  `HERMES_HOME/skills/learned/[<category>/]<name>`. The `skill-topology` plugin
  does not do this placement; it only drops a redundant `category: learned`,
  which would otherwise nest `learned/learned/<name>`. The validator accepts one
  category level.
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
  `pending-writes` job (`scripts/pending-writes.py`) sends one alert each
  morning that lists what waits in every profile, until it is answered, and
  none when nothing waits. A new skill the person accepted stays until they
  remove it: the curator archives unused skills an agent made by itself, not
  one that was accepted. Memory is written without this step, but for what that
  review would correct or remove, which the alert lists too
  ([memory.md](memory.md) "The alert",
  [decision](../decisions/skill-writes-wait.md)).
- **Only `skill_manage` writes a home's own skills.** The runtime's file tools
  do not ask that approval, so `skill-topology` refuses `write_file`, `patch`
  and a literal shell write into the `skills/` of any Hermes home. What a
  program run in a terminal writes there is not seen.
- **The front matter of a `SKILL.md` lies whole in its first 4,000 characters.**
  The runtime's catalog reads no more of a file than that, and gives a skill whose
  front matter it cannot read there the name of its folder and no description. So a
  new skill is looked up under its name once it is linked.
- **A chat keeps the skills it started with.** `/reload skills` looks again and
  tells that chat what was added and removed; its first prompt stays as it was. How a
  new or changed skill is found is therefore checked in a fresh chat too.
- **Bundled skills stay out of the homes.** Seeding is disabled:
  `hermes skills opt-out --remove` writes a `.no-bundled-skills` marker, tracked
  here and linked by `install.sh` so the opt-out reproduces on a fresh machine.
- **Upstream skills are read in place.** One attaches through `skills.external_dirs`,
  which names its directory in the agent clone
  (`~/ghq/github.com/NousResearch/hermes-agent/skills`, or `optional-skills/`), and
  `hermes update` refreshes it; a category directory brings all that is in it, less
  what `skills.disabled` names. The root home reads one, `hermes-agent`, and no agent
  reads any. Never run `hermes skills install`: it copies into `~/.hermes/skills`.
- **Upstream still seeds past the opt-out.** Each gateway launch writes
  `autonomous-ai-agents/DESCRIPTION.md` into the running profile's skill root,
  and an upgrade that changes a bundled skill copies the whole skill in. A lone
  `DESCRIPTION.md` is harmless (no `SKILL.md`; deleting it only invites it back).
  A seeded skill is one more skill in that agent's catalog, and no check looks for it.
  So **after every `hermes update`** delete any seeded category directory under
  `~/.hermes/skills/` and `~/.hermes/profiles/*/skills/`: a real directory, not a link.
  Keep every link the installers placed, and `learned`.
- **The stores of other tools are not the agents'.** `~/.agents/skills` (HyperFrames
  and `media-use`, the curated `media-craft-*`) serves the other CLIs; no agent reads
  it, and nothing of it is copied or linked into a home
  ([`../../AGENTS.md`](../../AGENTS.md) "Skills").

## Commands nobody can approve

A shell in macOS's sandbox asks for nothing: what it may reach is its limit
([`plugins.md`](./plugins.md) "Shell and files of an agent that makes files", "Shell of
the agent that changes code"). The terminal of the runtime itself, which the Assistant
and the root home have, asks the person about a command that its guard flags
(`approvals.mode: manual`). Where nobody can answer, such a command just fails: the
tool returns `status: "blocked"`.

- **The guard reads only the outer command**, never inside a script. These pass:
  `./scripts/x.sh`, `bash x.sh`, `python3 script.py`, `ffmpeg`, `git commit`, a
  `git push` that is not forced, `gh pr create`.
- **What trips it:** inline interpreters (`bash -c`, `python3 -c`, `node -e`),
  `find -delete`, `chmod +x … && ./…`, recursive `rm -rf`, `git reset --hard`,
  `git clean -f`, a forced push. What has to run where nobody can answer is a script or
  a program, never an inline one-liner.
- **`command_allowlist` holds no command, on purpose.** It is the escape hatch (exact
  match or fnmatch glob against the whole command; skipped when the command
  contains `&&` `|` `>` `;`), and allowing e.g. `bash -c *` would reopen exactly
  what the guard exists to catch. It also holds the answers a person keeps for
  a plugin's cards (`plugin_rule:…`), which match no command.
- The hardline floor (`rm -rf /`, `$HOME`, system dirs) blocks regardless.
