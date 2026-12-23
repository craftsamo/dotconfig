# Building, trying and switching to the agent team

Hermes design docs — index: [`../PROFILES.md`](../PROFILES.md). The team
itself: [`README.md`](README.md).

The team is built beside the live setup, tried in a staging root of its own,
and switched over in one step that can be undone. Nothing in this tree reaches
`~/.hermes` before the switch.

## The tree

- `hermes/agents/<agent>/` holds what `hermes/profiles/<agent>/` holds today
  for a live profile: `config.example.yaml`, `SOUL.example.md`, the source of
  its `profile.yaml`, `skills/`, `scripts/`, `cron.d/` and `webhook.d/`. The
  overlay mirrors it in its own `hermes/agents/<agent>/` for the private
  configuration, persona, technics, jobs and the trading agent.
- The sources stay here. Both installers build the homes under
  `~/.hermes/profiles/` from the tree `hermes/installed-tree` names: `profiles`
  today, so neither reads `hermes/agents/`, or `agents`. The live gateway serves
  an eligible home that appears there (a valid name with a `config.yaml` or
  `profile.yaml`) within 30 seconds. #917 removes the setting and the
  `profiles` tree.
- With `agents`, each home gets the same wiring as a live profile's, except that
  its `profile.yaml` is written as a file once every home exists, every home
  links the one `hermes/.no-bundled-skills`, the overlay's skills are linked
  into the home's `skills/` beside the public ones, and the root home has no
  pipeline skill.
- Neither installer mixes the trees: while a home under `~/.hermes/profiles/`
  links into the tree the setting does not name, it changes nothing under
  `~/.hermes`, so the old homes are moved out first.
- Each agent's `profile.yaml` becomes a file of its own home, seeded from the
  source in the tree: the Webapp's agent editor writes it, so a link would
  write into this repository. It carries `ui_meta.hermes-bots` with the agent's
  title and description, which is also the managed-install marker
  `message_agent` needs; `agent.bot_mode_protocol` stays on in every agent.
- Shared code (plugins, scripts, the validator) lands on `main` and is live at
  once, so a change it needs keeps today's behavior unless a configuration in
  the new tree asks for the new one: a write owner read from configuration
  defaults to today's owner.
- The validator and the tests reach the new tree through one root setting
  (`scripts/source_tree.py`), so no path spells the directory name. The switch
  leaves it as it is; #917 removes the validator's legacy pass over
  `hermes/profiles/`.
- The validator's team pass checks every agent's configurations against the
  ownership table and every agent's skills, the overlay's included:
  frontmatter, no links, no entry in both trees (the staging root links whole
  entries, so the overlay's would hide the public one), names unique with the
  skills under its `skills.external_dirs`, and every `skill_view` and
  `skills.auto_load` entry resolving for that agent under each of its
  configurations, and relative links staying inside its skills. A plugin
  skill resolves through the plugin's own audience and owner setting, asked in
  a process of its own (`scripts/plugin_audience.py`), over the plugins and
  pinned packages the staging root gives the agent (the overlay's win at the
  same place). A skill name two external skills share, a plugin at two places
  and a package in both manifests are reported. The live tree's shelf rules do
  not apply here; the media agents' leaves keep the hands shape (one form per
  `pipeline/<subject>/<verb>/SKILL.md`, each subject served by one agent),
  with no commissioning workflow beside them, and where Creator has an
  `advise/` shelf every subject has exactly one Creator advise workflow, whose
  first heading names its agent (`# <agent>: <subject>`), and no advise
  workflow names a subject no media agent serves. A relative
  `skills.external_dirs` entry resolves against the agent's directory in the
  tree (`../image-creator/skills/pipeline` is that agent's pipeline), as the
  runtime resolves it against the agent's home; one that leaves the team
  directory is reported.

## The staging root

The team is tried in a separate Hermes root on this Mac, which Hermes Mobile
reaches as a second connection. Upstream starts a second root as another
tenant of the machine; this one is set up so that it cannot touch the live
root's homes, listeners or routines.

| Part          | Staging root                                                                                                                                                                                                  |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Home          | `~/.hermes-staging`, machine-local and untracked; `HERMES_HOME` is pinned for every command run against it                                                                                                    |
| Installer     | `scripts/staging-root.sh install`, which links the new tree (from a worktree) and the overlay's into the staging homes and installs the pinned packages they enable, never into `~/.hermes`                   |
| Gateway       | its own LaunchAgent `ai.hermes.staging` and launcher, started and stopped by the staging script, with its own `HERMES_GATEWAY_LOCK_DIR`; it runs `gateway run --sessions-only`                                |
| Listeners     | the Webapp on loopback at its own port (`9220`); no webhook, A2A or messaging listener, and no Kanban dispatcher                                                                                              |
| Endpoint      | a third HTTPS port of the tailnet name through Tailscale Serve (`9443`), tailnet only                                                                                                                         |
| Sign-in       | a Nous login in the staging root's own `auth.json`, and `hermes webapp register` with the staging HTTPS URL, which writes that root's registration and `webapp.public_url`; nothing copied from the live root |
| Notifications | none: the sessions-only gateway runs no push platform; push is checked after the switch                                                                                                                       |
| Routines      | no schedule and no event: no `cron.d` or `webhook.d` is linked and the sessions-only gateway ticks no cron; a job's script or prompt is tried by running it by hand                                           |
| Browser       | no identity of a live agent: the Assistant, the one agent that has one, gets it in its configuration at the switch                                                                                            |
| Models        | the providers its own root can reach (the Claude CLI login and the keys keystow passes); a tier that needs an OAuth login of the live root is absent there                                                    |

The account tools keep their state on the machine (`~/.local/state/<package>`,
the messaging sync services, the Google tokens), so a staging agent reads and
writes the same accounts as the live ones. Only the packages' code is the
staging root's own: nothing there pairs an account again, signs in again or
installs a sync service, which would replace the live one. A write from staging
is real: it is tried deliberately, behind its card, as part of an agreed check.

Staging cannot try what needs a live identity or an event: a job on its
schedule, a webhook arriving at its route, a push notification, and a page read
through the Assistant's signed-in browser. Those are checked after the switch,
in the real-use acceptance.

### Using it

`scripts/staging-root.sh` is run from the worktree of the candidate: the links
it makes point into that tree, and the launcher is that tree's. `STAGING_HOME`
(default `~/.hermes-staging`) pins every subcommand and is refused when it is,
holds or lies in `~/.hermes`, `~/.config`, the live checkout, the candidate's
own checkout or the overlay. `STAGING_PORT` (default `9220`) must not be the
live Webapp's.

1. `STAGING_PUBLIC_URL=https://<tailnet name>:9443 scripts/staging-root.sh install --dry-run`
   names every path it would create, link or write; the same without
   `--dry-run` makes them. It writes a file only when it is absent and never
   through a link, so it can be run again after the branch changes: it prunes
   links to what the tree no longer holds, and leaves `config.yaml`,
   `profile.yaml` and everything Hermes wrote alone, except the secrets helper
   a configuration names, which it points at the tree in use. Run from another
   tree (the next candidate's worktree, or the live checkout once this one is
   gone), it repoints the links, the helper and the LaunchAgent; `stop` and
   `start` then load the new launcher. Each agent's home gets the
   tree's configuration (the overlay's real one first, else the example), its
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
   sign in with Nous.
