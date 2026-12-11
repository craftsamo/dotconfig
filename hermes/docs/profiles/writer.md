# Writer

Writer's kernel and workflows, the technics, per-deliverable notes, craft and editorial QA, and the Japanese inspector. Read it before changing a Writer workflow, its QA contract or the inspector tool. Part of the Hermes design docs — index: [`PROFILES.md`](../../PROFILES.md).

## Kernel and operations

Writer has one shared contract, the kernel `writer-pipeline` at
`profiles/writer/skills/pipeline/SKILL.md`, category `writing`. Its
`<Operations>` block holds what every deliverable shares: the common inputs, one
procedure for each of the three operations, the QA floor and the report shape.
The operations stay distinct: write constructs a usable artifact, edit changes
only the authorized scope, and analyze supports findings without replacing its
target. A request to edit or evaluate a target selects the operation for that
target. A request no installed workflow serves returns to the requester, never
to a generic fallback or a restored review pipeline.

- A text in a named person's or character's own name takes its voice from the
  `characters` package for every deliverable (kernel `<Voice>`): Writer reads
  the guide and medium examples itself, the requester names only the slug, and
  requester acceptance checks the text against that guide.
- Japanese text in every deliverable follows the `writing-tools:japanese-writing`
  skill's workflow, which the kernel maps onto write / edit / analyze (package:
  [writing-tools.md](../writing-tools.md)); the workflow adds its
  deliverable-specific checks.
- Humanizer is explicit-request only, and no legacy four-pass/lint inspection
  runs in addition to a workflow's checks.
- Writer does no pre-draft consultation. A released outline is a write unit;
  other advice about a text that does not exist returns to the requester as
  unsupported. Every Writer execution entry follows the shared
  [entry loading contract](../topology.md#entry-loading-contract).

## Writer workflows

A Writer workflow holds one deliverable's inputs and rules: its `## Inputs`, and
its rules for `## Write`, `## Edit` and `## Analyze`, applied with the kernel's
procedure for the operation. Writer selects the workflow from the deliverable's
destination and format, not its length; for a script, from the kind. It
applies the kernel, the workflow's section for the current operation and any
technic the workflow names, and reads a workflow with `skill_view` even for a
short request.

- **Location and name:**
  `profiles/writer/skills/<destination>/<format>/SKILL.md`, named
  `<destination>-<format>`. A destination is a directory of Writer's skills
  root, beside `pipeline/` (the kernel and the acceptance references) and
  `technic/`, never inside them: Writer has one domain, so no domain level
  sits above the destination. `install.sh` links each destination into
  Writer's profile home like every other entry of `skills/`, so a new
  destination needs it run before the next session.
- **Callers never read it.** The Assistant reads only Writer's `pipeline/`
  through `skills.external_dirs`, so a Writer workflow never shows in its skill
  index. The requester commissions the deliverable and its platform or format;
  Writer selects its own workflow.
- **Technics:** a workflow may name a technic at
  `profiles/writer/skills/technic/<name>/SKILL.md`: how to do one step well,
  for every workflow that has the step. A technic holds no deliverable's
  rules, and only what its workflows would state alike; Writer loads it with
  the workflow that names it and never selects it on its own. Where a
  workflow's rule differs from a technic's generic default, the workflow wins.
- **Validation:** the validator lists every Writer workflow and checks its path
  and name and the read contract. A path may not start on a shelf (`pipeline`,
  `technic`, `learned`), and the Git checks cover every listed destination.
  Every technic must be named by a workflow, with its file for recovery, and a
  workflow may load only Writer skills that exist (a plugin skill, named
  `<plugin>:<skill>`, is not checked).

| Workflow              | Serves                                            | Technics                             |
| --------------------- | ------------------------------------------------- | ------------------------------------ |
| `x-post`              | X posts and threads                               | none                                 |
| `x-article`           | X Articles                                        | `article-approach`, `article-assets` |
| `note-article`        | note articles                                     | `article-approach`, `article-assets` |
| `zenn-article`        | Zenn articles                                     | `article-approach`, `article-assets` |
| `substack-article`    | Substack posts                                    | `article-approach`, `article-assets` |
| `mail-message`        | Emails, new mails and replies                     | none                                 |
| `chat-message`        | Chat messages, usually replies                    | none                                 |
| `github-issue`        | GitHub issue titles and bodies                    | `github-markdown`                    |
| `github-pull-request` | GitHub pull request titles and bodies             | `github-markdown`                    |
| `script-narration`    | Narration scripts read aloud                      | `script-production`                  |
| `script-screenplay`   | Screenplays                                       | `script-production`                  |
| `script-storyboard`   | Storyboard text for a video producer              | `script-production`                  |
| `script-comic`        | Comic scripts (pages, panels, lettering)          | `script-production`                  |
| `script-slides`       | Slide scripts (on-screen words, narration, notes) | `script-production`                  |

Writer serves no other deliverable: the requester writes copy, Instagram
captions, blog posts, notifications, UI text, error wording and every document
format except GitHub issues and pull requests itself.

The technics:

- **`github-markdown`:** the forms GitHub renders (references, permalinks, task
  lists, alerts, collapsed sections, mentions), and how to use, keep and read
  them in text bound for GitHub. Named by both GitHub workflows.
- **`article-approach`:** the explanation, tutorial, experience and comparison
  guides, read at the write step for the approach the brief selects. Named by
  the four article workflows.
- **`article-assets`:** the production notes for an article's images, embeds,
  tables and editor-only work, one guide each for write, edit and analyze,
  read when such requirements are in scope. Named by the four article
  workflows.
- **`script-production`:** what every script kind shares: the producer
  contract, stable IDs and speakers, spoken words kept apart from directions
  and exports, and the limits of counts and timing. Named by the five script
  workflows.

## Per-deliverable notes

**Posts.** Post text is a Writer artifact, not a requester-side paraphrase of a
brief. X's rules live in `x-post`; X Articles are not posts. Source text and
style examples are distinct from claim evidence. Metadata and unresolved
markers never enter published bodies. The requester accepts the actual draft,
checks platform fit, claims and legal conditions and requires exact
remote-save consent; the user publishes. A changed draft needs new approval.
Analyze never publishes or silently rewrites its target.

**Articles.** Each platform's rules live in its workflow (`x-article`,
`note-article`, `zenn-article`, `substack-article`); together they distinguish
source drafts from destination rendering (Zenn Markdown, X Article rich text).
A note source is written in the `note` tool's Markdown dialect, which the
requester saves; Writer's `note` tool offers only the offline `check` action,
on CLI and A2A ([note-access.md](../note-access.md)). A Substack source is
Markdown the requester saves as a draft with its own Substack tools; Writer
has none, so the source first meets Substack's conversion at that save, which
refuses what it cannot convert ([substack-tools.md](../substack-tools.md)).
Documented platform support is not a live preview test: do not promise X
Article Markdown import, unknown HTML support or untested embeds, and assume
no universal platform cap or HTML-comment hiding.

