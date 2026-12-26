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
  in its own Bot Chat in Hermes Mobile, plans and does the work with its own
  workflows, checks what it made, and delivers it. Nobody accepts another
  domain's work on the person's behalf.
- **One writer per capability.** The owner of a capability is the one agent
  that writes through it or spends on it; other agents may read where their
  domain needs the evidence. [`ownership.yaml`](ownership.yaml) is the table.
- **The owner writes in a direct turn with the person.** An external write,
  through a tool or a browser, is made in a turn the person started in a
  conversation with the owner (its Bot Chat, another app chat or the CLI). A
  turn that another agent's `message_agent` started, a group-chat turn and a
  Kanban run make no external write, even where the runtime could show a
  card: the agent says what it would do and asks the person to approve it in
  its own chat. The guards refuse such a turn's writes where the runtime tells
  the turn apart; every agent's kernel, or its operating contract where it has
  no kernel, carries the rule everywhere.
  The one exception: a write inside a mandate the person approved on its own
  card (and a reduce) runs in the scheduled job it was made for, and no other
  automatic turn uses it. A media agent's spend is not an external write: it
  runs within the cost the person approved in the chat where they asked, even
  when another agent's request carries that approval.
- **Asked for another domain's write**, an agent hands the request to the
  owner and tells the person where to approve it.
- **Reads are shared, approvals are not.** A grant, mandate or standing rule
  belongs to the agent whose card made it and covers that agent's writes only.
- **Approval follows what cannot be taken back.** The request is the approval
  of the work; a card is for what lands, reaches other people or costs money.
  Engineer, Searcher, Researcher and the media agents are built on it, and the
  other agents keep the gates their kernels set
  ([decision](../docs/decisions/approvals-by-reversibility.md)).
- **A core agent belongs to no project.** What a project needs comes with each
  request, and the agent finishes it by itself, whichever way it came in. It
  starts without skills and earns each one. Searcher and Researcher are built so
  ([decision](../docs/decisions/core-agents.md)).
- **A check and a procedure are not an approval.** What an agent does without
  asking is still checked before it leaves the machine, and still follows its
  procedure ([decision](../docs/decisions/checks-are-not-approvals.md)).

## Roster

| Agent           | Domain                                                                                      | Writes behind its cards                                                          | Browser identity                    | Routines and routes                         |
| --------------- | ------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- | ----------------------------------- | ------------------------------------------- |
| `assistant`     | Secretary: messages, mail, files, sheets, records, reports, money; splits multi-domain work | messaging-account sends, Gmail drafts, Drive, Sheets, Workspaces records, Stripe | its own (Sheets views, Apps Script) | its own reminders and reports; `ping` route |
| `engineer`      | Repositories, OpenCode work, GitHub, infrastructure, dependency alerts                      | OpenCode requests, GitHub, worktrees, Cloudflare, Cloud Run                      | none                                | dependency-alert route and job              |
| `writer`        | Articles, posts and scripts through to their services                                       | note and Substack drafts; Substack publishing, scheduling and Notes              | none                                | none                                        |
| `marketer`      | Strategy, analysis and channel operations                                                   | YouTube channel changes through the API                                          | none (public pages, signed out)     | the X ranking watch                         |
| `researcher`    | Investigation, comparison, verification, guidance                                           | none                                                                             | none                                | the watches the person asks for             |
| `searcher`      | What can be found out, answered with its sources                                            | none                                                                             | none                                | the watches the person asks for             |
| `creator`       | Creative advice to the person and the media agents                                          | none                                                                             | none                                | none                                        |
| `image-creator` | Still images                                                                                | image generation spend                                                           | none                                | none                                        |
| `video-creator` | Video, and inspection of existing videos                                                    | video generation spend                                                           | none                                | none                                        |
| `audio-creator` | Speech, sound effects, music, mixes                                                         | speech, music and sound-effect generation spend                                  | none                                | none                                        |
| trading agent   | Trading, wallets, strategies (kept in the private overlay)                                  | wallet signing, Hyperliquid orders, strategy changes                             | none                                | the strategy gate                           |
| `default`       | Neutral host of the gateway and the Webapp                                                  | none                                                                             | none                                | none                                        |

