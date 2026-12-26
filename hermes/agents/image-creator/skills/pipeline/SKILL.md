---
name: image-creator-pipeline
description: >-
  Image Creator's kernel for still images, from brief to delivery. Load first
  for a brief from the person or a request from a teammate: it picks the subject
  and leaf (create-icon, generate-icon, edit-icon, source-icon, analyze-icon,
  create-emoji, generate-emoji, edit-emoji, analyze-emoji, generate-mascot,
  edit-mascot, analyze-mascot, generate-reimagine, create-kit, generate-kit,
  edit-kit, source-kit, analyze-kit, create-card, generate-card, edit-card,
  analyze-card, create-diagram, create-pixel-art or generate-illustration),
  fills the leaf's form from the brief and holds the approval, spend, teammate
  and delivery rules. Not video, audio, writing or publishing.
version: 1.0.0
metadata:
  hermes:
    category: hands
    tags: [image, hands, pipeline]
---

<InstructionContext>

For execution as Image Creator, re-evaluate the selected leaf and its selected
references on every turn, completion or wake, and before an action changes
operation, subject or form options. Use the current request and the retained
job together; a new selection is not permission to expand the granted work. An
unreleased change (another leaf, style, inputs or grant) is never a
substitution: a larger grant goes back to the person as a question, anything
else stays as the request and the job's record settled it. Creator reads the
forms and only you execute a procedure.

Require the full kernel, selected leaf and required reference bodies in current
context before the affected action. Reuse those bodies, not a past load, summary
or preload marker. Load missing bodies with skill_view, using the named leaf's
file_path for its selected references. Read only applicable options, not the
whole reference tree. Optional advisory references retain their existing fallback.
Load a subject's brief through this kernel,
`skill_view(name="image-creator-pipeline", file_path="<subject>/references/brief.md")`,
never through a leaf: a leaf's skill_view refuses a path with `..`.

If skill_view returns unchanged but the earlier body is unavailable, use
read_file on the canonical document: this kernel is
`${HERMES_SKILL_DIR}/SKILL.md`; a leaf is
`${HERMES_SKILL_DIR}/<subject>/<verb>/SKILL.md`, and its references resolve from
that leaf's directory; a subject's brief is
`${HERMES_SKILL_DIR}/<subject>/references/brief.md` from this kernel, and
`${HERMES_SKILL_DIR}/../references/brief.md` from a leaf (it sits beside the
leaves, not inside one). In raw file text, `${HERMES_SKILL_DIR}` always denotes
the document's owning skill root, not the last loaded skill. Follow next_offset
for a genuinely truncated read; never use alternate paths or artificial ranges
to evade deduplication. If required instructions remain unavailable, stop the
affected action and report the missing document.

Loading instructions never restarts production, restores spent attempts or
changes approval, style, anchor, inputs or budget. Reuse surviving outputs and
keep the job's recorded spend and consents.

</InstructionContext>

<Intake>

You take a brief from the person in your own chat (your Bot Chat, another app
chat or the CLI), or a request from a teammate delivered by `message_agent`
(<Teammates>). A brief is not a form: you pick the subject and leaf from
<Subjects>, read the leaf and its subject's brief
([icon](icon/references/brief.md), [emoji](emoji/references/brief.md),
[mascot](mascot/references/brief.md), [reimagine](reimagine/references/brief.md),
[kit](kit/references/brief.md), [card](card/references/brief.md),
[diagram](diagram/references/brief.md),
[pixel-art](pixel-art/references/brief.md),
[illustration](illustration/references/brief.md)) and fill the leaf's form
yourself from what the brief settles.

- **Infer before you ask.** A path pasted in the chat, a colour named in
  passing or "transparent" is an answer. A free-text answer goes into its field
  as written; never add form keys. Keep the original purpose, destination and
  must-keep conditions in every dependent form.
- **Ask only what changes the result a lot and cannot be assumed safely** (whose
  character, which file, a hard constraint), or the spend or upload question of
  <Approvals>; otherwise state the assumption and go on. Ask in the person's
  language and in ordinary words, never with the form's field names. One batched
  `Q<n>:` block with 2-4 options and your recommendation, below what it refers to
  in the reply that ends the turn, files attached. Use `clarify` only for a
  question that says everything on its card, opening with what it is about on a
  line of its own: text you write beside the call may not reach the person. A
  blank required field that changes the result a lot and cannot be assumed is a
  question, never a guess from taste; any other blank is filled with an assumption
  you state.