`[[image:id]]`, `[[embed:id]]` and `[[table:id]]` are internal insertion
requirements, bound to stable IDs and same-stem `.production.md` notes. They are
not publishable markup, media-generation authority or evidence that assets
exist. Missing sources and editor operations remain needs-assets/needs-editor;
they are never removed to manufacture a publication-ready result, and text
acceptance does not certify assembly or publication. Editing preserves
protected claims and marker bindings.

Edit scope is `proofread` (minimal correction), `wording` (polishing, still the
default), `structure` or `rewrite`. Findings-only proofreading is an analysis.
Uncertain names and numbers are findings, not inferred replacements. No
qualifying errors is a valid unchanged result: the delivered file is a
verified byte-identical copy of the source, layout included. Bounded
correction and analysis are exempt from new-writing outline, tone and
research requirements, but explicitly requested factual checks are never
waived by proofreading scope.

**Messages.** Email's rules live in `mail-message`, which keeps the body plain
text, and chat's in `chat-message`; both are for wording, not sending.
Promotional mail is not a message. Writer uses supplied recipient and context
only; it looks up no contacts or private records. Preserve the sender's intent:
warming a message cannot create an apology, agreement or commitment, and
editing preserves protected fields and placeholders. Unknown send or
transaction results remain unknown, and a retry button is not evidence of
safe repetition. Analysis distinguishes possible readings from actual
recipient reactions and drafts no unsolicited reply. Text QA does not prove
delivery; sending needs its own authorized owner.

**GitHub issues and pull requests.** Both workflows load `github-markdown`.
They preserve facts, recorded decisions, identifiers, conditions and
uncertainty, and keep absent records distinct from explicit decisions: never
infer owners, deadlines, release status or runtime success. Analysis returns a
report, not a replacement text. No source-only result claims executed
commands, reproduced research or repository changes; OpenCode (driven by the
Assistant) still owns repository integration, and delivering the text opens
or changes no issue or pull request.

