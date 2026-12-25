# Topology and operating layers

> This describes the profiles from before the switch to the agent team, whose
> topology is [`../agents/README.md`](../agents/README.md). #917 rewrites it.

Process topology, the multiplex gateway and A2A peer graph, delegation layers, the profile roster, the per-profile operating layers and the shared entry/rollout contracts. Read it before changing profiles, peers, toolsets or a rollout. Part of the Hermes design docs — index: [`PROFILES.md`](../PROFILES.md).

## Topology

```
   human (terminal)     human (Hermes app / CLI)
          │                │
        default        assistant   ← the PRIMARY
         (CLI)              │      (all profiles are served by ONE multiplex
          │                │       gateway process, hosted by default)
   delegate_task           │
   only          ┌─────────┴─────────────────┐    peer graph (specialist_call; A2A = localhost HTTP):
                 │ resident sessions         │      assistant → creator marketer writer researcher (+ resident searcher)
                 │ delegate_task             │                  + image-creator video-creator audio-creator
                 │                           │      creator   → researcher (+ resident searcher)
                 ▼                           ▼      marketer  → researcher (+ resident searcher)
        <specialist> session     anonymous subagents      (writer / researcher / hands: receive-only;
        run by the gateway                       searcher: no endpoint — resident only)
```

The assistant is the one **primary**: the front door, reached in the Hermes
app (and the CLI). The assistant, Creator and Marketer reach the specialists
only through `specialist_call` against configured targets, never a direct URL.
Creator and Marketer are the Assistant's advisors; each calls only Researcher
and Searcher, and
the human reaches Marketer directly in a CLI session.
writer, researcher and the three hands serve inbound A2A but initiate nothing;
searcher has no A2A endpoint. Heavy interactive work runs in **resident sessions** (a
persistent `hermes -p <specialist> chat` started by `specialist_call(kind="work")`
and supervised turn by turn); short `kind="inquiry"` requests use configured A2A
peers. Hands have no
delegation tools. Allowlists, completion, ownership and failure handling:
[specialist-calls](./profiles/specialist-calls.md). Work where conversation adds
nothing runs as a cron job.

### Multiplex gateway and A2A peer graph

