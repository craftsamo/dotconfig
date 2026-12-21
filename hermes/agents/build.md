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
- Neither installer reads `hermes/agents/`: both link only
  `hermes/profiles/*`, and the live gateway serves an eligible home that
  appears there (a valid name with a `config.yaml` or `profile.yaml`) within 30
  seconds.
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
  (`scripts/source_tree.py`), so the switch flips that setting instead of every
  path.

## The staging root

The team is tried in a separate Hermes root on this Mac, which Hermes Mobile
reaches as a second connection. Upstream starts a second root as another
tenant of the machine; this one is set up so that it cannot touch the live
root's homes, listeners or routines.

| Part          | Staging root                                                                                                                                                                                                  |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Home          | `~/.hermes-staging`, machine-local and untracked; `HERMES_HOME` is pinned for every command run against it                                                                                                    |
| Installer     | a staging script that links the new tree (from a worktree) and the overlay's into the staging homes, never `~/.hermes`                                                                                        |
| Gateway       | its own LaunchAgent and launcher, started and stopped by the staging script, with its own `HERMES_GATEWAY_LOCK_DIR`                                                                                           |
| Listeners     | the Webapp on loopback at its own port (proposal: `9220`); no webhook listener and no A2A listener                                                                                                            |
| Endpoint      | a third HTTPS port of the tailnet name through Tailscale Serve (proposal: `9443`), tailnet only                                                                                                               |
| Sign-in       | a Nous login in the staging root's own `auth.json`, and `hermes webapp register` with the staging HTTPS URL, which writes that root's registration and `webapp.public_url`; nothing copied from the live root |
| Notifications | a pairing per staging agent; no copied relay or pairing state                                                                                                                                                 |
| Routines      | no schedule and no event: no `cron.d` or `webhook.d` is linked and the scheduler does not run; a job's script or prompt is tried by running it by hand                                                        |
| Browser       | no identity of a live agent; Writer's new identity is made here and carried to the live Writer at the switch                                                                                                  |
| Models        | the providers its own root can reach (the Claude CLI login and the keys keystow passes); a tier that needs an OAuth login of the live root is absent there                                                    |

The account tools keep their state on the machine (`~/.local/state/<package>`,
the messaging sync services, the Google tokens), so a staging agent reads and
writes the same accounts as the live ones. A write from staging is real: it is
tried deliberately, behind its card, as part of an agreed check.

Staging cannot try what needs a live identity or an event: a job on its
schedule, a webhook arriving at its route, and a write through a live agent's
browser identity (Marketer's YouTube Studio). Those are checked after the
switch, in the real-use acceptance.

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
8. **Migrate.** The migration script carries the reviewed state into the new
   homes and writes its reconcile report.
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