Every agent keeps its present profile name; `engineer` is new. Each one's
roster title and description come from `ownership.yaml`. Model chains stay as
today's profiles have them, and Engineer starts from the Assistant's chain.
Secrets reach an agent as today: the shared `global/` and `hermes/` folders,
its own `hermes-<agent>/`, and an access plugin's own sub-folder in whichever
agent enables that plugin. Every agent enables the Hermes Mobile connector,
with `mobile_device` off, so its cards and replies reach the phone.

## Each agent

What each agent takes from today's skills. "Folded in" means the useful
steps of a dropped skill move into the named leaf; a dropped skill's
references that hold acceptance or evidence rules go with them.

- **Assistant.** Keeps its secretary technics (`account-operations` narrowed
  to its own services, `gmail-draft`, `message-reply`, `sheets-apps-script`,
  `cron-jobs`) and its private account guide. Its chat and mail writing
  workflows absorb Writer's `chat/message` and `mail/message`. Its kernel is
  rewritten around the secretary work, the Workspaces lifecycle and the split
  of multi-domain requests. Everything else on its shelves moves to an owner
  or is dropped (below), and its broad upstream skill mounts are narrowed to
  the secretary's own.
- **Engineer.** The person's delegate and on-call engineer: it carries a
  delegated job through OpenCode to open pull requests with the verification
  it ran, and watches dependency alerts, CI, releases and infrastructure. It
  has no kernel and no workflow index: its operating contract is its prompt,
  and its skills are read when the work calls for one, three procedures it
  follows in order (`commissioning`, `product-build`, `new-repository`) and
  three references (`github`, `github-tracking`, `rendered-web-ui`), drawn
  from the Assistant's engineering workflows and technics. It asks for no
  approval of a plan; a merge, a release, a deploy and the like ask on their
  card every time. It accepts a run's work before anything of it is
  published: on the person's own repositories the run then pushes its task
  branch and opens its pull requests itself; on any other, Engineer opens
  them behind its card with the wording agreed first. A repository's scripts
  and commands run inside a run, never in Engineer's own terminal
  ([decision](../docs/decisions/checks-are-not-approvals.md)). Only work that
  spans several pull requests or sessions is planned as issues
  ([decision](../docs/decisions/approvals-by-reversibility.md)). Engineer and
  the Assistant write and send their own issues, mail and chat; either may
  ask Writer for the wording of a piece through `message_agent`. Engineer
  keeps a job's files in the Group's `.agent/` when the job has files to
  keep, and asks the Assistant, which owns the registry and a Group's canon,
  to record a repository it created and, when the person asks, to move a
  file into the Group's `docs/`.
- **Writer.** Keeps its destination workflows, scripts and writing technics,
  and folds in the Assistant's article and X workflows and the technics
  `article-commissioning` and `service-drafts`, so one leaf carries a piece
  from the brief to its saved draft on note or Substack. A draft and its
  release stay separate decisions, and the person publishes a note draft: note
  offers no publishing tool. An X or Zenn piece is handed over as a file the
  person pastes into the service's editor. Writer checks its own pieces
  against must-pass items, with no numeric score and no second acceptance, and
  keeps a piece's files in the Group's `.agent/`.
- **Marketer.** Keeps its strategy, review and analysis workflows and
  technics; its kernel, `plan/channels`, `plan/campaign` and channel technics
  are rewritten for direct requests and for channel operations. The
  Assistant's `marketing/plan/campaign` and `marketing-commissioning` fold into
  them. Campaign pieces are asked of Writer and the media agents; Marketer
  checks what comes back for fit with the campaign only, with no second
  acceptance. Its YouTube API changes are behind the package's card; for a
  setting only Studio changes it proposes the value and the person sets it. Its
  browser reads public pages signed out, and numbers behind a login come from a
  tool or the person. The X ranking watch reports to its Inbox with a request
  for Engineer.