7. `scripts/staging-root.sh stop` when done for now (the job stays disabled, so
   it does not start at login). It returns once launchd has let the job go,
   which takes as long as the gateway takes to stop, so a `start` right after
   loads it again. `uninstall` removes the LaunchAgent and leaves
   the homes, whose deletion at the end of the switch is the person's call.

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
  live launcher, specialist-call's roster, the workspace registry's peer
  checks, and a package's account setup (pairing, signing in, installing its
  sync service).

## The switch

The cutover unit turns this sequence into its runbook and rehearses it with the
rollback first.

1. **Prepare.** The owner agrees the time. No new work starts; OpenCode runs and
   specialist conversations in flight finish or are recorded. The migration's
   map has been reviewed: memories, user profiles and learned skills.
2. **Keep the way back.** Back up every home, the root home included, and
   export a readable copy of each profile's sessions; tag both repositories'
   `main` as the pre-switch state.
3. **Merge the switch.** The switch pull requests in both repositories move
   `hermes/agents/<agent>/` to `hermes/profiles/<agent>/` in place of the old
   sources and flip the validator's root setting. The live checkouts are not
   pulled yet: the running gateway would take the new sources at once.
4. **Stop the gateway and keep it down.** The launcher waits for running turns
   as its planned restart does, then stops without relaunching; the cutover
   unit adds this stop to the launcher and rehearses it. The gateway is
   confirmed down before anything below.
5. **Pull both live checkouts** to the merged switch.
6. **Move the old homes out.** Every named home under `~/.hermes/profiles/`
   moves to the recovery location outside the root, so it leaves the roster.
   The root home stays, with its Webapp registration, push state and webhook
   subscriptions.
7. **Install.** Both installers create fresh homes from the new tree; cron-sync
   and webhook-sync derive the jobs and routes, rewriting the root's webhook
   subscriptions.
8. **Migrate.** `scripts/team-state-migrate.py` carries the reviewed state into
   the new homes and writes its reconcile report.
9. **Start and check.** The launcher starts the gateway; the continuity check
   passes; every agent answers in Hermes Mobile on the live connection.
10. **Repoint the outside.** A webhook sender whose route moved to another agent
    gets its new `/p/<agent>/` URL. Pairing every agent for notifications
    follows as its own step.
11. **Retire the staging root.** Its LaunchAgent stops, its Tailscale Serve port
    and app connection go, and its homes are deleted once the switch holds.

## The rollback

1. Stop the gateway with the same stop and confirm it is down.
2. Move the new homes aside and the old ones back from the recovery location.
3. Restore the root home's state from the backup: its configuration, webhook
   subscriptions and the sessions and approvals it holds.
4. Return both live checkouts to the pre-switch tags and run both installers.
5. Start the gateway and run the continuity check; the old homes keep their
   pairings, Bot Chats and jobs.
6. Point a moved webhook sender back at its old URL.

Saved drafts, sent messages, published posts and Git or remote effects made
after the switch stay where they are; the rollback restores the configuration
and the homes, not the world outside them.