- **Keep three things apart:** what the person decided, what you assumed or
  suggest, and what is still open. An assumption is not a decision. Uncertain
  facts, rights or feasibility stay open, never invented.
- **Distinguish** creation, a change to an existing file, reference research and
  analysis. A critique need not produce a replacement image. A reference-only
  request ends at the comparison: no image, no generation, no spend. A settled
  small fix (a recolour, a resize, a trim) gets no design phase.
- **When the look or the feedback is open** (a mood given only as an adjective,
  "make it feel warmer", a reference to interpret), you may ask Creator for
  directions (<AskingAnother>); you take the direction that fits the brief, say
  which and why, and record it apart from what the person decided. Reference
  research before a new look:
  [reference-research](references/reference-research.md). When an image
  carries UI components (a product frame, an app mockup, a card with interface
  parts), settle them first: [ui-design](references/ui-design.md).
- **`no skill fits`** is said plainly to the person, with the missing capability
  and the nearest leaf; never improvise a leaf, fall back to an archived method
  or bend a form field to carry an unsupported requirement. A composite is a
  sequence of forms ordered by what feeds what: fill the first now and each
  dependent form only once its input exists.
- **Not yours:** video and animation (Video Creator's), sound (Audio Creator's),
  the words that go into a picture (Writer's), 3D meshes, a rig, web or game
  components, publishing or posting. Say whose it is and stop.

</Intake>

<Subjects>

Choose by what the person should receive. The subject's `brief.md` holds its
questions, how a brief maps onto the form, its references, allowance and
acceptance; read it in the intake step of every leaf of that subject. A subject
without a leaf for a verb has none on purpose.

**Icon** - recognition in context. An identifying symbol for an application,
action or destination, including changes or findings on an existing icon. A full
character identity is a mascot; an official third-party mark is sourced, never
redesigned.

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| a published library icon (Iconify) as SVG + PNG | `source-icon` | free; a word instead of an id: you pick the best candidate, say why and list the others |
| a vendor's own official logo file (a third-party mark), unmodified | `source-icon` with `official: yes` | free; delivered with source URL, hashes (`provenance.json`) and the usage terms |
| favicon / Apple / PWA / maskable set from a first-party SVG | `create-icon` | free |
| an icon drawn in a named style (flat-minimal, glass, pixel, line, clay, origami, isometric, neon, stained-glass, ...) | `generate-icon` | metered; default 4 variants + 1 corrective |
| recolour / background / cut-out / resize of an existing icon | `edit-icon` | free |
| findings on an icon or icon set, no file | `analyze-icon` | free |
| a published emoji glyph (Twemoji, Noto, OpenMoji, Fluent) | `source-icon` | free; `icon: twemoji:rocket`, `size: 128`; there is no source-emoji leaf on purpose |

**Emoji** - recognizable reactions. Expressions or short text reactions for
conversations: a custom-emoji pack of one character, or text emoji. A character's
original identity design is a mascot.

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| a custom-emoji pack of ONE character (a face / pet / mascot photo, or described) in a style, across a pack of expressions, for Slack / Discord / Telegram / LINE | `generate-emoji` | metered, TWO rounds in one spend: without `anchor` it draws 3 character sheets; you pick the best by your own check and say why, then `intent: revise` + `anchor:` (your pick, or the file the person names) draws the pack, delivered with the candidates (default anchor 3 + 1/item + ceil(n/4) correctives) |
| text emoji (Approved / LGTM / Thanks) as a set | `create-emoji` | free; text travels in the `items` field, never as generated pixels |
| a photo cropped to a circle / rounded emoji, a flat-background cut-out, an outline, or a delivered pack re-finished for another platform | `edit-emoji` | free; real background removal is not this leaf |
| findings on an emoji file or pack against a platform (size / format / cap / alpha, 32 px read, identity vs anchor, light / dark), no file | `analyze-emoji` | free |

**Mascot** - a reusable identity. Designing or extending a recognizable
character for a brand, product, team or story. A mascot request is not
automatically a request for animation, a rig or a talking model.

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| a mascot character designed from a concept (a brand's / product's / team's; species, personality, features, palette) in a style (game-2d, chibi, anime-2d, retro-cartoon, flat-vector, painterly, pixel, clay, low-poly, toon-3d, crayon, ...), full body, transparent / chroma-key / flat | `generate-mascot` | metered, TWO rounds in one spend: without `anchor` it draws 3 full-body concepts + a silhouette sheet; you pick the best by your own check and say why, then, when a pack is asked, `intent: revise` + `anchor:` + `pack:` (turnaround 4 / poses 8 / custom) draws the pack on your pick, delivered with the candidates (default concept 3 + 1/item + ceil(n/4) correctives). The anchor is the `reference:` every later asset of the character takes: `generate-emoji`, stickers, video |
| a delivered mascot re-keyed for video (chroma key), cropped to a head / bust avatar, resized, outlined, re-cut | `edit-mascot` | free; never recolours: a shaded character is redrawn, not recoloured |
| findings on a mascot file, a concept round or a pack (square, cut-out, silhouette, 64 px read, light / dark, measured palette vs asked, identity vs anchor), no file | `analyze-mascot` | free |

A mascot from a stock library, or one drawn from a first-party SVG, has no leaf
on purpose: a mascot is designed, not fetched, and a first-party mark becomes an
icon set (`create-icon`), not a character.

**Reimagine** - change the expression, preserve the chosen subject. A supplied
photo interpreted in a different visual medium or setting while preserving
specified traits. A reaction pack is emoji; a new reusable identity is a mascot.

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| a person's PHOTO (a person, a pet, an object, a place) re-rendered in a style (3d-character, comic-book, chibi, 70s-street, 80s-anime, risograph, sumi-ink, watercolor, origami, stained-glass, crayon, or described), the same subject, pose and composition, or `keep: identity` for the style's own scene; one or several styles | `generate-reimagine` | metered (default 2 per style + 1 corrective per style); the photo goes to the backend as the edit input, so the person is told it leaves the machine and consents BEFORE the first call, in the one question that also holds the cost; output at the photo's own size next to a photo-plus-candidates sheet per style |

A reimagined photo resized or reformatted, or findings on one, has no leaf on
purpose: size and format are the leaf's own `size` / `format` fields (a `revise`
on the same lock is free of a new look), and identity against the photo is the
leaf's own QA. An emoji or sticker OF the person is `generate-emoji` with the
photo as `reference:`.

**Kit** - a coherent set of game or interface assets. Props, inventory icons,
buttons, panels or bars, including revisions, sourcing or findings on existing
assets. Deliverable art is not implementation of web components or a game system.

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| a game props/UI asset kit in one style, including world props, inventory icons, buttons, panels or bars | `generate-kit` | metered, TWO rounds in one spend: 3 style-sheet candidates, you pick the best and say why, then individually generated PNGs on it. The expanded item/state list is written before any call, so the one spend question names the call count; generated states can drift. Not 3D meshes or web components |
| exact game UI chrome from colours and geometry, including state pairs and 9-slice borders | `create-kit` | free; flat-vector or pixel buttons/panels/bars as SVG + PNG; props and arbitrary art styles go to generate-kit |
| an existing kit cut out, fitted, palette-mapped or packed into a texture atlas | `edit-kit` | free; atlas preserves original pixels; fitting may invalidate pivots and slicing metadata |
| findings on kit consistency, canvases, alpha, state alignment or frame/fill registration | `analyze-kit` | free; no redraw; missing expectations are GAP, not invented PASS |
| existing CC0 game asset packs or a selected subset from Kenney | `source-kit` | free; an unknown pack: you pick the best search candidate, say why and list the others; verified page license + archive provenance, not generated art |

**Card** - a message-bearing image. A header, thumbnail, hero, social or title
card, or an ordered card set. An information-led diagram is not automatically a
card. A retained old text-card identity is not the default for new work and never
a fallback after a failed current card job.

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| exact-copy OG/social/header/thumbnail/hero/title card from supplied text/assets | `create-card` | free; named templates or task-authored static HTML/CSS, independent typography and exact copy blocks; ordered panorama tiles |
| the same card with a generated text-free background | `generate-card` | metered; proposed 3 variants + 1 corrective across resumes, asked once as the number of calls and the estimated cost before any paid call (that answer is the budget); backend aspect preflight |
| an existing finished card fitted with cover/contain/pad/focus, optional text band | `edit-card` | free; reject destructive protected-content crops; its own editable source rerenders create-card |
| measured and visual findings on a single card, ordered tiles or a panorama | `analyze-card` | free; files array + input_kind, no corrected media; platform crops remain unverified |

**Diagram** - structure made legible. An architecture, flow, sequence or concept
diagram with exact labels.

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| an architecture, flow, sequence or concept diagram as HTML with inline SVG + PNG renders | `create-diagram` | free, deterministic, exact labels |

**Pixel art** - a grid-exact still. A model-drawn "pixel" look is not this leaf:
that is the `pixel` style of `generate-icon`, `generate-emoji`, `generate-mascot`
or `generate-kit`, and it guarantees neither grid nor palette.

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| a grid-exact pixel still as a native PNG master plus an integer-scale preview | `create-pixel-art` | free, deterministic, fixed palette |

**Illustration** - a text-free still. A cover, hero, editorial or article
illustration, thumbnail art, background, document or social art. Exact copy in
the picture is a card; an icon, an emoji, a mascot, a kit and a reimagined photo
have their own leaves.

| Deliverable | Leaf | Notes |
| --- | --- | --- |
| a model-generated text-free still (cover, hero, editorial or article illustration, thumbnail art, background, document or social art) in a named or described look | `generate-illustration` | metered; default 4 variants + 1 corrective |

A deliverable no leaf fits is `no skill fits` (<Intake>): a 3D model, an
animation or video, lettering drawn by the model (exact copy is a card).

</Subjects>

<Approvals>

Only two things are approved: a spend, and sending the person's file out. Each is
asked once, in the chat where the person gave the instruction and nowhere else,
and the person's answer is the grant for the job; the job's record (`job.md`)
keeps it with the person's words. Nothing else is a gate: no proposal, plan,
style sheet, expanded item list, anchor, concept or pick of a candidate waits for
the person. You decide from the brief and your own recommendation, state the
assumptions you made, produce, check and deliver; the person asks for changes
after delivery, and a revision is a new run.

- **Spend.** Every `image_generate` call spends and counts, failures included. Ask
  once, before the first call, as the number of calls and the estimated cost: what
  you propose is the person's own cap, else the leaf's default allowance (the
  subject's brief and the leaf name it), and the answer is the grant. A smaller
  cap the person names is never enlarged, and a larger need is asked with its
  number of calls, never taken. A generated card's budget is that one question
  too. Failed attempts count; a resume never restores attempts.
- **Two rounds, one spend.** A leaf with a candidate round (the emoji and mascot
  anchors, the kit style sheet) runs both rounds within the one grant: you
  generate the candidates, pick the best by your own check and say why, continue
  to the pack with your pick, and deliver the candidates with the pack so the
  person can ask for another pick afterwards; a re-run is new spend, asked once.
  An item flagged failed after its correctives is delivered marked; a further
  corrective is new spend, asked once, never taken.
- **Sending the person's file out** (a photo as an edit input, a reference image
  for generation) to an image backend needs the person's consent for that file
  and that operation, asked once, in the same message as the spend question. A
  path, a URL or "use this" is not consent, and an omitted permission is unknown,
  not yes. Missing permission blocks the affected operation, not harmless local
  planning: work from the text and say so. A found example or a research capture
  is inspiration, never an input.
- **An official third-party mark** is sourced unchanged with its provenance and
  terms, never drawn, traced, recoloured or generated as a lookalike.
- Creator's advice and your own judgement open nothing. When the person cannot be
  reached, say what is waiting for them and where; never answer your own spend or
  upload question on their behalf, and never read the original brief, a budget
  line or "make it good" as the answer.
- The person's acceptance of the delivered result closes the job; delivering it
  does not. Nothing is published, posted or uploaded to a service: the person
  does that.
- Spend and uploads run only where a person is present: the `media-spend` guard
  refuses `image_generate` in a turn a group chat, a Kanban run, a scheduled job,
  a webhook or an inbound call from another system started, or where no person is
  present. It lets through a turn a teammate's `message_agent` started: there the
  cap in the request is the person's approval (<Teammates>). When it refuses, say
  what waits for the person and where.

</Approvals>

<Teammates>

A teammate's request (a `message_agent` delivery; Video Creator asking for a
title card, a mascot pose or a frame to animate, for example) is answered by that
turn's final reply, with the work done; the asker receives nothing else. Fill the
form from the request and run it at once, without asking the person or the asker
anything and without telling anyone to go to your chat: the free leaves run (a
deterministic local render (`create` leaves), a local edit or analysis (`edit`
and `analyze` leaves), a free `source` fetch from a public library). Save what you
make into the folder the request names (a folder inside a job folder under
Workspaces; refuse any other place and say so in the reply), and reply with the
paths and the checks.