- **One gateway** — default, with `gateway.multiplex_profiles: true` — serves
  every profile directory under `profiles/` (there is no allowlist; a profile
  leaves only when parked by `hermes -p <name> gateway stop`, so never run that
  on a role that must stay reachable). It hosts their adapters, the A2A
  endpoints and ticks each profile's cron store; secondary
  profiles never start their own (see [operations](./operations.md) "Gateway as
  a persistent service"). Profiles without platforms (searcher) are served
  too, so each carries `secrets.command` like the rest.
- **A2A ports** are per-profile config in `platforms.a2a.extra.port`, not an env
  var (the process env is shared by every multiplexed profile): creator `:9903`,
  marketer `:9904`, writer `:9905`, researcher `:9906`, image-creator `:9907`, video-creator `:9908`, audio-creator `:9909`.
- **Peer lists** live per profile in `a2a_agents` (the graph above) with
  `timeout: 310` — the 120 s caller default undercuts the 300 s server reply
  window. Enforcement is config plus operating contract, not a plugin hook.
- **Secrets.** Under multiplex each profile's keys come from its own
  `secrets.command`, never the process env: [`models-auth.md`](./models-auth.md)
  "Secrets layering".

## Two delegation layers

|            | Resident session                                                    | `delegate_task`          |
| ---------- | ------------------------------------------------------------------- | ------------------------ |
| Worker     | **named profile** session with living context                       | anonymous subagent       |
| Dialogue   | conversational turns (feedback in minutes)                          | none — one shot          |
| Durability | session registry + durable-path files                               | dies with the turn       |
| Requires   | a `specialist_call` caller; the gateway runs the turn               | nothing                  |
| Use for    | **default for heavy work**: anything you expect to give feedback on | in-turn parallel lookups |

**Fallback story:** a resident turn runs inside the multiplex gateway
([specialist-calls](./profiles/specialist-calls.md)), which the turn's client
starts when none is running: resident sessions need a gateway that is reachable
or can start, and cron for fire-and-forget work needs it running.
`delegate_task` needs only the caller's own turn. A specialist may itself call
`delegate_task` during its run.

## Profile roster

Each role's detail is in its doc under [`profiles/`](./profiles/); `terminal.cwd`
is `.` (launch / task workspace) except the assistant's `~/Workspaces`.

| Profile           | Role                                                                                                                                    | Front door           | Gateway               |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------------- | -------------------- | --------------------- |
| **default**       | CLI front door — neutral baseline for chat and inline work, no specialists; hosts the multiplex gateway                                 | CLI                  | host                  |
| **assistant**     | primary: front door, non-creative quality gate, GitHub bookkeeping; drives OpenCode ([opencode-tools.md](./opencode-tools.md))          | Hermes app + CLI     | served                |
| **researcher**    | depth kinds investigate / compare / verify / advise; serves assistant/creator/marketer, cards refused                                   | — (A2A receive-only) | served (a2a :9906)    |
| **searcher**      | retrieval kinds lookup / sweep / hunt; resident sessions only, cards refused                                                            | — (specialist)       | served (no platforms) |
| **creator**       | the Assistant's creative advisor: directions and located revisions; never produces or commissions ([creator.md](./profiles/creator.md)) | — (Assistant only)   | served (a2a :9903)    |
| **image-creator** | still-image hands: runs one `<subject>/<verb>` leaf from a filled form; answers only the Assistant                                      | — (A2A receive-only) | served (a2a :9907)    |
| **video-creator** | video hands: runs video leaves from approved forms; answers only the Assistant                                                          | — (A2A receive-only) | served (a2a :9908)    |
| **audio-creator** | audio hands: speech, sfx, music (instrumental only) and mix (finished sources, never synthesis); no claims of listening                 | — (A2A receive-only) | served (a2a :9909)    |
| **writer**        | reader-facing prose and producer-facing scripts from released units; draft-only, never publishes; serves the assistant                  | — (A2A receive-only) | served (a2a :9905)    |
| **marketer**      | strategy advisor, read-only toward every service; clients execute ([marketer.md](./profiles/marketer.md))                               | CLI + Assistant      | served (a2a :9904)    |

### Toolsets

A profile's top-level `toolsets` is its role's native capability allowlist (see
each profile's `config.yaml`).
`platform_toolsets.<platform>` is the effective runtime allowlist and stays
granular: the composite `hermes-cli` toolset expands to a
broad surface and strip default-off tools such as `video` / `video_gen`.
Top-level `toolsets` mirrors the role.

- **Messaging lists.** Every profile keeps its `telegram` and `discord` lists
  empty, and no profile runs a messaging bot: the Assistant sets both platforms
  `enabled: false`, the other profiles leave them unconfigured. The Assistant's
  app chat is a gateway `local` session that uses the `cli`
  list ([decision](decisions/mobile-access.md)).
- **A2A lists.** Every A2A-serving profile has an `a2a` list for its inbound peer
  sessions, usually narrower than CLI (Marketer's inbound A2A has no browser,
  terminal or delegation, so its browsing needs a resident session).
  `a2a` is also the name of the OUTBOUND toolset (the five default-off `a2a_*`
  tools); assistant, creator and marketer expose only `specialist` for
  outbound requests.
- **MCP.** Every platform list carries the `no_mcp` denial sentinel; a profile
  that needs an MCP server lists it explicitly in place of the sentinel, so
  future servers are never inherited.
- **Webapp and Hermes Mobile** sessions run the `cli` list, less the surface
  toolsets every profile disables ([mobile.md](./ops/mobile.md) "Tools and
  approvals").

Role split: **the assistant** plans with the user, supervises specialists,
performs the non-creative quality gate itself (see
[assistant.md](./profiles/assistant.md) "Assistant quality gate"), owns GitHub
bookkeeping and delivers; the **producer** self-verifies before reporting. The
normal flow stays **searcher (retrieve) → researcher (synthesize) → OpenCode
(implement, driven by the assistant)**, with the **hands** (media) and **writer** (prose/scripts) as
production stages, and **creator** (creative direction) and **marketer**
(strategy) as advisors beside them; the assistant commissions the hands itself,
saves the resulting service drafts and the user publishes. User approval follows
the domain's checks.

### Planning ownership

Assistant coordinates cross-specialist outcomes as a Client. OpenCode plan runs
own code-grounded technical proposals and sequencing, which the Assistant agrees
with the user ([opencode-tools.md](./opencode-tools.md)); Client approval chooses scope and
important tradeoffs. A repository job's plan lives on GitHub (a parent issue
and its execution units, or one issue) unless the Client excludes the job;
the Assistant writes them through [github-tools](./github-tools.md) and
OpenCode runs only read them ([decision](./decisions/issue-driven-engineering.md)).
The private job record keeps the decision log and what is not for the
repository's readers. OpenCode session IDs are resume handles, not the only
durable copy of decisions.
Researcher and Searcher likewise own their role-specific proposals and unit
sequencing from Client purpose; they do not inherit cross-role orchestration.
Agreement, specialist self-check and caller acceptance remain distinct gates.

### Default is the neutral CLI baseline

default follows the assistant's workflow for what it does itself: its thin
`default-pipeline` adapter reads the Assistant's skills at
`~/.hermes/profiles/assistant/skills/` (kernel in `pipeline/`, workflows in
`<domain>/<destination>/<format>/`) for
conversation, lookups and inline work. It reaches no
specialist: it is no `specialist_call` caller, and
the resident script is run by that plugin alone, never by a profile.
Work for a specialist goes to the assistant, whose terminal face is
`hermes -p assistant chat`, and so does the acceptance of a specialist's
deliverable; code work goes to OpenCode, run by the person.
default also stays **neutral** — every `--clone` inherits its `config.yaml`, so
voice/character stays out — and lacks the assistant-only surface skills
(ccc-course-production, codebase-fact-finding). Keep default's `cron/` empty
and run no bots on it; bots and scheduled automation belong in named profiles.

For Assistant workflow routing, default discovers the same child names via a
bounded filesystem listing under that known root (the Assistant's skills
directory), reads the root common contract at `pipeline/SKILL.md`
and selected child `SKILL.md` with `read_file`, then relevant
details. It translates dependency names/file paths to canonical files even when
Assistant names are hidden from CLI `skill_view`; no generated index or extra
`skills.external_dirs` entry is needed. The Assistant's workflows
and Writer's workflows are not imposed on default's menu or its
clones. In raw content,
`${HERMES_SKILL_DIR}` is the owning child's directory, never the adapter's or
whichever skill was last loaded.

### Two working directories per worker

- **Direct / `delegate_task` work** starts in `terminal.cwd` — `.` (the launch
  dir) for most workers; pin an absolute path per worker for a fixed
  directory. `workspace/` is per-machine and never tracked.

## Operating layers (per profile)

Three per-profile layers, kept separate:

- **SOUL.md** — persona/voice, as instructions in `##` sections under `# SOUL`. The examples
  hold Identity, Style, Avoid and Defaults, and an agent's Role.
- **`agent.system_prompt`** (config.yaml) — the always-on _operating contract_: how the
  profile works each task. Workers open with "first action: load `<skill>`"; the assistant
  carries its chat-output contract + a compact work-routing tripwire here, kept out of
  SOUL so it survives. `/personality` shares this slot and would clobber it — don't
  use it on these profiles.

  Every contract also carries an always-on **safety floor** — the rules that must
  hold even when the profile's skill never loads: creator = the
  advisory floor (no production, no commissioning, no design that binds the
  producer, no verdicts; a recommendation is never approval); researcher = evidence integrity (no
  fabricated citations); searcher = link integrity (only URLs actually
  retrieved); writer = deliverable integrity (no fabricated
  facts/quotes/URLs; assumptions labeled; the selected leaf's applicable
  checks with explicit evidence gaps) + never publishes; marketer = the
  advisory + evidence floor (read-only toward every service: no posting,
  editor entry, draft saving or sending; traceable claims and no fabricated
  demand/metrics; user-owned commitments; a review is advice, never
  acceptance); the assistant's `service-drafts` technic carries the draft floor (exact
  remote-save consent before input; no publishing, scheduling or sending;
  reopened unpublished draft verification; uncertain effects never blindly
  retried) and its creative technic carries the hands floor (Budget/spend caps,
  exact approval relay, explicit upload consent); front doors = heavy work never
  runs in their own turn, deliverables are verified before delivery, and code
  changes only through an approved OpenCode build.
  Each profile also states its **MEMORY.md policy**: durable cross-task facts
  only (task state lives in git and the session; playbook-sized
  knowledge becomes a skill), and `user_profile_enabled` is off for workers —
  they never converse with the human.

- **skills/** — detailed, on-demand playbooks. Ownership types, placement,
  `learned/` creates and the `learned/` → `technic/` promotion:
  [ops/skills.md](ops/skills.md) "Skill placement" and "Skills". Every profile's root skill
  (`<profile>-pipeline`) is one tracked `pipeline/` directory (the
  Assistant's workflows sit beside it in tracked `<domain>/`
  directories); a
  worker adds
  tracked, directly selectable `technic/` leaves, the assistant reads private
  technics through `skills.external_dirs`, and default's `skills/pipeline/` is only
  the thin adapter. A plugin's own tool mechanics ship inside the plugin as
  `<plugin>:<skill>`. Each
  profile's pipeline and modes are in its doc under [`profiles/`](./profiles/)
  and [`hands/`](./hands/overview.md); the exclusions that matter here:
  - assistant → heavy tool-bound creative entries (`comfyui`,
    `touchdesigner-mcp`, `manim-video`, `ascii-video`) sit in `skills.disabled`:
    media production is the hands'. It reads the three hands pipelines for their
    forms; the commissioning lives in its `commission-<subject>` workflows and
    the `creative-commissioning` technic ([`broker.md`](./broker.md)).
  - creator has no technics. It reads the hands pipelines read-only for forms
    and option references, plus curated `media-craft-*` and HyperFrames
    knowledge skills for vocabulary; no production engines.
  - researcher's and searcher's technics each hold how to read one source
    (chain, venue or service) and a workflow loads them
    ([research.md](./profiles/research.md) "Technics").
  - writer → its language skill comes from the writing-tools plugin
    (`writing-tools:japanese-writing`, [writing-tools.md](./writing-tools.md));
    its one external skill is upstream `creative/humanizer`
    (explicit-request only).
  - marketer → its only external skill is the private `hermes-browser-relaunch`;
    Writer's pipeline is not readable there; no xurl/humanizer imports or
    publish engine.

  **Upstream wiring pattern.** Official `skills/` libraries attach per category
  directory, `optional-skills/` per individual skill directory, and unwanted
  names are pruned with `skills.disabled` — never `hermes skills install`,
  which would copy into the symlinked repo store. Setup-gated candidates stay
  on the backlog until their prerequisite exists: `sherlock` (docker image),
  `qmd` (~2 GB local models), `scrapling` (browser install), `parallel-cli` /
  `searxng-search` / `agentmail` / `page-agent` / inference.sh `cli`
  (accounts, keys, or servers), `jupyter-notebook` (JupyterLab + hamelnb),
  `media/gif-search` for marketer (`TENOR_API_KEY`), and the `mlops/`
  library (HF-account-centric).

## Entry loading contract

Assistant, Creator, Researcher, Searcher, Writer and Marketer expose
their modes, phases or workflows as independent child skills of an invariant
root kernel: the workflows of the Assistant,
Creator, Writer, Researcher, Searcher and Marketer (one per deliverable or
subject), sit beside theirs. Profile docs list only
their deltas to this shared contract:

- **Selection.** Re-select the applicable entry on each user/caller, judge/resume
  and completion turn, and BEFORE a midturn action changing mode, phase, domain,
  deliverable, unit, subject or scope.
- **Dependencies and reuse.** Direct entry still requires the full kernel (and a
  shared mode-common body where one exists), the selected entry and its required
  detail references in current context. Only full bodies present in current
  context are reusable — never a past load, loaded-record, summary or root preload.
- **Recovery.** If `skill_view` dedup returns unchanged with the body missing,
  recover via canonical `read_file`, following genuine `next_offset` truncation
  offsets; if a required body is still unavailable, stop the affected action —
  never an invented pass. Never evade dedup through aliases, alternate paths or
  artificial ranges. Read dedup and compression-aware resets do not guarantee
  that instructions remain visible.
- **No authority from loading.** Selection, reading or resume never grants scope,
  widens or resets approvals/grants/budget/coverage, restarts planning or replays
  completed work; a short approval advances the retained plan.
- **Shape.** No aliases for retired mode/unit skill names, no second common-mode
  index, no generated menu; detail references are reached through their entry,
  not discovered as independent skills. Nested entries, parent/sibling references
  and `metadata.hermes` are intentional exceptions to the generic
  skill-authoring validator; the repository validator and isolated runtime tests
  check the real owner. Never duplicate a kernel or shared reference to silence
  that portability check; the exception never authorizes a broken dependency.
- **Cached index.** The gateway caches its skill index in-process; manual file
  edits do not invalidate it, and a fresh session alone is not invalidation.
  A session keeps the index it was built with, across restarts too;
  `/reload-skills` tells a running session what was added or removed without
  replacing that index, and only `/new` starts one on the current index.

## Candidate rollout and cutover

- Validate paired public/private candidates offline in worktrees with an
  isolated HOME and their own overlay links. Never install or link candidates
  into live paths, run candidate install scripts against live homes, repoint live
  links, or weaken live Git/symlink ownership checks for a test. The agent
  team is the one candidate also tried online: its staging root runs its own
  gateway beside the live one, from its own home, lock directory and ports,
  links nothing into live paths and weakens no check
  ([`../agents/build.md`](../agents/build.md)).
- `scripts/verify-work-continuity.py` runs the strict Git/topology validator,
  paired tests and runtime regressions before cutover and after an upstream
  update; it never installs, restarts or migrates jobs. Offline suites prove
  discovery/read/dedup/recovery mechanics, not model selection, approval
  compliance or live service effects.
- Cutover needs explicit approval, a controlled gateway restart (refreshing the
  applicable gateway/resident/worker process index) AND fresh sessions; candidate
  validation authorizes none. Existing messaging histories are not presumed
  refreshed.
- Preserve the previous paired revisions and active-job decisions first. Cutover
  never replays active resident work or migrates/rewrites task artifacts, frozen
  outputs, grants or approvals; old sessions/grants are reconciled into a new
  release, not silently adopted. Rollback restores the paired prior configuration
  and matched caller/producer contracts — not frozen job state, saved drafts,
  user data or completed Git/remote effects.
