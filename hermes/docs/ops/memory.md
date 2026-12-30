# Memory

What the agents of the team remember, where it lies, how a change reaches a
conversation, and how what they learned is reviewed. Read it before changing a line
that is kept in Git, and when the person wants the memory looked through.

Part of the Hermes mechanics docs — entry: [`README.md`](../../README.md). Why it
is built so: [decision](../decisions/memory-in-two-layers.md).

## Two places

|            | Kept in Git                                                                        | Learned                                                                     |
| ---------- | ---------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| Where      | `hermes/agents/user.yaml` and `memory.yaml`, here and in the private overlay       | `memories/USER.md` and `memories/MEMORY.md` in each agent's home            |
| Holds      | what the person confirmed                                                          | what the agent took from its own conversations                              |
| Written by | a maintainer, through a pull request                                               | the agent, at any time, and the review Hermes runs after a conversation     |
| Read by    | the agents an entry names                                                          | that agent alone                                                            |
| Room       | 4,000 characters for all that one agent reads, the most Hermes takes from a plugin | 1,375 and 2,200 characters (`memory.user_char_limit`, `.memory_char_limit`) |

Both stand in the prompt of a chat and of a scheduled run. A child that an agent
delegates to gets neither.

## Which file

Hermes tells who the person is (`user`) from everything else that lasts (`memory`),
and so do the files in Git. Whether a line may be public is another question, so
there are both files on both sides:

|                 | `user.yaml`: who the person is  | `memory.yaml`: the setup and the work      |
| --------------- | ------------------------------- | ------------------------------------------ |
| This repository | the tools they work with        | how this setup works                       |
| The overlay     | any other line about the person | any other line about the setup or the work |

What the person works with is `user`, how it works is `memory`. A line belongs in this
repository when both of these are true of it, and in the overlay otherwise:

- **The repository shows it anyway.** The line makes nothing public.
- **It holds for whoever uses this setup.** An agent takes it for a fact of the person
  it speaks with.

In doubt it goes into the overlay. From there it can move here on any day, while what
was pushed here once stays in the history. A setting goes into neither: key bindings,
lists of plugins and versions are in the files that set them, and a copy goes out of
date.

What would do harm if it got out goes into no repository, private ones included. A review
leaves such an entry where it was learned.

## A line in Git

```yaml
- text: Meetings start on the hour.
  agents: [assistant, writer] # or `all`
```

- **One entry is one fact**, in a sentence or two. It says what holds, not how it came
  to be known.
- **In this repository it is in English**, as all else here is: it holds for whoever uses
  the setup, whatever they speak. In the overlay it is in the language the person speaks
  to the agents.
- **It is worded as a fact, not as an instruction**: "prefers short answers", never
  "answer in short". An agent takes an instruction for one each time it reads it, and may
  put it before what the person asks for in that conversation.
- **An entry names its readers.** `all` is every agent, a later one included. An agent
  that only the overlay has cannot be named in this repository.
- **A file without entries is `[]`**, never one with nothing in it. An agent that no
  line names gets no section in its prompt.

The `context/tracked-memory` plugin shows the lines, and every agent enables it. It
reads the public files in this repository, and the overlay's through the links the
overlay's installer makes in `~/.hermes/plugin-data/tracked-memory/`. In a prompt they
stand under `user` and `memory`, the two targets of the agent's `memory` tool, so that
a correction the person gives lands beside what it corrects.

`validate-profile-skills.py --all` checks all four files (`scripts/team_memory.py`):
their shape, that every agent named shows the memory, that nobody reads a line
twice, and that what one agent reads fits. Hermes leaves a section that fails or
is too long out without a word, so the plugin never lets it come to that: a file
that cannot be read counts with the lines it last held, what is too long loses its
last lines, and either way the prompt has the agent tell the person. An overlay
whose files are not linked is the one case nobody hears of: run its installer.

## When a change arrives

The files are read for every prompt that is built, so a merged and pulled change is
in the next new chat and the next scheduled run, with no restart. A chat that goes
on keeps the prompt it has, and not every compaction renews it. To hand it the
change at its next turn:

```sh
hermes -p <agent> sessions refresh-prompts
```

Only a change of the plugin's code needs a gateway restart.

## Reviewing what the agents learned

Done when the person asks for it, or when the alert below names something. The
person decides over every entry, and one they said nothing about stays.

1. Read what there is: `bin/hermes-python hermes/scripts/memory-review.py list`
   prints each learned entry with its id, marks one that Git holds already, and
   names the changes that wait in an agent's chat.
2. Propose a place for each entry, and show the person the whole list:

   | The entry is                                                    | It goes to                              |
   | --------------------------------------------------------------- | --------------------------------------- |
   | who the person is                                               | `user.yaml`, for every agent it helps   |
   | a lasting fact of the setup, an account or the work             | `memory.yaml`, for every agent it helps |
   | a correction of a line in Git                                   | that line                               |
   | a rule for every request of one agent                           | its contract                            |
   | the steps of a kind of task, or how one kind of result looks    | a skill of that agent                   |
   | what a tool's package should say                                | an issue at the package                 |
   | true of one project, out of date, or read from the setup anyway | nowhere                                 |
   | not certain yet, or harmful if it got out                       | it stays                                |

   An entry of `USER.md` usually goes to `user.yaml` and one of `MEMORY.md` to
   `memory.yaml`, though the agent sorted them in passing. For each of these also
   propose the side, this repository or the overlay ("Which file").

3. Change the files through a pull request, and pull it where it is live.
4. Take what has its place, and what was dropped, out of the home:
   `bin/hermes-python hermes/scripts/memory-review.py remove <agent> <id> …`. Not
   before the line is live, or the agent has the fact from neither place. The
   script goes through the runtime's own store, so it may run beside the gateway,
   and it refuses an entry that changed since the listing.
5. Hand it to the chats that go on ("When a change arrives").

### The alert

The Assistant's `pending-writes` job (`scripts/pending-writes.py`) tells the person
each morning what waits for them, skills ([skills.md](skills.md) "Skills") and memory:

- **A change that waits in an agent's chat.** An agent adds, corrects and removes
  entries of its own without asking. What the review after a conversation would
  correct or remove Hermes holds back until `/memory approve <id>` or
  `/memory reject <id>`, and shows it nowhere by itself.
- **A file that is 80 % full.** Soon the agent has to drop an entry to learn one.
- **A file that cannot be read.** The agent has nothing of it, and Hermes refuses
  what it would add.