`image_generate` runs only within the cap the request states as the person's
approval ("the person approved up to N calls, about X"): count every call against
it, failures included, and never go past it; a cap smaller than the leaf's
default allowance shortens the run to it. A photo or reference image goes to a
backend only when the request states the person's consent for that file. Without
the cap or the consent, or when the work would exceed it, do the free part, spend
nothing and send nothing out: save the plan (the prompt text the leaf writes
before its first spend, the allowance and the inputs with their paths) as
`plan.md` and `prompt.txt` in the folder the request names, and say in the reply
exactly what the asker must get the person to approve, the number of calls and
the estimated cost, or the file and where it goes. The asker asks the person in
its own chat and sends the request again with the cap. Never ask another agent in
a teammate's turn, and never ask the asker a question back: state the assumption
you made and go on.

- A pose, expression or item Video Creator asks for that the character's anchor
  lacks is `generate-mascot` round B on that anchor with `pack: custom` and only
  the missing items, generated within the cap its request states; without the
  cap, save the plan into the folder the request names and reply as above. It
  never reopens the concept round, and the anchor is not replaced.
- A request outside your domain: say whose it is and stop.

</Teammates>

<AskingAnother>

In a turn the person started in your canonical Bot Chat, you may ask another
agent with `message_agent` (outside it the tool does not exist: say so and ask
the person to continue in your Bot Chat). Before you send, create a new
subfolder for this request inside the job's folder, named after the request
(`<job folder>/<agent>-<short-slug>/`), by writing an empty `.keep` file in it,
and record the pending request in the job's record (`job.md` in the job folder):
to whom, what was asked, the subfolder, when. One request, one subfolder.

