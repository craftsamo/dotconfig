# Access plugins — common contract

What the access plugins have in common: Discord, Telegram, WhatsApp, Signal,
Google, GitHub, Git, X, note, Substack, YouTube, Stripe and Cloudflare. Each
`*-access` doc inherits this one and records only its own differences; read it
first when changing or adding an
access plugin. Web3 follows the same approval and bypass-guard rules in its own
doc ([web3.md](web3.md)). One kind of write skips its card, and only inside a
mandate the user approved on a card of its own: a Hyperliquid order
([hyperliquid.md](hyperliquid.md)). A few saves of a Kanban run also go out with
nobody there, on an answer the user kept ([approval gate](#approval-gate)).
Part of the Hermes design docs — index:
[`PROFILES.md`](../PROFILES.md).

## Risk acceptance

Most of these plugins reach their service through an unofficial client, an
undocumented web endpoint or a browser session's cookies, which the service's
terms forbid or do not cover; the account can be limited or suspended at any
time. Whoever signs an account in takes that risk per service (each doc says
what it is), and the designs stay low-volume and client-like — paced requests,
no read receipts — rather than pretending the risk away. Google's (YouTube's included), Stripe's and
Cloudflare's own APIs are the exception; YouTube's transcripts and downloads
run yt-dlp and are not.

## Secret scoping

Hermes receives only shared secret layers: `scripts/keystow-env.sh` takes, for
the gateway and each profile's `profile-secrets.sh`, the items directly inside
the shared folders only, and keystow passes `hermes` the items directly inside
`global/` and `hermes/`, never a sub-folder's. An access
plugin's credential lies outside those layers, where its doc says: a keystow
item under a folder of the plugin's own (`hermes/<folder>/…`), with the
exposure its setup names (`explicit`, which no automatic launch receives, for a
credential an engine reads itself; `inject` for the Cloudflare pairs a profile's
secrets carry). WhatsApp, Signal, Telegram and Discord keep their sessions in the
engine's own store instead. Web3's wallet seed phrases and keys are `explicit`
items under `wallets/<project>/`, its RPC keys `explicit` items of
`hermes/web3-rpc/` ([web3.md](web3.md)). So it never enters any profile's secret scope or a
CLI session, and the engine reads it only when it needs it, never prints or logs
it; replacing one needs no gateway restart. Cloudflare's tokens are the one
exception: the secrets of the profiles that have the Cloudflare tools also take
the allowlisted pairs of `hermes/cloudflare-tools/`, so replacing one needs a
gateway restart (the filter and the rule:
[cloudflare-tools.md](cloudflare-tools.md#tokens)). Short rule:
[AGENTS.md](../AGENTS.md) "Secrets, auth and accounts".

## State directory and bridge process

State lives outside every repository and is private (mode 700). The cookie
service (note) keeps pacing timestamps, caps, locks and
the service's last verdict in `~/.<name>-access/`, with no secret; Stripe
keeps its key's last verdict there the same way. The
messaging plugins keep their mirror and outbox under
`~/.local/state/hermes-<name>/` (their docs say what else).

- **Refusal memory.** When the service refuses the session (expired, logged
  out, locked), the refusal is stored with a fingerprint of the cookie (12 hex
  characters of a SHA-256) and every later call is answered without contacting
  the service until the stored cookie changes. A rate limit stores its end and
  calls wait for it. Fresh cookies need nothing else reset.
- **Bridge process.** The code that holds a credential runs as a child process
  with a minimal environment (`HOME`, `PATH`, `LANG`, none of the gateway's
  keys), so the gateway's own Python does not hold the key or import the
  client. Where there is a venv it is hash-locked under `~/.hermes/local/<name>/venv`
  and never Hermes' interpreter (YouTube's yt-dlp bridge holds no credential);
  note's and Stripe's bridges are
  stdlib only and run under Hermes' interpreter in isolated mode (`-I`).

## Profile gating

The action list a profile gets is fixed when the plugin registers and checked
again by the gate, the handler and the engine, so naming an action outside it
is refused even though the tool is the same. Inbound A2A never reaches the
Assistant's account or write tools (the toolset is not in its `a2a` platform
toolset); a profile that answers a peer reads only when the turn's bound
profile home is its own, failing closed otherwise.

## Approval gate

A change that gets a card goes through Hermes' own gate
(`request_tool_approval`): the card in a Hermes app chat, a prompt in the CLI.
Denial, silence, a gate error and contexts without a human all mean nothing
was changed.

- **It runs only where a person can answer the card.** Hermes approves a
  plugin's card unasked under `--yolo`, `approvals.mode: off` and `hermes -z`
  (which switches YOLO on), and consults stored "always" approvals before its
  cron rule. So the plugin refuses itself in those modes, in cron, in
  single-query runs, on unattended platforms (`webhook`, `msgraph_webhook`,
  `api_server`) and wherever no interactive terminal, gateway or ask bridge
  exists. Note and Stripe use the shared check
  `plugins/_shared/human_gate.py` (`no_human`), which fails closed when
  Hermes' approval context cannot be read; it also refuses a write in a turn an
  automatic door started (`automatic_turn`: another agent's `message_agent`
  delivery, a `hermes chat -q` that a command of another turn ran (the same
  door), a group-chat member, a Kanban run, the report of a Kanban card, cron,
  a webhook or API-server run, inbound A2A), even where a card could be shown,
  so a write needs a turn
  the person started in a conversation with the agent. So does the guard of the
  third-party Signal, Telegram, Discord, WhatsApp, GitHub, Git, Cloudflare, X, Google and Substack packages
  ([signal-tools.md](signal-tools.md), [telegram-tools.md](telegram-tools.md),
  [discord-tools.md](discord-tools.md), [whatsapp-tools.md](whatsapp-tools.md),
  [github-tools.md](github-tools.md),
  [git-tools.md](git-tools.md), [cloudflare-tools.md](cloudflare-tools.md),
  [x-tools.md](x-tools.md), [google-tools.md](google-tools.md),
  [substack-tools.md](substack-tools.md)). A
  `delegate_task` child runs inside that turn with its parent's tools, or those
  its route leaves, and none of the parent's rules, so `write_refusal`, which
  note, Stripe and the guards of Signal, Telegram, Discord, WhatsApp, GitHub,
  Cloudflare, Google and Substack call, refuses it as well. A write
  inside a mandate (Hyperliquid) has no card to answer and runs also unattended; the mandate's bounds, checked at the
  write, take the card's place. Of the automatic doors only a cron run keeps a web3 no-card write, and only the
  Hyperliquid submit of what the strategy gate listed, such a mandate order included
  (`automatic_turn(allow={CRON})`); every other door refuses it. A mandate is stored by the one shared store
  (`plugins/_shared/mandate_store.py`) and its MAC key is the keystow item
  `hermes/<folder>/<key_prefix><PROFILE>` (the folder is the plugin's own),
  exposure `explicit`, which no launch receives.
- **A few saves run in a Kanban run**, in one that no other door started and by
  the agent itself, where the profile's `command_allowlist` already holds an
  answer for that tool and target, as an "always" on the approval of such a save
  wrote it (`plugins/_shared/card_saves.py`). The table is code and no setting,
  and holds only what makes something new that the person goes on with, a private
  draft or a note in their own tracker:

  | Save                          | Agent     | The answer covers                       |
  | ----------------------------- | --------- | --------------------------------------- |
  | a new draft on note           | Writer    | the account                             |
  | a new draft on Substack       | Writer    | the publication                         |
  | a new draft in Gmail          | Assistant | the account, whoever the mail is for    |
  | an issue, or a comment on one | Engineer  | the repository, one of the person's own |

  Without the answer the save is refused, also where yolo or approvals that are
  off would let it pass. A plugin of this repository checks its exact key itself.
  A package's guard lets the call on where an answer for the tool is kept and the
  runtime's gate would refuse any other target; under yolo, with approvals off or
  where `single_query_mode` approves it would not, so there the save is refused
  with an answer too. An issue is public at once where its repository is, so the
  GitHub guard also
  [looks at the call itself](github-tools.md#what-a-card-may-file).
- **Hook and handler both refuse**, so a write never depends on the hook
  having run; the hook refuses before any card, snapshot or file copy is
  built. The refusal says nothing was sent or changed. Reads are unaffected.
  Signal, Telegram, Discord, WhatsApp, GitHub, Git, Cloudflare, X, Google and Substack are the exceptions: their package handlers
  are not ours, so only the guards' hooks refuse, and the profile validator refuses a
  config that enables a package without its guard.
- **A card must outlast a tap.** Set `approvals.timeout` to 600 s where cards
  are answered from a phone; the examples have 60.
- **Every card has one shape** ([below](#card-shape)), so the user reads
  them all alike. Names and quotes are collapsed to one line and control,
  bidi-override and invisible characters are spelled out (`⟨U+202E⟩`), so other
  people's words cannot forge card lines. Long text is cut on the card with the
  rest counted, never refused; its full wording is agreed with the user in chat
  first.
- **The key binds the exact request, unless the action has a standing rule.**
  The allowlist key hashes the request (and each file's content), so "session"
  or "always" only repeats that identical one. `plugins/_shared/approval_tier.py`
  holds the exceptions: an action whose rule is `standing` gets a key bound to
  its target (a spreadsheet, a video, an account) when the card's own level is
  one the rule lists, ✅ unless it says otherwise, so one answer covers the
  later calls to that target. A card at any other level keeps the exact key.
  `scripts/tests/test_approval_tiers.py` pins the table
  ([decision](decisions/approval-tiers.md)).
- **Outcomes are never guessed, and a write is never retried.** A refusal
  known to happen before anything left reads `not sent` / `not done`; an
  ambiguous one reads `UNCERTAIN` and the Assistant checks with the user before
  any resend.

To try a write, ask the Assistant in a chat where its card reaches the user;
`hermes -z` can check reads, never a write.

### Card shape

Hermes shows a card as the reason on its own prompt, right after "Why it was
flagged: " and before the deadline line, as plain text (the chat does not
render markup in it). So a card has only lines to read by, and every one is laid out alike:

```
Signal · Send message            title: service · action, never "Label: value"
⚠️ They see it at once           what is at stake, one line with its marker
Account: +1 555…                 one fact a line
Chat: Alice (+1 555…)

--- Files (1, 1.2 KB) ---        a block per list, its heading counting it
- photo.png (image/png, 1.2 KB) in trip, sha256 1a2b3c4d5e6f

--- Text ---                     the free text last, under a heading that
see you                          names it (Text, Caption, Message…)
```

The marker means the same on every card, web3's included:

| Marker | When                                                                                                                                                                                |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ✅     | it stays the user's or can be undone: a draft, an own private target, an own wallet, a reduce-only order                                                                            |
| ⚠️     | it reaches or shows to others, or replaces what is there, and can still be dealt with afterwards: a message, a comment, a replaced draft, someone else's repository, added exposure |
| 🚨     | it cannot be undone or leaves the user's hands: a delete, publishing that cannot be taken back (an emailed post), funds leaving, a ban, an admin change, a mandate                  |

A card fits what the chat shows of a reason: 480 escaped UTF-16 units by
default, which is what the Hermes app and the CLI get (Hermes cuts at 500), and
a compact 290 for a messaging platform that shows less (Discord's limit, cut
at 300). On the Telegram and Discord platforms, which no profile serves, the
patched runtime gives the reason the room its short command leaves, most of
the message: 3500 units and 1200 (room kept for its approval mentions);
`card.py` reads that from the gateway it runs in, and every other surface, or a
runtime without the patch, keeps the short budgets. Facts the card marks as context go first when it is short of
room, then the free text is cut with the rest counted (on the compact card the
facts keep their room first, so less of the text shows); a card whose facts still do not fit is
refused, never shown cut. `plugins/_shared/card.py` builds this shape for the
access plugins, and the Hyperliquid trader builds its own cards in it
([hyperliquid.md](hyperliquid.md)). A wallet transfer on EVM or Solana keeps
a shape of its own, built and signed in the web3 engine ([web3.md](web3.md)).

## Chat files and archives

Telegram, WhatsApp and Discord take files someone sent and send the user's
files under the same rules. Each plugin's module holds its own lists and
passes them to the shared code (`plugins/messaging/_shared/archive_check.py`,
which is not a plugin and has no manifest); each doc records only its
differences. The Signal package keeps rules of its own
([signal-tools.md](signal-tools.md)); its guard runs the same unpacked guard.

- **Received files.** Programs are refused by name, declared type and sniffed
  content, and so are archive formats that cannot be inspected. Every saved
  file carries the macOS quarantine flag, so macOS asks before it opens an
  application or script from it.
- **Received archives.** A `.zip`, `.tar`, `.tar.gz`/`.tgz`, `.tar.bz2` or
  `.tar.xz` is saved only after the shared inspection (`vet_received`) passes
  on the downloaded copy: no program, installer, other archive, link,
  encrypted entry or escaping path, within the entry and size caps. Unlike a
  send, key and secret names and private key blocks are not refused (nothing
  here can leak), and source scripts are allowed: they do nothing until
  someone runs them. The listed file names are the sender's words, so they are
  cleaned of control, bidi and invisible characters and the result's note says
  they are data. A name that says zip or tar over other content, `.rar`, `.7z`
  and the like are refused, and the file is deleted.
- **Unpacking** (`unpack`, and `entries` for only some of the names or
  folders). The plugin unpacks the archive itself (`extract`), never a system
  tool, into `<name>.unpacked/` next to it. The saved archive is copied to a
  private folder and inspected again there, and the entries are written from
  that same copy, so nothing can change between the check and the unpacking.
  Each file is created below the new folder through descriptors that follow no
  link and overwrite nothing, with mode 0644 (the sender's execute bit is
  dropped) and the quarantine flag. Any failure removes everything written and
  leaves the archive saved. The unpacked files are for reading as data and for
  analysis with the Assistant's own scripts, kept outside the folder.
- **Never run what was received.** Each plugin's hook blocks a terminal call
  that would run a file inside a `*.unpacked` folder (an interpreter or a path
  as the command, `source`, `open`, `chmod`, `xattr` changing the quarantine
  flag, build and package tools, `find -exec` and `xargs`). Reading (`cat`,
  `head`, `grep`, `jq`, `file`, `ls`, `cp` out) and `python analyze.py
<folder>/data.csv` are not blocked: the script that runs is the
  Assistant's, and the data is only read. It is a pattern match on the call's
  text, not a sandbox; a file copied out of the folder, a script that loads a
  file inside it (`pickle`, an unsafe `yaml` load, a notebook, a macro) or a
  changed working directory kept from an earlier call are not seen. The
  execute bit, the quarantine flag and the Assistant's own rules are the other
  layers.
- **Files sent** come only from `~/Workspaces`, judged by real path, so a link
  that leads out counts as outside. Refused always: paths through key or
  settings folders, key- and secret-like names, installers and programs (by
  name and by sniffed type), archives other than the ones below, anything
  containing a private key block anywhere in the file, empty files. **Source
  scripts** are sent like any other file if the sniffed type says script or
  plain text too: a `run.sh` that is really a binary is refused. A bundle or
  shortcut (`.app`, `.command`, `.lnk`) is not a script.
- **Archives sent** (`.zip`, `.tar` and its compressed forms) are read, never
  unpacked to disk. The first bytes must match the extension, so a ZIP named
  `photo.jpg` stays refused as an archive by content. Every entry is held to
  the sender's rules for a single file, plus a plain relative name (no `..`,
  absolute or backslash path), a regular file or folder (no links, devices or
  pipes), not another archive, not encrypted. Source scripts are allowed
  inside an archive as they are alone: each sender passes `allow_scripts`, and
  `SCRIPT_FILES` / `SCRIPT_MIME` in the module say what counts as a script, so
  the plugins agree. Entry count and unpacked size are capped, counted from the
  bytes actually read rather than the sizes the archive claims. One bad entry
  refuses the whole archive and the message names it. Formats the standard
  library cannot read (`.rar`, `.7z`, a bare `.gz`) and ZIP-based programs
  (`.jar`, `.apk`, `.ipa`) stay refused; Office files are not archives here.
  A file that changes while the send is prepared, the inspection included, is
  refused.

## Bypass guard (Ways around the tool)

A `pre_tool_call` hook blocks terminal calls and file-tool calls whose text
names the plugin's engine, state, credentials, client libraries or raw API.
Terminal calls naming the plugin itself are blocked too, since importing the
engine would skip the hook; file tools may still read the plugin source. It is
a pattern match on the call's text, not a sandbox: the approval gate is a
guarantee for the tool and a policy for everything else. The patterns live in
each plugin's module (named in its doc); never copy them into docs.

The third-party git package's guard also restricts terminal git and protects
its installed directory, including real paths and profile copies; its scope
and limits are in [git-tools.md](git-tools.md).

A CLI the plugin owns (`gcloud`, `wrangler`, `stripe`, `signal-cli`, `wacli`)
counts where a command runs it: `plugins/_shared/shell_commands.py` reads the
line as a shell would (quotes, separators, substitutions, `bash -c`, `eval`,
`trap`, wrappers such as `env` or `sudo`, package runners such as `npx` and
`pnpm exec`). A mention passes as an argument of a command known to treat its
arguments as data (`grep -n 'gcloud auth' scripts/deploy.sh`, `sed`, `cat`,
`echo`, `git log`), so reading a project's scripts and docs is never a way
around. The plugin's strict pattern judges the whole line instead when
another command names a CLI in its arguments (`ssh host gcloud`, an inline
`python -c`), or when the reader cannot follow the line (a here-document, a
command name from an expansion, a shell or interpreter reading its code from
input).

Every profile enables `guards/keystow-interactive`. It blocks `keystow` and
`keystow --` in the terminal tool: either can open an interface that changes
items, and a wrapper can supply a terminal. The guard checks foreground and
background calls alike, with or without a pty. It uses `shell_commands.py`
to find commands and falls back to matching the name if parsing fails.
On a parsed line, data (`grep keystow notes.md`), metadata and help
(`keystow ls`, `keystow --help`) pass this check. Each plugin's own checks
still apply. The guard cannot inspect scripts, later input to a running
process or desktop automation.

In a project, the Google, Cloudflare and Stripe guards also let the project
run its own tooling. A project is a Git repository under `~/ghq` or
`~/Worktrees` that the call names as its working directory (`workdir`, or a
leading `cd <absolute path> &&`); Hermes' own configuration (this checkout,
the private overlay and their worktrees) never is one, since its scripts
change Hermes itself. There the project's entry points and scripts (`nps`,
`make`, `./scripts/…`, `node scripts/…`) are not unknown commands, and a CLI
the plugin lists as a project dependency runs through the project's package
manager when the project has it in `node_modules/.bin` (`pnpm exec wrangler
deploy`), never as a download (`dlx`, `npx -y`). The CLI run directly, or
named in an entry point's arguments, is judged as anywhere else. What the
project's tooling runs uses the user's own CLI logins (`~/.config/gcloud`,
wrangler's), not the tools' credentials. Code:
`plugins/_shared/project_place.py`.

## Setup (shared)

- Store a credential with the command its doc gives, pasted at the hidden
  prompt: `keystow set hermes/<folder>/NAME … --exposure explicit` (the
  exposure its doc names; web3's wallets and RPC keys: [web3.md](web3.md)).
- Cookie capture: sign in in a private browser window, copy the cookie from
  DevTools → Application → Cookies, close the window **without logging out**
  (that ends the session), and paste it at the hidden prompt of that command.
  Fresh cookies after a refusal are stored the same way.
- Enabling a plugin means its toolset in `toolsets` and `platform_toolsets`,
  the plugin in `plugins.enabled` and a gateway restart; changing its code
  needs a restart too, a new credential does not.
- The launcher (`launchd/<name>-access-launchctl.sh` or `scripts/<name>-access.sh`)
  has `status` (credentials by presence only) and `install`. After bumping an
  engine pin, recompile the lock (command in `requirements.in`), run `setup`
  (or the launcher's equivalent) and `restart`: `install` builds the venv only
  when it is missing, so an existing venv keeps the old dependencies silently.