- **Searcher.** Has a contract and no skill of its own: no kernel, no workflow
  and no technic. It answers in the turn that asked, settles which source is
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
  the same guard as a file. Other agents' texts still name workflows it no
  longer has (`verify-claim-check` and the like): it reads such a name as the
  shape wanted.
- **Creator.** Keeps its `advise/<subject>` leaves; its kernel takes requests
  from the person and from the media agents. It mounts the media agents'
  pipelines and reads their forms and option references, never their
  procedures. A media agent gets a self-contained answer in that turn's final
  reply, saved as `advice.md` in the folder it names; the draft is form values
  only, and the media agent goes on with Creator's recommendation unless the
  person chooses another. Creator asks Researcher or Searcher only in a
  turn the person started in its Bot Chat.
- **Image, Video and Audio Creator.** Each kernel and every leaf that assumed
  a commissioning Assistant is rewritten: the agent fills its own form from
  the person's brief, decides what the brief leaves open with its own
  recommendation and states its assumptions, produces, checks and delivers
  the file there; the person asks for changes afterwards. The Assistant's
  `creative/commission/<subject>` wrappers and `creative-commissioning` fold
  their subject questions into one `brief.md` per subject, which the subject's
  leaves read. Only a spend (a generation or engine that costs money) and
  sending the person's file out are approved, once, in the chat where the
  person asked; no proposal, storyboard, preview or pick is an approval step.
  An agent that needs another medium asks its maker with `message_agent`,
  naming a folder of its job; it asks the person first, in its own chat, for
  the cost of any paid work it asks for and passes that cap, and the asked
  agent does the work within it, so the person never goes to another agent's
  chat. The `media-spend` guard refuses spend and uploads in a group chat, a
  Kanban run, a job and wherever no person is present. Long work runs as a
  background process whose exit wakes the agent in the same chat. Video
  Creator also takes the Assistant's `video-inspection` technic; the person
  answers an inspection's confirmation list, a file Video Creator sends, in
  Video Creator's chat.
- **Trading agent.** Designed in the overlay: it holds the trading skills and
  plugin skills, the strategies and the gate, and signs behind its own cards.
- **`default`.** Stays neutral: its adapter onto the Assistant's kernel is
  dropped, and its upstream mounts shrink to the neutral CLI's own.

## Working together

| Need                                                           | Use                                                                                                                                                    |
| -------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| An answer or a small piece from another agent                  | `message_agent` from the Bot Chat, with what the answer must respect and what is needed back; the sender waits up to 30 minutes                        |
| Work that runs longer (a video, a large survey)                | the person talks to the owner directly, or the asker tells the person that the owner continues in its own chat; the reply reaches the phone from there |
| Several agents deciding together                               | a group chat; each member turn stops after about 30 minutes and nobody can `clarify`; a write it decides waits for the owner's own chat                |
| Preparation that outlasts a conversation and needs no approval | Kanban, with the result handed back on the board                                                                                                       |
| A write in another domain                                      | the owner's own chat, where the person answers its card                                                                                                |

- `message_agent` is available only in an agent's canonical Bot Chat, on a
  root whose homes carry the managed-install marker, with
  `agent.bot_mode_protocol` on ([`build.md`](build.md) "The tree"). A request
  is answered by the recipient's final reply; after 30 minutes the sender stops
  waiting and the reply stays in the recipient's chat. An exchange stops after
  four hops unless the person writes again.
- The Assistant splits a request that spans domains into one request per owner
  and reports the combined result. It leads a group chat when the person wants
  one lead; otherwise everyone in the room answers.
- Each owner checks what it made against its own acceptance rules. An agent
  that receives a piece checks only that it fits its own work; there is no
  second acceptance by the Assistant.

