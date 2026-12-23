# The switch runbook

Hermes design docs — index: [`../PROFILES.md`](../PROFILES.md). What the switch
is: [`build.md`](build.md) "The switch". `scripts/team-switch.py` and this page
exist only for the switch, and #917 removes them.

## The script

Every command below takes it from the live checkout. Set this in the terminal
first:

```sh
SWITCH=~/.config/hermes/scripts/team-switch.py
```

| Command    | Does                                                                               | Gateway   |
| ---------- | ---------------------------------------------------------------------------------- | --------- |
| `check`    | one `OK`, `BLOCK` or `NOTE` line per finding; fetches, and records what to merge   | may run   |
| `export`   | a readable, redacted copy of every old home's sessions                             | may run   |
| `switch`   | fast-forwards to the recorded commits, moves the old homes out, installs, migrates | held down |
| `rollback` | brings back the old homes, the root's state and the commits                        | held down |
| `status`   | where each home is and what `~/.hermes-switch` holds                               | may run   |

`switch` needs no network: `check` records the commits of both `origin/main` in
`~/.hermes-switch/targets.json` once they hold the switch and nothing blocks.

A failed step of `switch` or `rollback` names itself and what is on disk, and the
gateway stays down. Each step is decided from what is on disk, so a rerun
continues. A failed `switch` can also be rolled back.

The launcher's hold keeps only its own job down: a Hermes terminal UI or the
Desktop app left open can start a gateway on the root. So `switch` and `rollback`
hold the runtime's reservation of the root (a flock on `~/.hermes/gateway.lock`)
from the moment they find the gateway down until they end, refuse when another
process holds it, and check once more after releasing it. That file is never
copied, moved or replaced.

## The continuity check

```sh
hermes-python ~/.config/hermes/scripts/verify-work-continuity.py \
  --runtime <hermes-agent-checkout> --private <overlay-checkout>
```

It runs before the day's stop, after the switch, and after a rollback.

## Prerequisites

- Both live checkouts are on `main`, clean, and hold this script and the
  launcher's `stop`; the gateway's job runs that launcher.
- Both switch pull requests are reviewed, not merged.
- The owner has agreed the time.
- The third-party packages the new configurations need are installed (`check`
  names a missing one).
- The commands run in a terminal of your own, never in one the gateway hosts:
  the stop waits for running turns.

## Before the day

1. Check, and fill in the review file:

   ```sh
   hermes-python $SWITCH check
   ```

   Give every `owner: null` in `~/.hermes-switch/state/review.yaml` an agent or
   `drop`, and run it again until no line says `BLOCK`. Until the merge, a `NOTE`
   says the switch is not on `origin/main`. A later `NOTE` or stop that names an
   entry as new, gone or changed means a memory or skill was written after you
   reviewed it: look at it.

2. Put each hand-edited learned skill in
   `~/.hermes-switch/skills/<agent>/<skill>/` (a category above the skill is
   allowed). The switch places it in that agent's `skills/learned/`. Where it
   replaces a skill the review carries to the same agent under the same name,
   mark that entry `drop`.

3. Export the sessions:

   ```sh
   hermes-python $SWITCH export
   ```

   Each home gets `~/.hermes-switch/exports/<home>/index.md`. The first
   `hermes` command of a run downloads the runtime's dependencies into a scratch
   home, which is removed at the end. A later run replaces the export; one after
   the day's stop holds the last sessions.

How long the gateway is down is not written here: `switch` and `rollback` print
the seconds of each step and keep them in `~/.hermes-switch/journal.jsonl`, and
`check` says how long its checks took.

## The day

1. Let OpenCode runs and specialist conversations finish or record them, and
   start no new work.
2. Revoke, on the old owner's card, every mandate or grant in force that signs
   without a card: mandates are not migrated, and a rollback would bring it back.
   No signed transfer may be waiting or unknown (`check` notes the unknown ones).
3. Merge both switch pull requests. Do not pull the live checkouts: a running
   gateway would take the new sources at once, so `switch` does it.
