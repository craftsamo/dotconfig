# Tracking: what is in Git and how a profile is adopted

What the repo tracks and ignores under `hermes/`, who owns each kind of skill
directory, how a named profile is moved into the repo, and why `cron/` stays
out. Read it before adding a file, a profile or a skill to the tree, or when
`git status` shows something unexpected.

Part of the Hermes mechanics docs — entry: [`README.md`](../../README.md).

## Tracked vs ignored

**Tracked:** root `config.example.yaml` / `mcp.json` / `.no-bundled-skills`; per agent
(`agents/<agent>/`) `config.example.yaml`, `skills/`, `scripts/`, `cron.d/` and
`webhook.d/`; every `SOUL.example.md`; the tables of `agents/` (ownership, memory);
`plugins/` source; `launchd/`; `engines/`; `scripts/`; docs.

**Not here at all:** everything Hermes writes. `~/.hermes` and each profile home
are real machine-local directories holding links into this tree
([`README.md`](../../README.md) "Symlinks"), so runtime state (`auth.json`,
`memories/`, `sessions/`, `state.db*`, `cron/`, …), the real `config.yaml` and
`SOUL.md` (links an overlay made, or seeds of the examples), `learned/` and the
skill bookkeeping (`.usage.json*`, `.curator_*`, `.hub/`, seeded categories), a
profile's `adhoc/` scripts, its own `cron.d/` and `webhook.d/` directories, the
wrappers the syncs generate and the root home's `webhook_subscriptions.json` all
land beside the links, outside the repository.

**Ignored** (see [`.gitignore`](../../../.gitignore)): the runtime-state names
above, as a safety net for a `HERMES_HOME` pointed at this tree by mistake;
`**/__pycache__/`, `*.pyc` (Python writes bytecode beside the real source).
Engine runtimes are not in the tree: `~/.hermes/local/` (`HERMES_LOCAL`)
holds them. A plugin's private data is read from
`~/.hermes/plugin-data/<plugin>/`, never beside the source. Never commit
secrets, state or host-rendered plists (`~/Library/LaunchAgents/…`).

**Who owns a skill follows from where it lies.** What is in
`agents/<agent>/skills/`, here or in the overlay, is maintainer-owned and
tracked normally. What must stay private is not tracked here, the real
`config.yaml` and `SOUL.md` files included; an overlay may keep it. What an
agent learns by itself lies in `skills/learned/` of its home and in no
repository. Never use `skip-worktree` for managed skills: their changes must
remain visible in `git status`.

**Promoting a learned skill** is an explicit review step: settle what waits for
it first (`/skills pending` in that agent's chat; an accepted edit is applied to
whatever the name resolves to then, the promoted copy included), review it, move
the complete package from `learned/` into `agents/<agent>/skills/`, here or in the
overlay when it must stay private, pin an agent-created source
against curator writes with `hermes -p <agent> curator pin <name>`, then
commit it normally and run `install.sh`, which links it into the home. Move,
never copy: the same name in `learned/` and the tree makes `skill_view`
refuse it as ambiguous.

## Profiles

Named profiles live under `~/.hermes/profiles/<name>/` — each its own
`HERMES_HOME` with its own `config.yaml` / `SOUL.md` / `skills/` / `cron/` /
state. The alias `~/.local/bin/<name>` is a wrapper that runs
`exec hermes -p <name> "$@"` — **bare `hermes`**, so it still starts through
keystow; the keys it receives are in [`install.md`](install.md) "Secrets mechanics". The
default profile is `~/.hermes` itself. Roster and roles: [`../../agents/README.md`](../../agents/README.md) "Roster".

### Tracking a profile

Because `hermes profile create` writes **real** files into
`~/.hermes/profiles/<name>/` and `link()` never replaces a real file, move the
tracked ones into the repo (clearing the real files) before linking:

1. `hermes profile create <name>` — seeds state + the
   `~/.local/bin/<name>` alias. The agent's description is not given here: the
   installer writes it from `agents/ownership.yaml` (step 3).
