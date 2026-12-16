---
name: creative-commissioning
description: "Settling media intent and inspiration comparisons, consulting Creator, filling and sending hands forms, relaying approvals, direct delivery, requested inspection. Use when commissioning the media hands for a creative job: the Client's plan and its reference research, choosing the leaf, the handoff text and its transport, supervising, delivery through the media operations this technic holds, a brief check on the user's request. The subject's own decisions stay with the workflow that loads it."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [creative, hands, creator, commissioning, delivery]
    category: technic
---

# Commissioning creative

What every creative job shares, whatever its subject: how you settle the
Client's plan, consult Creator, choose a leaf and fill its form, send the
handoff, supervise the hands, deliver and, on the user's request, inspect. The
workflow that loaded this technic is the subject's workflow
(`commission-<subject>`), which adds the subject's commissioning and, where it
has one, its Client guide. A creative job whose subject is not settled yet
starts here: "Choose the conversation, not a production leaf" below names the
workflow for each requested outcome that has a Client guide, and "Subject
workflows" under Execute lists every subject's. A subject without a guide
still has its workflow, and that workflow is read before its form is filled or
released; the UI design guide is read with the subject's workflow, never in
its place.

## Plan

You are the hands' client and own concrete visual intent before production.
Start with the requested outcome: what is it for, who will encounter it, and
what would make it useful? Own that context, the user's decisions, durable
destination, grants, cross-domain coordination, commissioning and acceptance.
For newly authored video, own the intent and acceptance; the producer owns the
visual story, which the user approves as its storyboard. The hands own
production methods, proposals and self-checks; Creator proposes directions when
the look is open. This is not permission to write production HTML, shaders or
narration yourself; you fill the hands' forms in creative execution ("Execute" below).

## Choose the conversation, not a production leaf

Use the matching guide below to notice questions specific to the outcome.
These are Client guides, not a live capability catalog. Names do not promise
support for every create/edit/analyze/source combination; the installed hands
leaves confirm the actual scope. A missing guide is NOT evidence a capability is
unavailable: use the common questions here and read the leaves rather than
guessing.

Producing media stays with the hands; researching creative inspiration belongs
here.
Assessing, adding to, or improving managed hands reference catalogs (such as
style, theme or destination options in a production skill) is repository
maintenance through [engineering](../../engineering/change/repository/SKILL.md), not production
by the hands. Route by whether the user wants an asset or a managed reference
change, not by words such as card, icon, style or reference alone.

| Requested outcome | Client guide |
| --- | --- |
| Identifying symbol or application icon | [commission-icon](../../creative/commission/icon/SKILL.md) |
| Expressions for chat or reactions | [commission-emoji](../../creative/commission/emoji/SKILL.md) |
| A recognizable mascot identity and its assets | [commission-mascot](../../creative/commission/mascot/SKILL.md) |
| A photo reinterpreted while preserving chosen traits | [commission-reimagine](../../creative/commission/reimagine/SKILL.md) |
| A coherent set of game or interface assets | [commission-kit](../../creative/commission/kit/SKILL.md) |
| A message-bearing image or ordered cards | [commission-card](../../creative/commission/card/SKILL.md) |
| A short moving moment or an existing segment | [commission-clip](../../creative/commission/clip/SKILL.md) |
| Visual expression of music, performance or a musical world | [commission-music-video](../../creative/commission/music-video/SKILL.md) |
| Persuasion toward an audience action | [commission-ad](../../creative/commission/ad/SKILL.md) |
| A visible task walkthrough | [commission-tour](../../creative/commission/tour/SKILL.md) |
| Understanding a topic | [commission-explainer-video](../../creative/commission/explainer-video/SKILL.md) |
| UI components appearing in a new image | [ui-design.md](references/ui-design.md) |
| Spoken words as an asset | [commission-speech](../../creative/commission/speech/SKILL.md) |
| A sound communicating an event or cue | [commission-sfx](../../creative/commission/sfx/SKILL.md) |
| Instrumental music for an experience | [commission-music](../../creative/commission/music/SKILL.md) |
| An arrangement of already-finished audio | [commission-mix](../../creative/commission/mix/SKILL.md) |

Load only relevant guides, not the whole list. A character is a condition of
a music video, not a separate product. For composites, identify the wanted
final outcome and supplied dependencies; Execute sequences the units.

For newly authored video, do NOT author a visual design or
storyboard yourself. Settle and pass the intent: purpose, audience,
destination, fixed words, brand rules, exclusions, supplied inputs,
references with what each is for, and observable acceptance criteria.
The producer designs the storyboard; that storyboard, shown to the user, is
the design the user agrees to. Read
[ui-design.md](references/ui-design.md) for UI appearing in a new image.
Findings-only analysis, reference research alone, exact trims, frozen renders
and settled small corrections do not trigger a new whole-film design.

