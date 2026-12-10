# Workspace layout

Where the Workspaces root is and which areas it holds, defined once for every
tool that reads `~/Workspaces`. Read it when a tool needs the root or the
areas, or when a machine uses names other than the defaults. Part of the
Hermes design docs — index: [`PROFILES.md`](../PROFILES.md).

## The definition

`~/.config/workspaces/layout.json` (`$XDG_CONFIG_HOME/workspaces/layout.json`
when that is set; `WORKSPACES_LAYOUT` names another file). Without the file
the public defaults apply:

```json
{
  "root": "~/Workspaces",
  "areas": [
    { "name": "Projects", "role": "projects", "sensitive": false },
    { "name": "Personal", "role": "personal", "sensitive": true }
  ]
}
```

| Field               | Meaning                                                                                                                                        |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| `root`              | Absolute or `~` path of the Workspaces root. `WORKSPACES_ROOT`, when set, overrides it (a relative value is taken from the working directory). |
| `areas[].name`      | A top-level folder of Groups: a plain name, not starting with `.`, unique regardless of case.                                                  |
| `areas[].role`      | `projects` for the one area the workspace registry creates project Groups in; `personal` for any other.                                        |
| `areas[].sensitive` | `true` for an area whose data must not leave the machine unprotected (default `false`).                                                        |

Both keys are optional; a file that sets only `root` keeps the default areas. A
`layout.json` link whose target is gone counts as unreadable, not as absent.
Unknown keys, a relative root, a duplicate area or anything but exactly one
`projects` area make the file invalid, and an invalid file is refused rather
than worked around: the root bounds what a message may attach, so it never
falls back to a guess.

What lives inside a Group (`github/`, `docs/`, `data/`, `assets/`, `.agent/`)
and at the root (`.agent/`, `.inbox/`, `.registry/`) is a fixed convention of
the tools, not part of the layout; the Assistant's
`pipeline/references/workspace-layout.md` describes it.

## First run

`install.sh` runs `ws-init` after the private overlay, so a machine with only
the public checkout gets a working `~/Workspaces` too. It creates, each only
when missing:

- the root and every area of the layout;
- `.inbox/` and `.agent/` at the root;
- an empty workspace registry (`.registry/`, the tables `wsreg init` writes).

The root and the sensitive areas it creates are private to the user (`0700`);
an existing folder keeps its mode and contents. It never creates a Group, an
`AGENTS.md` (the private overlay links its own, and a real file there would
block that link) or any data, and it refuses, rather than replaces, a file
where a folder should be. A second run changes nothing; `ws-init --check`
reports what it would create.

The Assistant's example configuration sends what it receives to
`~/Workspaces/.inbox/<source>/` (`download_dir` of each access plugin,
`screen_listen.record_dir`), inside the folder files may be sent from, so a
received file can be passed on as is. Those are profile settings, not the
layout: a machine with another root sets them in its own `config.yaml`.

## Pieces

| Piece                                       | Home                                                  | Reader                  |
| ------------------------------------------- | ----------------------------------------------------- | ----------------------- |
| Reader (`load()`, the defaults, validation) | `plugins/_shared/workspace_layout.py`                 | plugins, launchers      |
| Launcher printing the layout in force       | `../bin/ws-layout`                                    | people, shell functions |
| The same rules for OpenCode's tools         | `../opencode/lib/workspace-layout.ts`                 | OpenCode custom tools   |
| The skeleton on a fresh machine (`ws-init`) | `plugins/_shared/workspace_init.py`, `../bin/ws-init` | `install.sh`, people    |
| A machine's own layout (optional)           | `~/.config/workspaces/layout.json`                    | all                     |

The reader is stdlib only and runs on the system Python 3.9 too, because the
`ws-*` launchers run `python3` from `PATH`. It reads the file on every call,
so a change applies without a restart. Siblings load it by path like the
other `_shared` modules.

`ws-layout` prints the resolved layout as JSON; `--root`, `--areas`,
`--projects` and `--path` print one value each for shell use, and `--lines`
prints the root, the projects area and every area in one call.

`opencode/lib/workspace-layout.ts` applies the same rules for OpenCode's tools
(TypeScript cannot load the Python reader); its test runs both on the same
files and compares the result, so a rule changed in one fails until the other
follows.

## Who reads it

| Reader                                        | Uses                                                                                                                                                                                                             |
| --------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Draft scanner (`workspace-drafts`)            | the root, and every area's Groups for their `.agent/`                                                                                                                                                            |
| Repository scanner (`workspace-repos`)        | the root, and every area's Groups for their `github/`                                                                                                                                                            |
| Workspace registry (`workspace-registry`)     | the root (unless `WSREG_ROOT`), and the projects area for project Groups                                                                                                                                         |
| Signal, Telegram, WhatsApp senders            | the root, as the only place files are sent from                                                                                                                                                                  |
| note                                          | the root, as the attach root when the profile sets no `attach_roots`                                                                                                                                             |
| Substack tools (`substack-tools`)             | the root, as the only place a draft's local images come from (`upload_dirs`)                                                                                                                                     |
| Google tools (`google-tools`)                 | the root, as the only place files are uploaded from; `sensitive` areas must be in `encrypt_dirs`, which its guard checks; a file sent to YouTube from a `sensitive` area is refused whatever `encrypt_dirs` says |
| screen-listen                                 | `.inbox/recordings` under the root, when the profile sets no `record_dir`                                                                                                                                        |
| Gateway launcher (`hermes-gateway-multiplex`) | the root as the working directory (`~/Workspaces`, then `$HOME`, when unreadable)                                                                                                                                |
| OpenCode `web_ui`                             | the root, as the only place an approved screenshot baseline is read from                                                                                                                                         |
| zsh `fzf_change_directory`                    | the root, every area's Groups, the projects area's `github/` links (`ws-layout --lines`)                                                                                                                         |

Where the root bounds what may be sent or attached, it is read at each send,
and an invalid layout refuses the send instead of falling back.

Text the models read (skills, references, system prompts) keeps the default
names, which read better than placeholders. The Assistant's
`pipeline/references/workspace-layout.md` "Areas" says they are the defaults,
that `ws-layout` shows this machine's, and that every sensitive area is handled
like `Personal/`; the hands accept a Group in any area of the layout. A machine
with other names says so in its own `~/Workspaces/AGENTS.md`.