4. Run `check` again, and go on only when it says the targets are recorded. Read
   its `NOTE` lines: work in flight, unknown sends, unmapped entries.
5. Run [the continuity check](#the-continuity-check).
6. Close every Hermes terminal UI and the Desktop app (`check` names the ones it
   sees).
7. Stop the gateway and switch. This is safe to paste: a failed stop runs no
   switch, and nothing here starts the gateway.

   ```sh
   ~/.config/hermes/launchd/gateway-launchctl.sh stop &&
     hermes-python $SWITCH switch
   ```

   - `stop` exits 2 while the gateway is still finishing turns. It stays down
     once they end: paste the block again. `start` would cancel the stop.
   - `switch` fails: the gateway stays down. Fix what it names and paste the
     block again, or go to [the rollback](#the-rollback). Where it asks for
     `check`, run that first.

8. Start the gateway, **only when the last line says
   `next: … gateway-launchctl.sh start`**:

   ```sh
   ~/.config/hermes/launchd/gateway-launchctl.sh start
   ```

9. Pair the agents for notifications (#915). A fresh home has no pairing: until
   then its `push` routes answer 502 and its jobs' failure alerts reach nobody.
   One setup in Hermes Mobile pairs them all: Settings → Notifications →
   Instances → this server → Set up notifications
   ([`mobile.md`](../docs/ops/mobile.md) "Push notifications"). The app may still
   show the server as paired, since the root home keeps its pairing, so check
   that every agent says `connected`:

   ```sh
   for home in ~/.hermes/profiles/*(/); do
     print -r -- ${home:t} $(jq -r --arg key ${home:t}:push \
       '.platforms[$key].state // "not paired"' ~/.hermes/gateway_state.json)
   done
   ```

10. Check:
    - [the continuity check](#the-continuity-check);
    - every agent answers in Hermes Mobile on the live connection;
    - in one agent's Bot Chat, it gets an answer from another with
      `message_agent`;
    - `hermes -p <agent> cron list` shows each owner's jobs;
    - each webhook sender whose route moved points at
      `/p/<agent>/webhooks/<name>`, and a test delivery arrives;
    - the Assistant opens a page that needs its sign-in. Its new home copies the
      pinned Brave profile again, so where it is signed out, the owner signs in
      once in that profile and the Assistant relaunches its browser.

## The rollback

> **What was done in the new team since the start leaves the app.** Its chats,
> the files the agents made, new jobs and the rows in the root's databases lie in
> `~/.hermes-switch/returned/` afterwards, and nothing is merged back: export or
> note what is needed first. Sent messages, posts, transfers and pushes stay
> done. Transfers signed after the switch are only in the new home's record, so
> the restored owner's hourly cap does not count them: **sign nothing for an hour
> after a rollback**.

1. Stop the gateway and roll back:

   ```sh
   ~/.config/hermes/launchd/gateway-launchctl.sh stop &&
     hermes-python $SWITCH rollback
   ```

   - `stop` exits 2: as above, paste the block again once the turns have ended.
   - `rollback` fails: the gateway stays down. Fix what it names and paste the
     block again. A checkout that is not clean usually holds what Hermes wrote
     into its own `config.yaml` files: read the diff, then record it on `main`
     or discard it with `git checkout`.

2. Start the gateway, **only when the last line says
   `next: … gateway-launchctl.sh start`**:

   ```sh
   ~/.config/hermes/launchd/gateway-launchctl.sh start
   ```

3. Run [the continuity check](#the-continuity-check).
4. Point the moved webhook senders back at their old URLs.
5. Revert the switch on `main` in both repositories. The live checkouts are left
   detached at the commits from before the switch: put them back on `main` and
   pull only after the revert.

The rollback makes `state.db`, `shared-state.db`, `kanban.db`, the root's
sessions, webhook subscriptions, channel directory, Bot Chat relay, gateway
state and process list what they were: what was not there before is displaced.
Sign-ins and registrations (`auth.json`, `shared/`, `webapp/`,
`gateway-connections*.json`, `plugin-data/`) stay as they are, since refresh
tokens rotate and an old copy may be dead. A home that was not there before the
switch is set aside. The root's state is put back once: a second `rollback` does
not overwrite what happened since.

## Rehearsal

The whole sequence runs on a copy, with `HOME` set to it. Never start a gateway
or run a model on a copy: its sign-ins hold rotating refresh tokens, and using
them signs the live root out. Never run `gateway-launchctl.sh` for it either:
the launchd job is the live one. `HOME` does not contain what an installer does
through `launchctl` or the Keychain, so read both `install.sh` first.

1. Copy the root without what is big or rebuildable, and without the gateway's
   pid:

   ```sh
   R=$(cd "$(mktemp -d)" && pwd -P)
   mkdir -p $R/.hermes $R/.config $R/.local/state/hermes
   for entry in ~/.hermes/*(DN); do
     case ${entry:t} in
       local | installs | backups | cache | tools | node | chrome-agent | chrome-debug | bootstrap-cache | logs | gateway.pid) ;;
       *) cp -cRp $entry $R/.hermes/ ;;
     esac
   done
   ```

2. Clone both checkouts over local origins, then push each switch branch to the
   `main` of its origin:

   ```sh
   for repo in dotconfig private-dotconfig; do
     git clone --bare ~/ghq/github.com/craftsamo/$repo $R/origins/$repo.git
     git clone $R/origins/$repo.git $R/ghq/github.com/craftsamo/$repo
   done
   git -C <checkout-with-the-switch> push $R/origins/<repo>.git <switch-branch>:main
   ```

3. Point the copy's links, and `~/.config/hermes`, at the copy, and make the hold
   file by hand:

   ```sh
   find $R/.hermes -type l | while read -r link; do
     target=$(readlink $link)
     [[ $target == $HOME/(.hermes|ghq/github.com/craftsamo)/* ]] && ln -sfn $R${target#$HOME} $link
   done
   ln -s $R/ghq/github.com/craftsamo/dotconfig/hermes $R/.config/hermes
   date > $R/.local/state/hermes/ai.hermes.multiplex.hold
   ```

4. Run the commands of this page through the clone, with none of the shell's own
   variables:

   ```sh
   rehearse() {
     env -i HOME=$R PATH=$HOME/.local/bin:/usr/bin:/bin:/usr/sbin:/sbin LANG=en_US.UTF-8 \
       HERMES_AGENT_DIR=$HOME/ghq/github.com/NousResearch/hermes-agent \
       $R/ghq/github.com/craftsamo/dotconfig/bin/hermes-python \
       $R/ghq/github.com/craftsamo/dotconfig/hermes/scripts/team-switch.py "$@"
   }
   rehearse check    # fill in $R/.hermes-switch/state/review.yaml, then check again
   rehearse export
   rehearse switch
   rehearse rollback
   ```

5. Delete `$R`: it holds sign-ins.

The launcher's `stop` and `start`, Hermes Mobile and webhook deliveries are not
part of the copy; the stop is tried on the staging root's job
([`build.md`](build.md) "The staging root").

## Afterwards

| Under `~/.hermes-switch/`        | Holds                                                   |
| -------------------------------- | ------------------------------------------------------- |
| `homes/`                         | the old homes: sessions, Bot Chats, memory and sign-ins |
| `root/`                          | the root before the switch, sign-ins included           |
| `state/`                         | the review file and the migration's reports             |
| `skills/`                        | the hand-edited skills                                  |
| `exports/`                       | the readable sessions                                   |
| `returned/`                      | what a rerun or a rollback displaced                    |
| `log/`, `journal.jsonl`          | command output, step times                              |
| `revisions.json`, `targets.json` | the commits and homes before, the commits to merge      |

Nothing deletes these: the owner decides when. Deleting `homes/` or `root/` ends
the way back.

Retire the staging root once the switch holds: its LaunchAgent stops
(`scripts/staging-root.sh uninstall`), its Tailscale Serve port and app
connection go, and its homes are the owner's to delete.