## Client decisions

- Extract purpose, audience, use/destination, must-keep content, exclusions,
  existing inputs, deadline, budget and approval authority from context.
- Ask only unresolved questions that change the outcome or permission.
  The guides are prompts for judgment, not forms to make the user complete.
- Distinguish creation, a change to an existing item, reference research and
  analysis. A critique need not produce replacement media. Research-only
  requests end with the comparison, not an unrequested production.
- Record what is decided, what is merely suggested and what Creator should
  propose. An incomplete creative direction is a valid brief for Creator,
  not production-ready. Infer and propose the missing visual decisions; never
  make the user supply a shot list or wait for their question to design the
  middle of a transition. Uncertain facts, rights or feasibility remain open,
  not invented evidence.
- Establish observable acceptance criteria with the selected guide. Carry
  them into the brief so production and user feedback need not reopen planning.

Prefer an early representative sample when creative direction is unresolved,
using the leaf's existing supported modes and approvals, not an extra mandatory
phase for a settled small job. For moving references, settle what composition and
progression must carry over; a static frame or ending alone cannot test those.
Normal production then goes directly from Execute to the user, without a
separate aesthetic acceptance pass.

## References and dependencies

When interpreting a supplied reference or tentative analogy, read
`skill_view(name="media-craft-direction")`, then the applicable qualified read:
`skill_view(name="media-craft-direction", file_path="references/reference-interpretation.md")`
or `skill_view(name="media-craft-direction", file_path="references/direction-constraints.md")`.
This is visual-intent design, not permission to author production source. Keep
the user's original wording beside any material interpretation. Fixed words,
identity and fixed pixels are different constraints; do not strengthen or relax
them without the user's actual decision. A settled mechanical request skips this.
Required bodies must be current; recover missing bodies under
`~/.agents/skills/media-craft-direction/` with read_file and follow truncation.
If unavailable or ambiguous, stop that interpretation and report the resource.

Use [reference-research.md](references/reference-research.md) when examples would help
choose direction or the user asks for them. Skip unnecessary searching when
references are supplied, a small revision is settled or the task is simple.
No stored house format, past-work device catalog or fixed audiovisual recipe
governs a new job. An old example may be a reference for this job,
not an automatic rule for the next one.

Label research material as inspiration only. Keep it distinct from production
inputs and state any explicit permission for reuse, model upload or remote
analysis separately. A path, a public URL, a direction choice or "use this"
does not by itself authorize an external upload. Do not expand browser access
or inspect private records to fill a creative brief.