## Memory

- **Work memory** is divided by domain: each entry of today's `MEMORY.md` files
  goes to the agent that now owns its domain, and the person reviews the
  division before the switch.
- **User-profile memory** is on for every agent and seeded at the switch from
  the Assistant's `USER.md`; each agent grows its own copy afterwards.
- **Learned skills** go to the owner of their domain or are dropped, in the
  same review.

## Not carried over

- `specialist-call`, the resident runner and its handoff scripts, the
  specialist roster files, and the rules that make the Assistant the only
  front door.
- The A2A listeners and the `a2a_agents` peer entries: the agents reach each
  other through `message_agent`, and no other framework calls them.
- The Assistant's mirror workflows of Researcher's, Searcher's and Marketer's
  (`research/*`, `marketing/*` except `plan/campaign`), its
  `creative/commission/*` wrappers and its `research-commissioning`,
  `writer-commissioning` and `creative-commissioning` technics, once their
  subject questions and acceptance rules are folded into the owners' leaves.
- The trading-advisor routing technic: the advisor becomes the owner.
- Writes through a signed-in browser for Writer's and Marketer's domains: the
  X and Zenn draft technics (`x-draft-post`, `x-draft-article`, `zenn-dev`) and
  YouTube Studio's (`youtube-access:configure-studio`, turned off in Marketer's
  configuration while the live Assistant has it). Each needs a login the person
  keeps alive, and X prohibits scripting its website.
- Grants, approvals and mandates in force: what they cover is approved again on
  the new owner's cards.

## State map outline

The outline is held as [`state-map.yaml`](state-map.yaml); the private overlay's
own map fills the rows that name the overlay. `scripts/team-state-migrate.py`
reads the old homes against it: its dry run writes a review file (the owner of
each memory entry and learned skill) and a report into a working directory
outside every repository, and nothing anywhere else. `--apply --to` carries the
reviewed state into the new homes and `--reconcile` compares old and new; the
run refuses until every review line has an owner, and a clean rerun writes
nothing under `--to` (it refreshes `reconcile.json`).

| Store                                                                   | From                              | To                                                                                   |
| ----------------------------------------------------------------------- | --------------------------------- | ------------------------------------------------------------------------------------ |
| `memories/MEMORY.md` entries                                            | every profile                     | the agent that owns each entry's domain, after review                                |
| `memories/USER.md`                                                      | Assistant                         | every agent, as its seed                                                             |
| `skills/learned/`                                                       | every profile                     | the owner of each skill's domain, or dropped, after review                           |
| strategy files (`hl-strategies/`)                                       | Assistant                         | the trading agent                                                                    |
| wallet records (send ledger, order log, new wallets, nonce)             | Assistant                         | the trading agent, so its caps and unresolved sends carry on                         |
| wallet quotes and mandates (`web3-wallet/`)                             | Assistant                         | not moved: made again on the trading agent's cards                                   |
| tracked cron jobs and webhook routes                                    | Assistant's `cron.d`, `webhook.d` | their owners' directories; a route's sender gets its new `/p/<agent>/` URL           |
| browser identities                                                      | Assistant, Marketer               | the Assistant's is made again from its Brave profile; no other agent has one         |
| the agent's own work files (`workspace/`, `plans/`, `assets/`, `pets/`) | every profile                     | the same agent, unchanged                                                            |
| caches, runtime state and the subprocess home (`home/`)                 | every profile                     | not moved: rebuilt in the new homes; a file needed from `home/` is recovered by hand |
| sessions, Bot Chats, cron run history                                   | every profile                     | not moved: they stay in the old homes at the recovery location                       |
| work in flight (OpenCode runs, specialist conversations)                | Assistant and specialists         | finished or recorded before the switch                                               |
| push pairing                                                            | root, Assistant                   | made again for every agent                                                           |
| Workspaces files, package state under `~/.local/state`                  | the machine                       | unchanged                                                                            |
