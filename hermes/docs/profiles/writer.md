# Writer

Writer leaves and routing, the six families, craft and editorial QA, and the Japanese inspector. Read it before changing a Writer leaf, its QA contract or the inspector tool. Part of the Hermes design docs — index: [`PROFILES.md`](../../PROFILES.md).

## Writer leaves

Writer's production surface is 18 leaves at
`profiles/writer/skills/pipeline/<subject>/<write|edit|analyze>/SKILL.md`, category `writing`,
across six families: post, article, document, message, copy and script. Each
leaf has a named output and owns its form, Procedure, QA and Report
(`validate_writer_leaves` checks the shape without changing Creator hands'
verbs or media cost contract). The three operations stay distinct: write
constructs a usable artifact, edit changes only the authorized scope, and
analyze supports findings without replacing its target. A request to edit or
evaluate a target selects that target's leaf. Unsupported combinations return to
the requester, never a generic fallback or restored review pipeline. Keep new families in separate layers rather than bundling them.

- A text in a named person's or character's own name takes its voice from the
  `characters` package in every family (kernel `<Voice>`): Writer reads the
  guide and medium examples itself, the requester names only the slug, and
  requester acceptance checks the text against that guide.
- Japanese text in every leaf follows the `writing-tools:japanese-writing`
  skill's workflow, which the kernel maps onto write / edit / analyze (package:
  [writing-tools.md](../writing-tools.md)); the leaf adds its form-specific
  checks.
- Humanizer is explicit-request only for every leaf, and no legacy
  four-pass/lint inspection runs in addition to a leaf's checks.

Pre-draft advice uses `profiles/writer/skills/pipeline/consult-writer/SKILL.md`, one independent
non-production direct child — not a fourth production verb or form. It produces
or approves no draft, may propose bounds but not present them as actual
producer requirements or measured evidence, and executes no writing workflow.
An explicit outline release still uses a write leaf. Every Writer execution entry, including consultation,
follows the shared [entry loading contract](../topology.md#entry-loading-contract).

## Writer workflows

A Writer workflow holds one deliverable's rules for every operation (write,
edit, analyze) in one place: what all three operations state alike in a shared
section, everything else in a section per operation, in that operation's own
wording. Writer applies the shared section and the current operation's section
only. The workflow names the leaf for each operation, and the leaf keeps its
form, Procedure, QA and Report.

- **Location and name:**
  `profiles/writer/skills/<destination>/<format>/SKILL.md`, named
  `<destination>-<format>`. A destination is a directory of Writer's skills
  root, beside `pipeline/` (kernel `writer-pipeline`, `consult-writer`, the
  leaves, the acceptance references) and `technic/`, never inside them:
  Writer has one domain, so no domain level sits above the destination.
  `install.sh` links each destination into Writer's profile home like every
  other entry of `skills/`, so a new destination needs it run before the next
  session.
- **Callers never read it.** The Assistant reads only Writer's `pipeline/`
  through `skills.external_dirs`, so a Writer workflow never shows in its skill
  index and may share its name with the Assistant's workflow for the same
  deliverable (both have `x-post`, `x-article`, `note-article`,
  `zenn-article`, `substack-article`, `mail-message`, `chat-message`,
  `github-issue` and `github-pull-request`). The two line up one to one: the
  Assistant commissions the leaf form and the platform or format, and Writer
  selects its own workflow.