2. Stop bundled-skill seeding:
   ```sh
   hermes -p <name> skills opt-out --remove --yes
   ```
3. Move the version-controllable files into the repo (skip any that don't exist):
   ```sh
   mkdir -p ~/ghq/github.com/craftsamo/dotconfig/hermes/agents/<name>/skills
   mv ~/.hermes/profiles/<name>/mcp.json \
      ~/ghq/github.com/craftsamo/dotconfig/hermes/agents/<name>/
   mv ~/.hermes/profiles/<name>/skills/<skill> \
      ~/ghq/github.com/craftsamo/dotconfig/hermes/agents/<name>/skills/
   ```
   `skills/` itself stays in HOME (`learned/` lives there). Commit a
   `SOUL.example.md` persona template and move the real `SOUL.md` into the private
   overlay (`hermes/agents/<name>/SOUL.md` there). Commit the config as
   `config.example.yaml` and move the real `config.yaml` into the overlay
   likewise: tests, the validator and a fresh machine read the example. Give the
   agent its row in `agents/ownership.yaml`, from which the installer writes its
   `profile.yaml`.
4. Leave `skills.external_dirs` empty in that profile's `config.yaml`: the
   agents mount no external skill folder.
5. `./install.sh` (which runs the overlay's) — the `[hermes]` loop now links
   them (no WARN).

State (`memories/`, `sessions/`, `state.db*`, `cron/`, …) stays in
`~/.hermes/profiles/<name>/` — never moved, never tracked. What lasts of a memory
is an entry of `agents/user.yaml` or `agents/memory.yaml`, here or in the overlay
([memory.md](memory.md)), and the file in the home stays the agent's. A new profile needs
its `platforms` and toolset entries (the single host gateway serves every
profile directory; there is no allowlist, and no profile receives messaging bot
names from `scripts/keystow-env.sh`).

### Caveats

- **Order matters / "already installed".** The link must exist _before_
  Hermes writes a real file. If real files already exist (a named profile, or a
  `~/.hermes/` set up before this repo), `install.sh` won't replace them — use
  the move-then-`install.sh` adoption above. Hermes itself runs fine either way;
  only the link tracking is affected. A profile's `scripts/` is the one
  directory of copies: edit the repo file and re-run `install.sh`; an edit made
  in HOME is overwritten by the next run.
- **Background / launchd processes** may start with a restricted `PATH`.
  A launchd service sets its `PATH` explicitly; the multiplex launcher starts the
  gateway through `scripts/keystow-env.sh run gateway -- …`; any other service
  brings its own credential setup.

## Cron

`~/.hermes/cron` (and each profile's) is a real machine-local directory this
repo neither links nor tracks; Hermes creates it and owns every file in it
(`jobs.json`, run output, locks, the execution database). Definition and
run-state share one file, so tracking `jobs.json` meant constant churn. The
rule never to re-link it or re-add it with `skip-worktree`, and why, is in
[`../../AGENTS.md`](../../AGENTS.md) "Repository and install".

- A missing `jobs.json` is read as **zero jobs, silently**, and nothing
  recreates it on its own — back it up before touching that directory. What does
  recreate the tracked jobs is `install.sh`: every job worth keeping is an
  `agents/<agent>/cron.d/<name>/` directory in this repository or an overlay,
  and `scripts/cron-sync.py` derives `jobs.json` from the links `install.sh`
  places ([cron.md](cron.md)). A job's definition is never a `hermes cron
  create` command quoted in a header or a README.
- A profile's own jobs are real directories beside those links, written
  through `cron-sync add`; the wrappers cron-sync generates land in
  `profiles/*/scripts/cron/` in HOME, outside the repository. Promoting a
  local job into a repository is the same move as for a learned skill
  ([cron.md "Public, private, local"](cron.md#public-private-local)).
- An inbound webhook route follows the same shape: `agents/<agent>/webhook.d/<name>/`,
  derived by `scripts/webhook-sync.py` into the root home's
  `webhook_subscriptions.json`, which is never tracked (it is the runtime's
  store and may hold a route's own secret) ([webhook.md](webhook.md)).