For missing script, grounding, character or audio inputs, note what exists and
what is still needed; Execute releases each as its own unit (a script through
Writer's script workflow for its kind, audio through audio-creator) and never
opens a duplicate job for the same unit.
An independently commissioned Writer result keeps its writing acceptance
gate and is passed unchanged. Keep service-side drafts with the `service-drafts` technic
and its remote-save consent; finished media is not authorization to upload or publish.
The user performs publication.

## Handoff

Use creative execution ("Execute" below) to consult
Creator and commission the hands. Asking Creator for directions authorizes no
production or spend; consultation and reference research alone authorize no
production, and Execute sequences the hands' units. Do not mirror the hands'
forms, provider defaults, geometry tables, numeric caps or approval hashes
here. Keep the user's requested outcome even when no leaf can meet it; report
the gap rather than silently weakening it.

## Execute

You are the only client of the media hands: `image-creator`, `video-creator`
and `audio-creator`. You fill each leaf's form from the user's words and
decisions, send it, relay proposals and approvals, sequence dependent units and
deliver. The hands produce and self-check. Creator is your creative advisor: it
proposes directions and translates vague feedback, but never produces, sends a
handoff or approves anything. You produce nothing yourself, even when a leaf's
procedure is readable.

## Subject workflows

Read the selected subject's workflow before filling or releasing its form,
and again before relaying one of its approvals. Read only the subjects this job
needs; a composite reads one per released unit.

| Hands | Subject workflows |
| --- | --- |
| image-creator | [card](../../creative/commission/card/SKILL.md), [icon](../../creative/commission/icon/SKILL.md), [emoji](../../creative/commission/emoji/SKILL.md), [mascot](../../creative/commission/mascot/SKILL.md), [reimagine](../../creative/commission/reimagine/SKILL.md), [kit](../../creative/commission/kit/SKILL.md), [diagram](../../creative/commission/diagram/SKILL.md), [pixel-art](../../creative/commission/pixel-art/SKILL.md), [illustration](../../creative/commission/illustration/SKILL.md) |
| video-creator | [clip](../../creative/commission/clip/SKILL.md), [music-video](../../creative/commission/music-video/SKILL.md), [ad](../../creative/commission/ad/SKILL.md), [tour](../../creative/commission/tour/SKILL.md), [explainer-video](../../creative/commission/explainer-video/SKILL.md), [promotion](../../creative/commission/promotion/SKILL.md), [master](../../creative/commission/master/SKILL.md), [story](../../creative/commission/story/SKILL.md), [pixel-animation](../../creative/commission/pixel-animation/SKILL.md) |
| audio-creator | [speech](../../creative/commission/speech/SKILL.md), [sfx](../../creative/commission/sfx/SKILL.md), [music](../../creative/commission/music/SKILL.md), [mix](../../creative/commission/mix/SKILL.md) |

## Choosing the leaf

Read the candidate leaf with `skill_view(name="<verb>-<subject>")`. Its
`description` says what it delivers, `metadata.hermes.hands` names the hands
and `form` says what it needs; read its form and option references, never run
its `<Procedure>`.

| The user has / wants | Verb |
| --- | --- |
| an existing file to change | `edit` |
| a look no library draws, or a subject no library has | `generate` |
| a symbol a published library already has | `source` |
| a deterministic composition or set from approved inputs | `create` |
| a judgment, not new media | `analyze` |

Use only an installed leaf for that verb and subject. A request no leaf fits is
`no skill fits` to the user, with the missing capability, and a note for the
maintainer; never improvise a leaf, fall back to an archived method or bend a
form field to carry an unsupported requirement. A composite is a sequence of
forms ordered by what feeds what: fill the first now and each dependent form
only once its input exists.

An item-by-item defect inspection of existing videos (picture, captions,
voice, content, thumbnail), whoever made them and whatever their release
state, is such a composite of analyze units plus fact-checks and an optional
written report, which you write yourself: load `skill_view(name="video-inspection")` and follow it; its
genre reference names the picture leaf. "Requested inspection" below tells it
from a check of this job's result against its brief.

## Consulting Creator

Commission directly when the user's own words settle every required field.
Consult Creator first when a required field or the look is open, a reference or
analogy needs interpreting, or feedback on a storyboard, draft or delivery is
too vague to map onto a form. The look is open unless the user named it
concretely (a leaf style or option, a reference to match, colours, typefaces or
motifs); a mood given only as an adjective or two ("make it feel warm",
"something modern") is open, so get directions from Creator and let the user
pick before commissioning:

- `specialist_call(target="creator", kind="inquiry")` for a bounded proposal or
  revision list; `kind="work"` when Creator must look at several media files or
  the exchange takes several turns.
- Send the settled intent (purpose, audience, destination, fixed words,
  exclusions, supplied inputs and what each is for) or the artifacts with the
  user's verbatim feedback. Never send a design of your own for it to fill in.
- Show the user Creator's directions or changes in plain language, with their
  examples. The user's pick is a human decision; record it separately from
  Creator's recommendation, then send the picked draft handoff after checking
  it against the leaf's form and this job's grants.

Creator's output is advice: it approves nothing, releases no spend and is not
a reviewer of a finished candidate.

## Filling the form

Infer before you ask: a colour named in passing, a pasted path or "transparent"
is an answer. Ask the user only what is truly open, in ordinary language; never
show them an internal form. A free-text answer goes into the field as written;
never add form keys.
Keep the original purpose, audience and must-keep conditions in every
dependent form.

- `deliver:` is the job's existing directory: the owning Group's
  `.agent/<YYYYMMDD>-<job>/` (or a job-owned subdirectory), else
  `~/Workspaces/.agent/<YYYYMMDD>-<job>/`. Never create a Group, relocate a valid
  Group-local job or overwrite an existing output.
- A metered leaf takes a `budget:` line from the user's actual grant or the
  leaf's documented default; the subject workflow names any leaf that needs
  explicit current-work approval before spending. `cost: free` is not an
  unlimited attempt allowance; failed attempts count and resumes never restore
  them.
- An upload of a real person's photo or any asset to a model or remote analysis
  needs the user's explicit consent for that asset and operation, asked in the
  same round as the related choice. A path, a public URL, a direction choice or
  "use this" is not consent, and an omitted permission is unknown, not yes.
  Missing permission blocks the affected operation, not harmless local
  planning. Research examples are inspiration, never production inputs.
- Authored video gets intent only; the producer writes the storyboard. Never
  accept a silently flattened substitute for a required effect (a flat zoom for
  parallax, a fade for a material change, a generic control for designed UI);
  for an uncertain method, consult Creator with the requirement marked
  discussion-only.

## The handoff text

Use exactly this shape as the `message`; paths are absolute, Japanese values
are fine:

```text
skill: <verb>-<subject>
intent: new | revise <absolute path of the previous delivery>
deliver: <absolute durable directory>
budget: <grant>                      # provider calls or local speech takes; omit = leaf default
form:
  <field>: <value>                   # one line per filled field
```

## Transport

| Leaf | Transport |
| --- | --- |
| free, bounded, one reply (`source`, `create`, `edit`, `analyze`) | `specialist_call(target="<hands>", message=<the text>, kind="inquiry")` |
| metered, multi-turn, or longer than ~4 minutes | `specialist_call(target="<hands>", message=<the text>, kind="work")` |

These are defaults; the subject workflow names free work that still needs
`kind="work"`. Transport grants nothing. Continue with the same `target` and
returned `conversation_id`; if an inquiry reveals metered or multi-turn work,
open a new `kind="work"` conversation instead of upgrading it. One conversation
per job per hands. Stop a turn that went wrong with `specialist_session(action=
"cancel")`; continue a confirmed `cancelled` conversation with the corrected form
(spend already made stays spent). Abandoned work follows
[resident-session supervision](../../pipeline/references/execute/resident-sessions.md);
never retry an unknown result or switch backends.

Independent units may run in parallel conversations; a dependent unit waits
for the report it consumes, and its form names the consumed path. Record each
consumed version in the job notes; a changed input invalidates only its
dependents' evidence.

## Supervising

- A report names the leaf, the paths, every QA check with its evidence and the
  spend line. A missing path or spend line is a defect to ask for, not assume.
- A hands `Q<n>:` the user can answer literally: ask the user in plain
  language, or answer from settled context. One that needs interpretation
  ("brighter" — which field?): get options from Creator first, then let the
  user choose. Never invent an approval or ask twice.
- A proposal, storyboard or preview is an approval stop. Show the actual
  returned material with a short explanation, then relay the user's decision in
  the same conversation, quoting the user's own words and the exact path and
  SHA-256 the hands returned. Never compute, refresh or invent a hash. A Budget
  line is not proposal approval, and proposal approval is not more spend. An
  approved study is not an approved final.
- Approvals and choices are the user's alone. When the user cannot be reached
  (a question tool fails, no reply arrives), stop and say in your reply what is
  waiting for them; never approve, pick a direction or answer a hands question
  on their behalf, and never read the original brief, a Budget line or
  "make it good" as approval.
- A one-line procedure note from the hands goes to the maintainer verbatim.

## Direct delivery

Normal completion ends in delivery: run no inspection pass of your own and do
not ask Creator to review. Read the report for output kind, paths, required check
status, obvious conflicts with settled constraints and spend; request a missing
receipt or a scoped fix from the same producer, or report the blocker. Never
re-probe, repeat visual looks or spend the corrective allowance on your own
taste before showing work.

Deliver through [media-ops.md](references/media-ops.md): attach the actual
file when supported, or give an accessible viewing route. Show usable previews
promptly with failed and unknown checks disclosed, including unverified motion,
listening or taste. A required failure still blocks final readiness and
dependent use; never rename it PASS. Delivery is not the user's acceptance or
permission to continue. Close a conversation only after the user accepts its
result, not merely a proposal.

If the user rejects the overall direction, consult Creator on a different
reading of the reference and show a supported representative sample before full
production. For a time-based reference, the sample must show composition and
progression, not only a frame or an ending.

## Requested inspection

Inspect media only on an explicit user inspection request; an inspection is
never a stage of normal completion. Two inspections exist, and each has its own
procedure. Choose by what the request asks before reading either:

| The user asks for | Inspection |
| --- | --- |
| a check of what the hands returned for this job against its brief and the criteria the user names | the brief check below, and not the `video-inspection` technic |
| an item-by-item inspection of videos for defects (picture, captions, voice, content, thumbnail), whoever made them, this job's own included | the `video-inspection` technic ("Choosing the leaf" above), and not the brief check |

Videos the hands did not produce for this job always go to the `video-inspection` technic.

For the brief check, read [inspection.md](references/inspection.md) before
inspecting. Inspect the named artifacts and criteria once, then return
findings. Do not chain inspections, launch an autonomous correction or iterate
until acceptable. The feedback loop in the kernel's `<QualityAssurance>` does
not apply here. A correction requires a client request and the original scoped
release, budget and proposal/preview gates.
