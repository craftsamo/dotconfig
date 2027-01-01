# The sources of the agents, and trying a change of them

Hermes design docs — index: [`../PROFILES.md`](../PROFILES.md). The team
itself: [`README.md`](README.md).

A change that has to be seen running before it is live is tried in a staging root
of its own.

## The tree

- `hermes/agents/<agent>/` holds the sources of one agent:
  `config.example.yaml`, `SOUL.example.md`, and where it has any `skills/`,
  `scripts/`, `cron.d/` and `webhook.d/`. An overlay may mirror this layout in
  its own `hermes/agents/<agent>/`.
- Both installers build the homes under `~/.hermes/profiles/` from it
  ([`../README.md`](../README.md) "Symlinks"). The live gateway serves
  an eligible home that appears there (a valid name with a `config.yaml` or
  `profile.yaml`) within 30 seconds.
- Each agent's `profile.yaml` is a file of its own home, not a link: the
  Webapp's agent editor writes it, so a link would write into this repository.
  It carries `ui_meta.hermes-bots` with the agent's title and description,
  which is also the managed-install marker `message_agent` needs;
  `agent.bot_mode_protocol` stays on in every agent. A role is changed in the
  table ([`ownership.yaml`](ownership.yaml)), not in the app: every install
  writes an absent file and gives an existing one the table's title,
  description and `description_auto: false`, over an edit made there, keeping
  every other key (`scripts/team-profile-meta.py`). The root home's file is
  `install.sh`'s alone. The roster shows `<title> — <description>` up to 160
  characters, so a longer row is refused.