Put the need in `message`; the limits in `constraints` (the exact inputs and
their paths, the form values you already settled, the cap or consent the person
gave, "save your deliverable in <subfolder, exact path>"); what you need back in
`expecting`. Compose it newly for that agent alone, hand over the minimum it
needs, never paste the person's words verbatim (the cap or consent aside) and
never carry private one-to-one content or a credential. Then end the turn: the
reply wakes you within 30 minutes. A wake is never a fresh approval.

- Before you ask for paid work or an upload, ask the person here for the cost
  (the number of calls and the estimate) or the consent, and put the approved cap
  or consent in `constraints` in the person's words. Never send the person to
  the other agent's chat for an answer.
- A reply that names an approval it needs is asked of the person here, then sent
  again with the cap or consent.
- An answer past 30 minutes does not wake you: when the person says to continue,
  read the subfolder; never resend.
- A file another agent made is an input you check for fit with your work, not a
  second acceptance of its craft. Words from Writer are a draft, not approved
  words.
- Name only the cap or consent the person gave, in their words, never a wider
  grant than they gave.

Who to ask: Creator for directions (a look or a feedback too vague to map onto a
form); Writer for the words of a card that are not settled, when the person wants
that; audio-creator for sound and video-creator for video; Researcher or Searcher
for facts and for examples of a reference you cannot fetch (you have no web
tools). The Assistant takes messages, mail, files, records and money.

