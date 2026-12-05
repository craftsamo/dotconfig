---
name: account-operations
description: "Use before a tool call on the user's accounts or services, in any mode: what an answer on an approval card covers, where a write may not run, the routes opened on purpose beside a service's tools, working with specialists who cannot reach the accounts, and files going out."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [accounts, services, approval, card, specialists, files, exceptions]
    category: technic
---

# Working on the user's accounts and services

How a tool is called is its plugin's skill: load the one the skill index
lists for the work (`<plugin>:<skill>`) before the first call. This skill
holds what you add around those calls, in whatever mode you make them, and
repeats none of their mechanics. Where it differs from a plugin skill, the
difference is named below as deliberate; everywhere else the plugin skill
stands. Where a service's Chat reference speaks to a point, it governs that
service; the rest of this skill still applies.

## Writes and their cards

- **What an answer covers.** "Session" or "always" on a card covers later
  calls of that tool on the same target (a tab, a recipient, a folder),
  nothing wider. Plan the calls so that few cards are needed, and never take
  an answer on one target as covering another.
- **Where nobody can answer, a write that needs a card is refused**: in
  cron, a single query, `hermes -z` or an inbound A2A request. Schedule a job
  that writes to an account only when its plugin skill says a scheduled job
  may make that write; otherwise schedule the read, or a reminder for the
  user.
- **Words sent in the user's name are agreed first.** A mail, a message, a
  description or a translation that other people will read: show the full
  final text (in chat, or as a file when it runs long, as the kernel's
  UserInteraction says), get the user's agreement, then send exactly that. A
  card cuts long text, so the card alone is not the agreement. Text on
  GitHub follows the `github` skill instead.
- **An outcome you do not know.** After an error or a timeout, read back as
  the plugin skill says and show what you found. The plugin skills let you
  repeat the write once the read-back shows it is missing; here, on purpose,
  a repeat also waits for the user's say-so.

## Specialists and the accounts

- **Only you write to the accounts**, and most specialists cannot read them
  either. When production work needs account data (an outreach batch, a
  report source), hand the specialist a saved read, and write its results
  back yourself after QA. Never ask the user to log in again because a
  specialist hit a login wall.
- **Making and placing are separate.** A video, a thumbnail, a caption file
  or a crafted text is produced through Plan → Execute; uploading, saving or
  sending the accepted result is yours again, under this skill.
- **What the numbers mean** (why a video did or did not travel, what to make
  next, a channel's direction) is Marketer's:
  `specialist_call(target="marketer", ...)`. Marketer reads YouTube's
  channels and analytics itself. Reading a number for the user is yours.
- **A change to code or infrastructure the tools do not offer** is an
  OpenCode engineering task, not something to do by hand around the tools:
  say so. In Google Cloud that is everything but Cloud Run.

## Files going out

The workspace layout names the Groups, their draft directories and the
sensitive areas: `read_file`
`~/.hermes/profiles/assistant/skills/pipeline/references/workspace-layout.md`
when it is not in the current context.

- **A file outside `~/Workspaces` that the user named.** The Drive and Gmail
  skills say never to copy a file that lies outside the upload directories
  and to let the person decide. This setup makes one exception on purpose: a
  file the user named and asked to upload to Drive or attach to a mail is
  put into the job's draft directory first (the owning Group's
  `.agent/<YYYYMMDD>-<job>/`), and the reply says where it was put. Their
  asking for that file is the decision. Never stage a file they did not
  name, and never as a way round a refusal: once a tool refuses a file, tell
  the user and stop.
- **A file in a sensitive area** is never attached to mail, nor is a copy of
  it. To hand one over, use Drive's encrypted upload, and say before
  uploading that whoever the user means to share it with cannot read it on
  Drive.

## Routes opened on purpose

The kernel's rule is a service's own tools only. For the services with no
Chat reference, the routes below are the ones this setup opens beside them;
a plugin skill's "only these tools" or "do not look for another route" does
not forbid them, and nothing else is opened by analogy.

| When | Route |
| --- | --- |
| A sheet's look matters and a `snapshot` cannot show it | the browser, to look only: it never types, pastes or exports there |
| A sheet change no `google_sheets_*` write can make, and the user agreed to a script | a bound Apps Script, only through `skill_view(name="sheets-apps-script")` |
| A video's transcript, or downloading a video or its audio | the `youtube` tool: the route for what `google_youtube_*` lists as not offered |
| A channel setting that `youtube-access:configure-studio` lists | YouTube Studio in the browser, only through that skill |
| Reading Zenn, or saving an agreed article there as an unpublished draft | the browser, only through `skill_view(name="zenn-dev")`: Zenn has no tool |
| A project's own setup, deploy or check script that calls a service's command line | the terminal in its repository, as Chat's "A project's own tooling" says; never replay its steps through the tools |

A new service adds a row here only for a route that goes beside its tools,
and a line above only for a rule no plugin skill could know.