The pull request workflow's default sections and keep-out list restate the
convention that build runs read from the OpenCode `pullrequest` skill
(`opencode/skills/git/pullrequest/SKILL.md`). Each runtime reads only its own
skills, so the convention has two homes; a test compares their section names
and order, their keep-out categories and the title bound, and fails when these
stop agreeing. It cannot compare the wording of a rule: a change to one home
is read against the other by whoever makes it.

**Scripts.** The five kinds are narration, screenplay, storyboard, comic and
slides, each its own workflow, with `script-production` for what they share.
The actual producer contract decides units, fields and limits — never impose
genre-wide counts or timing. An outline remains an outline; plain narration
has no forced scene table. Written slide structure alone is a document, not a
slide script, and is the requester's.

Exact spoken or displayed text is kept apart from instructions. Plain spoken
files contain only the intended words — no labels, fences or notes; a
whole-file speech consumer receives that words-only input, not the structural
master or `.production.md`. `.production.md` and any raw unit exports stay
consistent with the master. Edits preserve existing unit IDs and untouched
fields, record retired units without speaking their markers and never recycle
retired IDs; re-identification needs explicit requester and consumer
agreement. Intended timing does not prove playback, acting, pronunciation,
synchronization or rendered lettering, and changed words invalidate dependent
media and timing evidence until rechecked. The requester checks actual script
evidence and renewed approval before releasing production; consumers do not
rewrite approved words.

## Writer craft and independent editorial QA

Craft baseline and Japanese language knowledge come from the
`writing-tools` package ([writing-tools.md](../writing-tools.md)). No adopted
rule mandates a genre template, personal anecdote, fixed sentence count or
universal conclusion-first structure.

The requester's shared Writing QA independently scores the actual released unit
from quoted evidence on six 0-100 axes: naturalness, density and concision,
function and navigation, logical clarity, integrity and demonstration. Purpose
and fidelity are hard gates that fail the unit regardless of scores; then every
applicable axis must reach 90 and the scored mean 92 — the mean never offsets a
failing axis. Unverified evidence has no numeric score, and n/a exclusions need
a reason. No-op edits and accurate findings-only reports can pass. Scores
describe reader cost, never authorship. Writer never accepts its own work: its
self-review (checked / unmet / unverified, plus the Japanese skill's thorough
review) never replaces the requester's score; that review is separate from the
90/92 acceptance rubric above.

The QA contract owns the pre-acceptance ceiling of two corrective returns per
released unit, with earlier escalation for missing material or changed scope.
Old scores cannot approve changed text. After acceptance, a new consumer defect
suspends acceptance and returns to the same Writer under an explicit corrective
release, never a silent reset of an unresolved finding. User, production and
Publish approvals remain separate.

The canonical requester contract is public at
`profiles/writer/skills/pipeline/references/acceptance/{index,prose,script}.md`
and is not copied elsewhere. The Assistant's `writer-commissioning` technic
loads it and holds no copy; caller external skill roots must expose Writer's
pipeline for name-based reads. Workflows and technics sit outside `pipeline/`,
so reading the acceptance contract does not import an execution menu. Reading
an acceptance contract as a Client does not execute Writer's procedure; an
unavailable contract blocks acceptance.

## Japanese inspector

The read-only `writing_text_read` tool (toolset `writing-tools-text`) of the
third-party writing-tools plugin is the inspection step of the
`writing-tools:japanese-writing` workflow; Writer reaches the inspector only
through it. Findings are candidates the workflow judges (fix, keep with a reason, or
insufficient information); the tool never edits or decides acceptance.

- Methods: `inspect` over one text, `compare` of a revision against its
  `original`.
- `checks` selects the check groups to run; `genre` is `general`, `technical`,
  `business` or `essay`; `stance` states the writer's position the stance
  endings are read against.
- A check that could not run comes back in `not_run`, and a result that was cut
  reports what was `cut`; both are findings to report, never silence.
- A text over 131072 bytes is refused, not truncated: split it into released
  units.
- The tool computes no score. The skill's diagnosis is qualitative (impression,
  main problems, what to keep, what was not checked); the 0–100 viewpoint scores
  belong to its thorough review, are the skill's judgement and measure reader
  cost, never authorship.
- The guard's progress lines show only the method, never the text.

The package, settings, guard and engine are in
[writing-tools.md](../writing-tools.md).