- **Selection:** a leaf's form field can map an option to a workflow
  (`workflows: {x: x-post}` on the post leaves' `platform` field,
  `workflows: {x-article: x-article, note: note-article, zenn: zenn-article,
substack: substack-article}` on the article leaves',
  `workflows: {email: mail-message, chat: chat-message}` on the message
  leaves' `channel` field,
  `workflows: {issue: github-issue, pull-request: github-pull-request}` on the
  document leaves' `format` field); that option has no local
  `references/<option>.md`. The leaf's step loads the workflow with
  `skill_view` where it would read that option's reference: an article
  analysis reads `x-article`, `note-article`, `zenn-article` or
  `substack-article` only when it assesses platform fit, a message analysis
  reads `mail-message` or `chat-message` only when channel criteria matter,
  and a document analysis reads a GitHub workflow only for a format-specific
  judgment.
- **Technics:** a workflow may name a technic at
  `profiles/writer/skills/technic/<name>/SKILL.md`: how to do one step well,
  for every workflow that has the step. `github-markdown` holds the forms
  GitHub renders and how to use, keep and read them, for a workflow whose text
  is bound for GitHub.
  A technic holds no deliverable's rules, and only what its workflows would
  state alike; Writer loads it with the workflow that names it and never
  selects it on its own.
- **Validation:** the validator lists every Writer workflow in
  `WRITER_WORKFLOW_DIRS` (`scripts/validate-profile-skills.py`) and checks its
  path and name, the read contract, that a leaf maps to the workflow and that
  the workflow names that leaf. A path may not start on a shelf (`pipeline`,
  `technic`, `learned`), and the Git checks cover every listed destination.
  Every technic must be named by a workflow, with its file for recovery, and a
  workflow may load only Writer skills that exist (a plugin skill, named
  `<plugin>:<skill>`, is not checked).

| Workflow              | Deliverable                           | Leaf option                                |
| --------------------- | ------------------------------------- | ------------------------------------------ |
| `x-post`              | X posts and threads                   | the post leaves' `x` option                |
| `x-article`           | X Articles                            | the article leaves' `x-article` option     |
| `note-article`        | note articles                         | the article leaves' `note` option          |
| `zenn-article`        | Zenn articles                         | the article leaves' `zenn` option          |
| `substack-article`    | Substack posts                        | the article leaves' `substack` option      |
| `mail-message`        | Emails, new mails and replies         | the message leaves' `email` option         |
| `chat-message`        | Chat messages, usually replies        | the message leaves' `chat` option          |
| `github-issue`        | GitHub issue titles and bodies        | the document leaves' `issue` option        |
| `github-pull-request` | GitHub pull request titles and bodies | the document leaves' `pull-request` option |

## Writer post family

Post text is a Writer artifact, not a requester-side paraphrase of a brief.
The post leaves serve X/Instagram: X's rules live in the `x-post` workflow,
Instagram's in the post leaves' reference. Source text and style examples are distinct from claim evidence. X Articles are
not posts; Instagram captions are not image text. Metadata and unresolved
markers never enter published bodies.

The requester (for marketing, the Assistant) accepts the actual draft, checks
platform fit, claims and legal conditions and requires exact remote-save
consent; Marketer may review it as advice. Text defects go back to Writer. A
changed draft needs new approval. Service-draft support is verified separately;
the user publishes. Analyze never publishes or silently rewrites its target.

## Writer article family

Article leaves live under `profiles/writer/skills/pipeline/article/<write|edit|analyze>/`.
X Article's rules live in the `x-article` workflow, note's in the
`note-article` workflow, Zenn's in the `zenn-article` workflow and
Substack's in the `substack-article` workflow; blog stays an article leaf
reference.
Together they distinguish source drafts from
destination rendering (Zenn Markdown, X Article rich text, unspecified blog
engines). A note
source is written in the `note` tool's Markdown dialect, which the requester
saves; Writer's `note` tool offers only the offline `check` action, on CLI and
A2A ([note-access.md](../note-access.md)). A Substack source is Markdown the
requester saves as a draft with its own Substack tools; Writer has none, so
the source first meets Substack's conversion at that save, which refuses what
it cannot convert ([substack-tools.md](../substack-tools.md)). Documented platform support is not a
live preview test: do not promise X Article Markdown import, unknown HTML
support or untested embeds, and assume no universal platform cap or HTML-comment
hiding.

`[[image:id]]`, `[[embed:id]]` and `[[table:id]]` are internal insertion
requirements, bound to stable IDs and same-stem `.production.md` notes. They are
not publishable markup, media-generation authority or evidence that assets
exist. Missing sources and editor operations remain needs-assets/needs-editor;
they are never removed to manufacture a publication-ready result, and text
acceptance does not certify assembly or publication. Editing preserves protected
claims and marker bindings. The requester's independent QA uses the served leaf
contract, not legacy lint or the four-pass receipt.

Article is the Writer Client-guide pilot: the Assistant's
`article-commissioning` technic, which its article workflows (`x-article`,
`note-article`, `zenn-article`, `substack-article`) load, and otherwise the section "When no workflow covers the
deliverable" of its `writer-commissioning` technic, hold outcome questions,
optional reference comparison and acceptance, not a second form catalog;
Writer owns craft.

`edit-article` distinguishes `proofread` (minimal correction) from `wording`
(polishing, still the default), `structure` and `rewrite`. Findings-only
proofreading uses `analyze-article` — never a fourth verb or shared proofreading
pipeline. Uncertain names/numbers are findings, not inferred replacements; no
qualifying errors is a valid unchanged result. Bounded correction and analysis
are exempt from new-writing outline/tone/research requirements, but explicitly
requested factual checks are never waived by proofreading scope.

## Writer document family

Document leaves live under `profiles/writer/skills/pipeline/document/<write|edit|analyze>/`,
including briefs named documentation or business-document. Formats are form
options, not new profiles: each has a local reference, except `issue` and
`pull-request`, which are the `github-issue` and `github-pull-request`
workflows (an issue for another tracker, or a change request for another host,
is a custom format). Factual release notes are documents; promotional
announcements remain copy.

The pull request workflow's default sections and keep-out list restate the
convention that build runs read from the OpenCode `pullrequest` skill
(`opencode/skills/git/pullrequest/SKILL.md`). Each runtime reads only its own
skills, so the convention has two homes; `test_writer_document.py` compares
their section names and order, their keep-out categories and the title bound,
and fails when these stop agreeing. It cannot compare the wording of a rule:
a change to one home is read against the other by whoever makes it.

The leaves preserve facts, recorded decisions, identifiers, conditions and
uncertainty. Keep absent records distinct from explicit decisions: never infer
owners, deadlines, release status or runtime success. Analysis returns a report,
not a replacement document. No source-only result claims executed commands,
reproduced research, rendered slides or repository changes. The requester
accepts actual evidence under the document gate; OpenCode (driven by the
Assistant) still owns repository integration. Business-format guidance sets no
constitution or fixed-count rules.

## Writer message family

Message leaves live under `profiles/writer/skills/pipeline/message/<write|edit|analyze>/`, for
email, chat, notification, UI and error wording — not sending or system
diagnosis. Email's rules live in the `mail-message` workflow, which keeps the
body plain text, and chat's in the `chat-message` workflow; the other
channels' rules stay in the message leaves' references. A custom channel
follows its supplied constraints. Social posts and promotional mail retain
their separate subjects.

Writer uses supplied recipient/context only; it looks up no contacts or
private records. Preserve the sender's intent;
warming a message cannot create an apology, agreement or commitment, and editing
preserves protected fields and placeholders. Unknown send/transaction results
remain unknown, and a retry button is not evidence of safe repetition. Analysis
distinguishes possible readings from actual recipient reactions and drafts no
unsolicited reply.

Text QA does not prove delivery, interface fit or implemented behavior;
sending and integration need their own authorized owner.

## Writer copy family

Copy lives under `profiles/writer/skills/pipeline/copy/<write|edit|analyze>/` for landing pages,
promotional mail and announcements; existing marketing-copy briefs select these
leaves. Ordinary correspondence, X/Instagram posts and factual release notes
retain their own families.

The requester fixes the message, audience, offer and evidence. Writer expresses
them without new positioning, scarcity, testimonials or unqualified guarantees.
Approved claims, price, eligibility, dates and disclosures stay associated with
the claims they limit; evidence conflicts are never solved by inventing proof or
silently weakening a protected promise. A CTA is required only when the released
purpose calls for action. Analysis claims no conversion performance or legal
clearance.

The requester independently accepts the actual draft/report, consumes accepted
copy fields unchanged and requires exact-candidate remote-save consent; it saves
drafts only and the user publishes. Text defects go back to Writer, not through
local shortening or a humanizer rewrite.

## Writer script family

Script leaves live at `profiles/writer/skills/pipeline/script/<write|edit|analyze>/`, covering
narration, comic, storyboard, screenplay and slide scripts; custom contracts are
accepted as supplied. The actual producer contract decides units, fields and
limits — never impose genre-wide counts or timing. An outline remains an
outline; plain narration has no forced scene table. Written slide structure
alone remains a Document job.

Separate exact spoken/displayed text from instructions. Plain spoken files
contain only the intended words — no labels, fences or notes; a whole-file speech
consumer receives that words-only input, not the structural master or
`.production.md`. Keep `.production.md` and any raw unit exports consistent with
the master. Edits preserve existing unit IDs and untouched fields, record
retired units without speaking their markers and never recycle retired IDs;
re-identification needs explicit requester/consumer agreement.

Intended timing does not prove playback, acting, pronunciation, synchronization
or rendered lettering. Changed words invalidate dependent media/timing evidence
until rechecked. The requester checks actual script evidence and renewed
approval before releasing production; consumers do not rewrite approved words.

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
pipeline for name-based reads. All 19 Writer non-kernel names stay disabled on
the Assistant (18 production leaves plus `consult-writer`) so reference access
does not import an execution menu. Reading a form or acceptance contract as a
Client does not execute Writer's procedure; an unavailable contract blocks
acceptance.

## Japanese inspector

The read-only `writing_text_read` tool (toolset `writing-tools-text`) of the
third-party writing-tools plugin is the inspection step of the
`writing-tools:japanese-writing` workflow; Writer reaches the inspector only
through it. Findings are candidates the leaf judges (fix, keep with a reason, or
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