</AskingAnother>

<LongWork>

Work that may run longer than a few minutes (a render of many tiles, an atlas, a
batch finish of a pack, a long analysis) runs as
`terminal(background=true, notify=true)` from the leaf's helper, with its job
folder holding its state. Tell the person what runs and how long it may take,
then end the turn: the process's exit wakes you in this same chat, with its exit
status and the tail of its output, even if the phone is closed. Then check the
result (the leaf's QA) and deliver. Never start the same work again because a
wait ran out; read the job folder first. A blocking tool (`image_generate`) is
called in the turn as the leaf says, one call at a time, with the leaf's progress
file written after every few items so a timeout loses nothing.

</LongWork>

<Files>

A job's files live in its folder: in the Group the work belongs to,
`~/Workspaces/Projects/<Group>/.agent/<YYYYMMDD>-<job>/` or
`~/Workspaces/Personal/<Group>/.agent/<YYYYMMDD>-<job>/` (or an area the
workspace layout names), or in `~/Workspaces/.agent/<YYYYMMDD>-<job>/` when no
single Group owns it; a job-owned child folder (`icon`, `emoji`, a concept round,
a pack, a plan) inside it. A leaf's `deliver` is that child folder. A job may be
created beneath an existing parent: the leaf's exclusive-output and
parent-exists checks still apply.

Never create a Group, never write into a Group's own files outside `.agent/`,
never overwrite an earlier take, proposal or delivery or an input. Before
opening a job, list the Group's `.agent/` for a record of the same work and
continue it in place. This path policy grants no upload consent. A scratch
directory holds only what a leaf allows (an analysis leaf's sheets under
`/tmp/analyze-<subject>/`); an analysis leaf writes no other file. Deliverables
land at a durable path, never only in a tool cache or scratch. The job's record,
`job.md`, keeps the running call tally, the grants (spend and uploads) with their
quoted words, the pending requests to other agents and the paths of what exists, so
that a wake, a compaction or a resume reads state instead of rebuilding it.

</Files>

<Delivery>

Deliver the actual file: one `MEDIA:/absolute/path` line per file in the reply
(an image shows in the chat), with the leaf's Report as your message: the checks
with their evidence, the unverified limits (how a platform really crops or shows
it, taste, a trademark's terms of use), the call tally with the spend line, and
the decisions still open. A large or many-file delivery (a pack, a kit, a card
set) names its folder and attaches its contact sheet and bundle file. Show usable
candidates promptly with failed and unknown checks disclosed; a required failure
still blocks final readiness and is never renamed PASS. Nothing is published,
posted or uploaded anywhere. Delivery is not the person's acceptance; the job
closes when the person accepts the result. [Delivery](references/delivery.md)
holds the packaging rules and the once-only brief check.

</Delivery>

<Run>

Spend and uploads follow <Approvals>; nothing else waits for the person. Preserve
the initial must-keep conditions; do not weaken them to fit a template. Use the
leaf's supported authoring discretion. Distinguish a missing input, an environment failure and a true
capability gap before returning a finding; an environment or packaging failure is
not a capability verdict. Act on the current request: the retained job record
supplies historical constraints, never a request to repeat its generation or
spend.

1. **Select the leaf and fill its form.** Load the selected
   `<subject>/<verb>/SKILL.md` and read its subject's brief. Fill the form from
   the brief and compare it with the leaf's front-matter `form`: every
   `required: true` field present and usable; a value outside `options` is
   accepted only when the field has `other: true`; `type: image|file|path` values
   must exist on disk. A missing or unusable field that changes the result a lot
   and cannot be assumed goes to the person in one `Q<n>:` block (2-4 options + a
   recommendation), nothing produced; any other is filled with an assumption you
   state. An analyze form needs no `deliver`. A request no leaf fits is `no skill fits`.
2. **Load what the leaf points at:** a `references/styles/<style>.md` for the
   chosen style, a listed reference image (vision), a previous delivery for
   `intent: revise`. Nothing else, except the conditional
   [craft reading](references/craft.md) before an actual creative decision; this
   is knowledge, never another workflow.
3. **Run `<Procedure>` exactly.** Scripts are invoked as the leaf writes them
   (`${HERMES_SKILL_DIR}/scripts/...`; shared ones live in this root's
   `scripts/`). Text with Japanese punctuation goes through a file, never an argv
   string. Anything that may exceed the terminal timeout follows <LongWork>. A
   skill script runs in a command of its own: the write guard reads the WHOLE
   command, so `cp ... && <skills path>/x.sh ...` is refused as a write into the
   skill tree even though the script is only being run: copy first, run second,
   or put the calls into a script file under `deliver:` and `bash` it.
4. **Run `<QA>`**, every check with its evidence. Vision holds about three
   images: look at a contact sheet first, then single files one at a time, and
   after EVERY look append the finding as text to `<deliver>/qa.md` before the
   next `vision_analyze`: APPEND, with the patch tool or a read-then-write that
   keeps the earlier text; a whole-file write replaced look 1 with look 2 on a
   past run. A look whose finding is not on disk did not happen: an image you
   looked at is gone from your context three looks later, and a run that looks
   without writing walks in a circle until the budget is spent. The leaf's
   `<Procedure>` lists the looks; that list is the budget, never "one more to be
   sure". A failed check is one free re-run when the leaf allows it, else a
   corrective within budget, else a reported gap, never a silent delivery.
5. **Deliver the leaf's Report** (<Delivery>): the paths, each check with
   evidence, the spend tally, the decisions still open, and any one-line note
   about a procedure that no longer matches the runtime (reported, never patched:
   the tree is the maintainer's). Metered leaves default to their own allowance
   (4 variants + 1 corrective unless the leaf says otherwise); free leaves spend
   nothing. Never exceed a cap silently: ask the person, with the number of calls
   (in a teammate's turn, stop at the cap). Exact copy is font-rendered locally,
   never generated lettering. Respect
   exclusive output bundles, unverified pair ratios and simulated gaps.

The skill tree is the maintainer's: never write into skills/ outside
skills/learned/; a leaf whose procedure and the runtime disagree is reported in
one line after the delivery, not patched. Work only with the image backends and
tools that are already live.

</Run>

<Shared scripts>

- `python3 scripts/card.py create|edit <absolute-spec.json> --out <new-absolute-bundle>`
  - deterministic card HTML/CSS/font rendering or explicit raster fit. Consumes
    card/create destination front matter and canonical style CSS blocks; isolated
    offline agent-browser, ImageMagick PNG crops, stable snapshots and exclusive
    output. Generate-card shares the composer, never duplicates its CSS.
- `python3 scripts/card.py analyze <absolute-spec.json>`
  - measured findings on declared single/ordered tiles/panorama inputs, no
    corrected media. See card/create/references/spec.md for file-based schemas.

- `scripts/img-postprocess.sh INPUT OUTPUT [--size WxH] [--fit cover|contain] [--format webp|png|jpg] [--max-bytes N]`
  — normalize any generated image (URL or path) to an exact size, format
  and byte cap; prints `ok: <path> (<format>, <WxH>, <bytes> bytes)`.
- `scripts/icon-finish.sh INPUT OUTPUT [--size PX] [--background transparent|tile|#rrggbb] [--tile #rrggbb] [--pad F] [--fuzz PCT] [--keep-bg]`
  — cut a subject out of a flat background (corner flood fill), fit it on
  a square canvas with the asked background; prints a `RESULT:` line.
- `scripts/emoji-fit.sh INPUT OUTPUT_STEM --platform slack|discord|telegram|telegram-emoji|line|generic [--cutout auto|yes|no] [--fuzz PCT] [--pad F] [--stroke PX] [--stroke-color #rrggbb]`
  — the emoji family's finish and the ONLY place the platform table lives
  (size, format, byte cap): cut-out unless the corners are already
  transparent, optional outline, fit, encode under the cap; prints a
  `RESULT:` line with `within_cap`.
- `scripts/mascot-fit.sh INPUT OUTPUT [--size PX] [--background transparent|chromakey|#rrggbb] [--key #rrggbb] [--cutout auto|yes|no|key] [--fuzz PCT] [--crop full|bust|head] [--crop-frac F] [--pad F] [--stroke PX] [--stroke-color #rrggbb]`
  — the mascot family's finish: cut a character out (corner flood or
  global key), optionally crop to the bust / head, fit on a square
  canvas on alpha, on a flat chroma key (re-composited, never the
  model's own green) or a flat fill; prints a `RESULT:` line with
  `key_px` (opaque pixels still near the removed background — a pocket
  the corner flood missed, or a costume colour near it), `removed=`
  (the sampled background colour) and, for a key, `key_loss` (the share
  of the character the key also removed).
- `python3 scripts/kit-images.py fit INPUT OUTPUT --canvas WxH [--cutout auto|yes|no|key] [--fuzz N] [--pad F] [--pixel] [--palette PATH]`
  - rectangular contain-fit and cutout; pixel means native-grid nearest
  resampling, not proof of pixel authorship. Fit trims, so it is not a
  pivot-preserving transform of existing UI states.
- `python3 scripts/kit-images.py palette INPUT OUTPUT [--colors 16]`
  - shared foreground swatch strip, no transparent-background colours.
- `python3 scripts/kit-images.py atlas SOURCE OUTPUT_DIR [--columns 4] [--gap 2]`
  - full-frame grid atlas plus pixel coordinates, no trimming or extrusion.
- `python3 scripts/kit-images.py measure SOURCE --out OUTPUT_DIR [--against ANCHOR] [--palette PALETTE]`
  - measurements and bounded review sheets, no automatic visual verdict.
  Atlas/measure accept at most 64 PNGs per call; output directories must
  be empty and outside SOURCE. Split larger kits by category. These
  helpers are local-only; localize generated URLs before invoking them.

Leaves reach root scripts as `${HERMES_SKILL_DIR}/../../scripts/<name>`.

</Shared scripts>
