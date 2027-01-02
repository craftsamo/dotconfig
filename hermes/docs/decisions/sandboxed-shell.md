# The shell of an agent that works in one is held by macOS, not by approvals

Status: in force for Creator and Engineer
Owner doc: docs/ops/plugins.md "Shell and files of an agent that makes files" and
"Shell of the agent that changes code"

## Decision

- **An agent whose work is done in a shell has it in macOS's sandbox**, the same on
  every way in: the person's chat, a teammate's message, a group chat and a scheduled
  job. What a command may read, write and reach is fixed there, and no command asks
  for an approval. Creator makes files in `terminal/job-shell`. Engineer works in
  `terminal/repo-shell`, and so do the runs of OpenCode that make its changes.
- **It reads its material and writes on its own ground.** Open to both are the
  workspace outside its sensitive areas, the drafts and what a chat of theirs brought,
  and both write in job folders. Engineer reads the person's checkouts as well, and
  writes in its own copies of repositories. The files that hold a secret by their name
  stay closed.
- **What comes in or goes out has a tool.** The shell has no network. `image_fetch`
  brings Creator a picture or a font, `film_fetch` and `youtube` a film.
  `repository_open` brings Engineer a copy and `repository_deliver` sends its branch;
  and since code is not built without its packages, a command of Engineer's that asks
  for them (`online`) reaches the hosts they come from, and no folder but the one it
  works in.
- **One rule for every hand it has.** The runtime sends the file tools, and the
  local pictures a model is shown, through the same shell, and `audio_analyze` and
  `video_analyze` do so with a recording or a film a model is to hear or watch. So
  the agent has no second set of rules for the same files.
- **What a command leaves running ends with its chat**, and is ended by the plugin:
  one command of a sandbox may not signal what another one started.
- **No tool runs in a chat that kept another shell.** The runtime gives a chat the
  shell it was made with until a client opens it again. An agent's chat from before
  its sandbox would work on the open machine when a teammate writes to it, so the
  plugin refuses every tool there and says that the chat has to be opened.

## Why

- A picture, a sound and a film are made with programs: a crop, a cut-out, a page a
  browser draws, a fade, a mix, a cut. So is a change to code, which is only known to
  work once it ran. A tool for each step would never be complete, and an open
  shell reaches the person's keys, mail and repositories from a line in a page or an
  issue it was asked to look at.
- A package that is installed runs its own program with all that the command may
  reach. Kept to one folder, it finds nothing there but the repository.
- A card does not hold a shell. `python3 make.py` is one command whatever the
  script does, so the person approves a name. And where a teammate, a group or a
  schedule asked, nobody is there to answer: the command fails, and the job with
  it.
- Refusing the shell in such a turn (`guards/person-turns`) suits the Assistant,
  whose shell works for the person. An agent whose work is done there would have
  nothing left to do it with.
- A container holds as well, but needs a daemon that may be down, has none of the fonts
  the person's texts are set in, and runs none of what is built for macOS.
- The graphics processor is the one device it has, since a film is not finished in
  time without it: a scene with light and shadow takes a second a frame. The shaders
  it translates are kept in a cache of this shell's own, so that nothing a command
  leaves there is run by a program outside.

## Do not

- Open the network, the clipboard or another service for one command. What a job
  needs from outside gets a tool that can be held.
- Point a setting that opens a folder (`read_roots`, `source_roots`, `tool_roots`) at
  one that holds logins or more than material.
- Give it to an agent whose work is the machine itself (the Assistant's terminal). What
  Engineer needs of the machine goes through `run_outside`, on a card.
- Fall back to the runtime's local shell where the sandbox cannot run.
