# The agent team

Hermes design docs — index: [`../PROFILES.md`](../PROFILES.md). Why:
[`../docs/decisions/agent-team.md`](../docs/decisions/agent-team.md).

This tree is what the installers build the Hermes homes from, and this document
is the topology of the running team. Where it says "today", it means the
profiles from before the switch, which
[`../docs/topology.md`](../docs/topology.md) describes. How the team is built,
tried and switched over: [`build.md`](build.md).

## Principles

- **One domain, one owner.** Each agent takes requests for its domain directly
  in its own Bot Chat in Hermes Mobile, plans and does the work by itself,
  checks what it made, and delivers it. Nobody accepts another domain's work on
  the person's behalf.
- **One writer per capability.** The owner of a capability is the one agent
  that writes through it or spends on it; other agents may read where their
  domain needs the evidence. [`ownership.yaml`](ownership.yaml) is the table.
- **The owner writes in a direct turn with the person.** An external write,
  through a tool or a browser, is made in a turn the person started in a
  conversation with the owner (its Bot Chat, another app chat or the CLI). A
  turn that another agent's `message_agent` started, a group-chat turn, a
  Kanban run and the turn a card's report starts make no external write, even
  where the runtime could show a card: the agent says what it would do and asks
  the person to approve it in its own chat. The guards refuse such a turn's
  writes where the runtime tells the turn apart; every agent's operating
  contract carries the rule everywhere.
  Three exceptions. A write inside a mandate the person approved on its own
  card (and a reduce) runs in the scheduled job it was made for, and no other
  automatic turn uses it. Engineer sends a branch of its own with its pull
  request to the person's own repositories whoever asked, a number of times a
  day: nothing lands by it
  ([decision](../docs/decisions/engineer-works-itself.md)). And a Kanban run
  makes [a few saves](../docs/access-common.md#approval-gate) of something new,
  a private draft or a note in the person's own tracker, where the person
  answered "always" for one in that agent's chat beforehand
  ([decision](../docs/decisions/agent-team.md)). What Creator makes is no
  external write, whoever asked for it: pictures and clips come out of
  subscriptions, sounds and films are made on this Mac, and a number a day holds
  the generations and what a model hears or watches of the work
  (`guards/media-spend`).
- **Asked for another domain's write**, an agent hands the request to the
  owner and tells the person where to approve it.
- **Reads are shared, approvals are not.** A grant, mandate or standing rule
  belongs to the agent whose card made it and covers that agent's writes only.
- **Approval follows what cannot be taken back.** The request is the approval
  of the work; a card is for what lands, reaches other people or costs money
  ([decision](../docs/decisions/approvals-by-reversibility.md)).
- **A core agent belongs to no project.** What a project needs comes with each
  request, and the agent finishes it by itself, whichever way it came in. It
  starts without skills and earns each one. Every agent of the team is one
  ([decision](../docs/decisions/core-agents.md)).
- **A check and a procedure are not an approval.** What an agent does without
  asking is still checked before it leaves the machine, and still follows its
  procedure ([decision](../docs/decisions/checks-are-not-approvals.md)).

## Roster

| Agent        | Domain                                                                                 | Writes behind its cards                                                          | Browser identity | Routines and routes                         |
| ------------ | -------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- | ---------------- | ------------------------------------------- |
| `assistant`  | Secretary: messages, mail, files, sheets, records, money; what reading can answer      | messaging-account sends, Gmail drafts, Drive, Sheets, Workspaces records, Stripe | its own          | what the person asks for; `ping` route      |
| `engineer`   | Any engineering, up to its pull request; GitHub, CI, releases, alerts, infrastructure  | GitHub, Cloudflare, Cloud Run, a command outside its sandbox                     | none             | what the person asks for                    |
| `writer`     | Any text, written, edited or judged, and its drafts on note and Substack               | note and Substack drafts; Substack publishing, scheduling and Notes              | none             | the texts the person asks for on a schedule |
| `marketer`   | What has to spread: posts, notices and launches, ready to go out; why one went nowhere | YouTube channel changes through the API                                          | none             | what the person asks for                    |
| `researcher` | Investigation, comparison, verification, guidance                                      | none                                                                             | none             | the watches the person asks for             |
| `searcher`   | What can be found out, answered with its sources                                       | none                                                                             | none             | the watches the person asks for             |
| `creator`    | Pictures, films and sound: any of them, made, changed or judged                        | none                                                                             | none             | the work the person asks for on a schedule  |
| `default`    | Neutral host of the gateway and the Webapp                                             | none                                                                             | none             | none                                        |

Each one's roster title and description come from `ownership.yaml`, and its model
chain from its configuration ([models](../docs/models-auth.md)).
Secrets reach an agent from the shared `global/` and `hermes/` folders,
its own `hermes-<agent>/`, and an access plugin's own sub-folder in whichever
agent enables that plugin. Every agent enables the Hermes Mobile connector,
with `mobile_device` off, so its cards and replies reach the phone.

## Each agent

What each agent takes from today's skills. "Folded in" means the useful
steps of a dropped skill move into the named leaf; a dropped skill's
references that hold acceptance or evidence rules go with them.

- **Assistant.** Built as Searcher, Researcher and Writer are, on a contract. It
  takes the person's messages, mail, files, sheets, records, payments and
  reminders, answers whatever reading can answer, in any field, thinks up a name, a
  plan or what to make with what the person settled before, and hands over what
  another agent makes or changes. A message that wants an answer comes back
  with the answer written, in the person's own tone. A send or a change goes to
  its card in the turn the person asks for it, with nothing agreed before it. It
  keeps the terminal, computer use and its signed-in browser for the person's own
  chat: in a turn a teammate, a group or a schedule started it reads and answers
  (`guards/person-turns`), and changes nothing but, in a Kanban run, a new Gmail
  draft the person allowed. It keeps the desk: drafts, inbox, trash, and the records
  of projects and people ([desk tools](../docs/desk-tools.md)).
- **Engineer.** It takes any engineering, whoever asks: a question about code, a bug, a change, a
  review, a script or a command run for its result, CI, a release, an alert, DNS or
  hosting. It does the work itself
  ([decision](../docs/decisions/engineer-works-itself.md)), in a shell that macOS's
  sandbox holds on every way in (`terminal/repo-shell`): there it reads the person's
  checkouts, changes its own copies of repositories alone (`repository_open`), and
  reaches no network but the hosts packages come from. What it made goes out as a
  branch with its pull request (`repository_deliver`), on the person's own
  repositories without a card and a number of times a day, on any other behind one. So
  a teammate, a group chat, a schedule, a webhook and a Kanban run get finished work
  too: an alert comes back as a pull request. A merge, a release, a deploy and a change
  in production ask on their card every time, in the person's own turn, and so does a
  command its shell cannot run (`run_outside`). The person merges, and works out a
  design in OpenCode, which no agent drives. Engineer and the Assistant write and send
  their own issues, mail and chat. It keeps the files a request leaves in the Group's
  `.agent/`, and the Assistant, which owns the registry, records a new repository.
- **Writer.** Built as Searcher and Researcher are, on a contract. It writes,
  edits and judges any text, whoever puts it out: mail and messages are still
  the Assistant's to send, and a pull request Engineer's to open. It writes the
  whole text in the turn that asked, with no outline or tone agreed first,
  looks up the facts it lacks, and follows the person's own voice where the
  text goes out under their name. What is pasted from the phone stands in the
  reply; an article for X or Zenn is handed over as a file. A draft goes to the
  card of note or Substack in the turn the person asks for it, with nothing
  agreed before it, and is read in the service's editor. Its release is a
  decision of its own: the person publishes on note, which offers no publishing
  tool, and says when a Substack post goes out and whether it is mailed.
- **Marketer.** It makes things spread: whoever asks, it hands over in the same
  turn the text that goes out, whole and ready to paste, with its place, its
  hour, what is seen with it and the replies to the likeliest reactions. No
  plan, option or question comes first. It settles four things: the aim, the
  part the person has toward these readers (or plays), the readers, with what
  they know and how they behave, and the place, with what it lifts. They choose
  the film, the picture or the words, the length and the voice, and the answer
  closes on them, so that the person can change one. It looks at the thing
  itself and at what was passed on or torn apart there these weeks. How one kind
  of text should look is the person's to show: their example becomes a skill for
  that kind alone, once they approve it. It writes the short texts itself and
  leaves long articles to Writer, pictures and films to Creator. The person
  posts, on every service but one: a change on their YouTube channel goes to the
  package's card in the turn they ask for it, and what only Studio changes they
  set themselves. It reads X, note, Substack, YouTube and the visits to the
  person's own sites, and has no terminal and no browser.
- **Searcher.** It answers in the turn that asked, settles which source is
  right, and leaves comparison, judgment and advice to Researcher. Its file
  tools keep to a job folder (`guards/file-scope`), a turn another party or
  Hermes itself started makes no job, and no way in gives it a terminal or a
  browser.
- **Researcher.** Built as Searcher is, on a contract and with no skill of its
  own. It takes a question whole and ends the turn on a conclusion: one side,
  how sure it is, and the strongest case against it. It reads X, YouTube, note
  and Substack itself, through the same read-only access as Searcher, so it
  finishes without another agent's answer. It reads with the model that judges,
  and uses children only for a list of dozens. It may look at an image, under
  the same guard as a file.
- **Creator.** Built as Searcher, Researcher and Writer are, on a contract, and
  one agent for all that is seen or heard
  ([decision](../docs/decisions/one-creator.md)). It takes any picture, film or
  sound, whoever asks: an icon, a cover, a diagram, a promotion, an explanation,
  a loop, a short out of footage, a narration, an effect, music, a mix, a
  conversion, or what is wrong with one. It hands over the finished piece in the
  same turn, with no plan, price, sample or choice before it, and makes what one
  needs of the others itself. It looks at the subject before it has an idea,
  takes an example apart before it follows it (`film_fetch`, `youtube`,
  `film-sheet`), and changes a file with programs where that is enough. It sets
  words and diagrams itself in HTML or SVG and draws a film as a page
  (`render-page`, `render-film`), in a shell that macOS's sandbox holds on every
  way in (`terminal/job-shell`); `image_fetch` brings a picture or a font from
  the web. Pictures and clips come out of subscriptions; the registered voices
  (`tts/character-voice`), music and effects (`audio_gen/sound-gen`) are made on
  this Mac. So there is nothing to approve: `guards/media-spend` holds the
  pictures, the clips and what a model hears or watches by a number a day each.
  It checks its work as the one who gets it would: a picture at its size of use,
  a voice by what it sounds like (`transcribe --kana`), a film or a sound
  through a model that meets it whole (`video_analyze`, `audio_analyze`). What
  somebody else recorded or filmed goes to that model only where the request is
  to judge it. It imitates no known voice and registers none. Another agent asks it
  in plain words, with a folder.
- **`default`.** Stays neutral: it hosts the gateway and the Webapp, owns no domain
  and takes no card.

## Working together

| Need                                                           | Use                                                                                                                                                    |
| -------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| An answer or a small piece from another agent                  | `message_agent` from the Bot Chat, with what the answer must respect and what is needed back; the sender waits up to 30 minutes                        |
| Work that runs past 30 minutes or takes several steps          | a card of the Kanban board ([kanban](../docs/ops/kanban.md)); the asker's chat stays free, and each report starts a turn in it                        |
| Several agents deciding together                               | a group chat ([rooms](../docs/ops/rooms.md)); nobody can `clarify` there, and a write it decides waits for the owner's own chat                        |
| A write in another domain                                      | the owner's own chat, where the person answers its card                                                                                                |

- `message_agent` is available only in an agent's canonical Bot Chat, on a
  root whose homes carry the managed-install marker, with
  `agent.bot_mode_protocol` on ([`build.md`](build.md) "The tree"), and in every
  turn of that chat. A request is answered by the recipient's final reply; after
  30 minutes the sender stops waiting and the reply stays in the recipient's
  chat. The asker may follow up on an answer. An exchange stops after four hops, a
  request and its answer counting one each; a message of the person's, or ten
  quiet minutes, starts the count anew.
- `orchestration/teamwork` refuses a request in a turn a teammate's message
  started, and one to the root agent
  ([decision](../docs/decisions/working-together.md)).
- `guards/kanban-cards` holds the cards: who makes or changes one, what a new one
  says, and a section of the prompt on how to work with them
  ([plugins](../docs/ops/plugins.md#guards)).
- The Assistant splits a request that spans domains into one request per owner
  and reports the combined result. It leads a group chat when the person wants
  one lead; who answers otherwise is the room's routing
  ([rooms](../docs/ops/rooms.md#setting-one-up)).
- Each owner checks what it made against its own acceptance rules. An agent
  that receives a piece checks only that it fits its own work; there is no
  second acceptance by the Assistant.

## Memory

- **Work memory** is divided by domain: each entry of today's `MEMORY.md` files
  goes to the agent that now owns its domain, and the person reviews the
  division before the switch.
- **What the person confirmed** is one entry in Git, with the agents that read it:
  in [`user.yaml`](user.yaml) who the person is, in [`memory.yaml`](memory.yaml) the
  setup and the work, here or in the overlay. What an agent learns by itself, about
  the person too, stays in its own home until a review
  ([`../docs/ops/memory.md`](../docs/ops/memory.md)).
- **Learned skills** go to the owner of their domain or are dropped, in the
  same review.

## Not carried over

- `specialist-call`, the resident runner and its handoff scripts, the
  specialist roster files, and the rules that make the Assistant the only
  front door.
- The A2A listeners and the `a2a_agents` peer entries: the agents reach each
  other through `message_agent`, and no other framework calls them.
- The Assistant's mirror workflows of Researcher's, Searcher's and Marketer's
  (`research/*`, `marketing/*`), its
  `creative/commission/*` wrappers and its `research-commissioning`,
  `writer-commissioning` and `creative-commissioning` technics, once their
  subject questions and acceptance rules are folded into the owners' contracts
  or leaves.
- Writes through a signed-in browser for Writer's and Marketer's domains: X,
  Zenn and YouTube Studio. Each needs a login the person keeps alive, and X
  prohibits scripting its website.
- Grants, approvals and mandates in force: what they cover is approved again on
  the new owner's cards.
