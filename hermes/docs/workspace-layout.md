# Workspace layout

Where the Workspaces root is and which areas it holds, defined once for every
tool that reads `~/Workspaces`. Read it when a tool needs the root or the
areas, or when a machine uses names other than the defaults. Part of the
Hermes design docs — index: [`PROFILES.md`](../PROFILES.md).

## The definition

The layout is the file that the package desk-tools works by,
`~/.config/desk-tools/layout.json` (`$XDG_CONFIG_HOME/desk-tools/layout.json`
when that is set; `DESK_TOOLS_LAYOUT_FILE` names another file, for the package's
command line as well). The package defines its
[format](https://github.com/craft-agent/desk-tools/blob/main/docs/layout.md).
Without the file the public defaults apply:

```json
{
  "version": 1,
  "root": "~/Workspaces",
  "drafts": { "folder": ".agent" },
  "inbox": { "folder": ".inbox" },
  "trash": { "folder": ".trash" },
  "areas": [
    { "name": "Projects" },
    { "name": "Personal", "audience": "restricted" }
  ]
}
```

What the tools here take from it:

| Key                               | Meaning                                                                                                                                                                                            |
| --------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `root`                            | The Workspaces root. `WORKSPACES_ROOT`, when set, overrides it (a relative value is taken from the working directory).                                                                             |
| `areas[].name`                    | A top-level folder of Groups: a plain name, not starting with `.`, unique regardless of case. The first area that is not sensitive is the one for work, where the workspace registry makes Groups. |
| `areas[].audience`                | `restricted` marks a **sensitive** area, whose data must not leave the machine unprotected; nor may the records of projects and of people. Every other audience leaves it open to the agents.      |
| `records.folder`, `people.folder` | The folders at the root that hold the records of projects and of people, where the layout names them.                                                                                              |
| `drafts.folder`, `inbox.folder`   | Always `.agent` and `.inbox`: the agents' texts and guards name them. A file that came in may be passed on, whatever the audience of the inbox.                                                    |

A file is refused rather than worked around when it cannot be read (a link whose
target is gone counts as that, not as absent), when it has another version, a
key that the format does not know, lacks one that it requires or gives one twice,
and when an audience is none of the format's, `null` included. So is one that says
what nothing here could keep: another name for the drafts or the inbox,
`restricted` drafts at the root, where every agent works, or a `restricted`
project in an area that is not, since the guards know whole areas alone; and one
that gives two things at the root one name. The root
bounds what a message may attach, so it never falls back to a guess. The other
keys are for the package to judge.

What lives inside a Group (`github/`, `docs/`, `data/`, `assets/`, `.agent/`) is
a fixed convention of the tools here; `~/Workspaces/AGENTS.md` describes it.

## First run

`install.sh` runs `ws-init` after an overlay's installer, so a machine with only
the public checkout gets a working `~/Workspaces` too. It creates, each only
when missing:

- the root and every area of the layout;
- `.inbox/` and `.agent/` at the root;
- the folders of the records, where the layout names them;
- an empty workspace registry (`.registry/`, the tables `wsreg init` writes).

The root, the sensitive areas, the inbox and the folders of the records that it
creates are private to the user (`0700`);
an existing folder keeps its mode and contents. It never creates a Group, an
`AGENTS.md` (an overlay may link its own, and a real file there would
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
| The skeleton on a fresh machine (`ws-init`) | `plugins/_shared/workspace_init.py`, `../bin/ws-init` | `install.sh`, people    |
| A machine's own layout (optional)           | `~/.config/desk-tools/layout.json`                    | all                     |

The reader is stdlib only and runs on the system Python 3.9 too, because the
`ws-*` launchers run `python3` from `PATH`. It reads the file on every call,
so a change applies without a restart. Siblings load it by path like the
other `_shared` modules.

`ws-layout` prints the resolved layout as JSON; `--root`, `--areas`,
`--projects` and `--path` print one value each for shell use, and `--lines`
prints the root, the projects area and every area in one call.

## Who reads it

| Reader                                                                  | Uses                                                                                                                                                                                                                                                        |
| ----------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Draft scanner (`workspace-drafts`)                                      | the root, and every area's Groups for their `.agent/`                                                                                                                                                                                                       |
| Repository scanner (`workspace-repos`)                                  | the root, and every area's Groups for their `github/`                                                                                                                                                                                                       |
| Workspace registry (`workspace-registry`)                               | the root (unless `WSREG_ROOT`), and the projects area for project Groups                                                                                                                                                                                    |
| The agents' guards and shells (`file-scope`, `job-shell`, `repo-shell`) | the root's `.agent/` and the areas that are not `sensitive`, as what an agent without the whole desk reads and works in                                                                                                                                     |
| note                                                                    | the root, as the attach root when the profile sets no `attach_roots`; Writer sets the root's `.agent/` and the areas that are not `sensitive`                                                                                                               |
| Substack tools (`substack-tools`)                                       | the same places as note, as the only ones a draft's local images come from (`upload_dirs`)                                                                                                                                                                  |
| Google tools (`google-tools`)                                           | the root, as the only place files are uploaded from; `sensitive` areas must be in `encrypt_dirs`, which its guard checks; a file of one, or a record of a person or a project, is never attached to a mail or sent to YouTube, whatever `encrypt_dirs` says |
| screen-listen                                                           | `.inbox/recordings` under the root, when the profile sets no `record_dir`                                                                                                                                                                                   |
| Gateway launcher (`hermes-gateway-multiplex`)                           | the root as the working directory (`~/Workspaces`, then `$HOME`, when unreadable)                                                                                                                                                                           |
| zsh `fzf_change_directory`                                              | the root, every area's Groups, the projects area's `github/` links (`ws-layout --lines`)                                                                                                                                                                    |

Where it decides what may be sent or attached, it is read at each send, and an
invalid layout refuses the send instead of falling back. The messaging packages
(Signal, Telegram, Discord, WhatsApp) do not read it: the folders they send files
from are `send_dirs` in the Assistant's settings.

Text the models read (skills, references, system prompts) keeps the default
names, which read better than placeholders. `~/Workspaces/AGENTS.md`, which every
agent reads, says which layout the machine uses and that `ws-layout` shows it,
with its own names where they differ; the hands accept a Group in any area of the
layout.