- Shared code (plugins, scripts, the validator) lands on `main` and is live at
  once, so a change keeps what the live configurations rely on, or comes in a pair
  with the change of them. Who owns a plugin's writes is the configuration's to say
  ([plugins](../docs/ops/plugins.md#owner-of-a-single-writer-plugin)).
- The scripts and the tests reach the sources through one setting
  (`scripts/source_tree.py`), so no path spells the directory name.
- The validator checks every agent's configurations against the
  ownership table and for the guards every home needs, what Git holds of every
  agent's skills, and those skills themselves, the overlay's included:
  frontmatter, no links, no entry in both trees (the staging root links whole
  entries, so the overlay's would hide the public one), names unique with the
  skills under its `skills.external_dirs`, and every `skill_view` and
  `skills.auto_load` entry resolving for that agent under each of its
  configurations, and relative links staying inside its skills. A plugin
  skill resolves through the plugin's own audience and owner setting, asked in
  a process of its own (`scripts/plugin_audience.py`), over the plugins and
  pinned packages the staging root gives the agent (the overlay's win at the
  same place). A skill name two external skills share, a plugin at two places
  and a package in both manifests are reported. A relative `skills.external_dirs`
  entry resolves against the agent's directory in the tree (`../<agent>/skills/<skill>`
  is a skill of that agent), as the runtime resolves it against the agent's home; one
  that leaves the team directory is reported.

## The staging root

The team is tried in a separate Hermes root on this Mac, which Hermes Mobile
reaches as a second connection. Upstream starts a second root as another
tenant of the machine; this one is set up so that it cannot touch the live
root's homes, listeners or routines.

| Part          | Staging root                                                                                                                                                                                                  |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Home          | `~/.hermes-staging`, machine-local and untracked; `HERMES_HOME` is pinned for every command run against it                                                                                                    |
| Installer     | `scripts/staging-root.sh install`, which links the agents' sources (from a worktree) and the overlay's into the staging homes and installs the pinned packages they enable, never into `~/.hermes`            |
| Gateway       | its own LaunchAgent `ai.hermes.staging` and launcher, started and stopped by the staging script, with its own `HERMES_GATEWAY_LOCK_DIR`; it runs `gateway run --sessions-only`                                |
| Listeners     | the Webapp on loopback at its own port (`9220`); no webhook or messaging listener, and no Kanban dispatcher                                                                                                   |
| Endpoint      | a third HTTPS port of the tailnet name through Tailscale Serve (`9443`), tailnet only                                                                                                                         |
| Sign-in       | a Nous login in the staging root's own `auth.json`, and `hermes webapp register` with the staging HTTPS URL, which writes that root's registration and `webapp.public_url`; nothing copied from the live root |
| Notifications | none: the sessions-only gateway runs no push platform; push is checked once the change is live                                                                                                                |
| Routines      | no schedule and no event: no `cron.d` or `webhook.d` is linked and the sessions-only gateway ticks no cron; a job's script or prompt is tried by running it by hand                                           |
| Browser       | no identity of a live agent: the installer seeds no home from a configuration that names one (the Assistant's), and a home seeded before keeps its own configuration                                          |
| Models        | the providers its own root can reach (the Claude CLI login and the keys keystow passes); a tier that needs an OAuth login of the live root is absent there                                                    |

The account tools keep their state on the machine (`~/.local/state/<package>`,
the messaging sync services, the Google tokens), so a staging agent reads and
writes the same accounts as the live ones. Only the packages' code is the
staging root's own: nothing there pairs an account again, signs in again or
installs a sync service, which would replace the live one. A write from staging
is real: it is tried deliberately, behind its card, as part of an agreed check.

Staging cannot try what needs a live identity or an event: a job on its
schedule, a webhook arriving at its route, a push notification, and a page read
through the Assistant's signed-in browser. Those are checked once the change is
live. An agent there also reads only the public lines of the
[memory kept in Git](../docs/ops/memory.md), until the overlay's files are linked by
hand into `plugin-data/tracked-memory/` of the staging root.

### Using it

`scripts/staging-root.sh` is run from the worktree of the candidate: the links
it makes point into that tree, and the launcher is that tree's. `STAGING_HOME`
(default `~/.hermes-staging`) pins every subcommand and is refused when it is,
holds or lies in `~/.hermes`, `~/.config`, the live checkout, the candidate's
own checkout or the overlay. `STAGING_PORT` (default `9220`) must not be the
live Webapp's.

1. `STAGING_PUBLIC_URL=https://<tailnet name>:9443 scripts/staging-root.sh install --dry-run`
   names every path it would create, link or write; the same without
   `--dry-run` makes them. It never writes through a link and, `profile.yaml`
   apart ("The tree"), writes a file only when it is absent, so it can be run
   again after the branch changes: it prunes links to what the tree no longer
   holds, and leaves `config.yaml` and everything Hermes wrote alone, except the
   secrets helper a configuration names, which it points at the tree in use.
   Run from another tree (the next candidate's worktree, or the live checkout
   once this one is gone), it repoints the links, the helper and the LaunchAgent;
   `stop` and `start` then load the new launcher. Each agent's home gets the
   tree's configuration (an overlay's first, else the example), its
   persona, `skills/` links and `scripts/` copies, or, where the tree holds none,
   a bare configuration: the root example's model chain, a conversation
   toolset, `agent.bot_mode_protocol` on, the connector with its device tools
   off, and the helper of this tree. A configuration that still names a path of
   the live home is reported, since it would read that home. Before it seeds
   the agents' homes, it installs the pinned third-party packages those
   configurations enable or name as a model provider (`scripts/external-plugins.json` and the overlay's
   manifest, which it links as `plugin-data/external-plugins/local.json`) into
   the staging root's own `plugins/`, through the live checkout's
   `scripts/external-plugins.py`: the runtime refuses that install for a
   package a home already enables. It installs only when `plugins/` and
   `plugin-data/external-plugins/` are real directories and `local.json` is not
   a real file: a link there is pointed at the overlay's manifest, or removed
   when the overlay has none; where `plugins/` is not a real directory, it
   seeds no agent home either, since every home links it. The pins are the live checkout's: a package
   whose pin in this tree differs is reported and not installed until the pin
   is merged. After the install each package is checked at its pin, and an
   agent that needs one that is not in place gets no new home in that run,
   so a rerun can install it; either way the script names the package and
   exits 1. A rerun with the pins in place installs nothing; after a pin
   moves, the runtime refuses the package while a home enables it.
2. `tailscale serve --bg --https=9443 http://127.0.0.1:9220`
3. `HERMES_HOME=~/.hermes-staging hermes auth add nous` (the first Hermes
   command against the staging root prepares its Python dependencies there,
   once), then
   `hermes-python scripts/claude-code-suppression.py --root ~/.hermes-staging --fix`
   (the Console lane must not draw on the Claude login).
4. `HERMES_HOME=~/.hermes-staging hermes webapp register --public-url https://<tailnet name>:9443`.
   Never a plain `hermes webapp`: it restarts or replaces the gateway.
5. `scripts/staging-root.sh start`, which succeeds only once the gateway's
   process runs and otherwise names its last exit status; `status` shows the
   job, the gateway's own `gateway.pid` and `gateway_state.json`, and who
   listens on the Webapp port.
6. In Hermes Mobile, add the second connection at the staging HTTPS address and
   sign in with Nous. Without an app,
   `HERMES_HOME=~/.hermes-staging hermes -p <agent> chat --source desktop` is a chat
   as an app starts one, which the notice of an OpenCode run reaches too; it goes on
   in the gateway when the terminal is closed.
7. `scripts/staging-root.sh stop` when done for now (the job stays disabled, so
   it does not start at login). It returns once launchd has let the job go,
   which takes as long as the gateway takes to stop, so a `start` right after
   loads it again. `uninstall` removes the LaunchAgent and leaves
   the homes, whose deletion is the person's call.

A sessions-only gateway launched from the root home still serves every home
under `profiles/` for sessions and approvals, as the live gateway serves its
profiles; it only starts no platform adapter and no ticker. The staging
LaunchAgent stops with SIGTERM, which Hermes reads as an unplanned stop: a turn
in flight is not resumed.

### Paths

- **Shared on purpose:** the engines under `~/.hermes/local`, the account
  packages' state under `~/.local/state`, the runtime checkout with its Webapp
  bundle, and the Keychain through keystow (the launcher takes the gateway's
  items through `scripts/keystow-env.sh`; a profile's helper is this tree's).
- **Kept apart:** the home, the lock directory, the LaunchAgent and its log, the
  plugins directory, the Webapp registration, the auth state and the sessions.
- **Never run against it:** the public installer, cron-sync, webhook-sync, the
  live launcher, and a package's account setup (pairing, signing in, installing
  its sync service).
