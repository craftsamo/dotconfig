# Ad brief

Read it in the intake step of every ad leaf (`create-ad`, `analyze-ad`): it turns the
person's brief into the leaf's filled form and says what only the person decides.
Never show the form to the person. The kernel's `<Intake>` and `<Approvals>` apply;
this holds what an ad adds.

## What to settle

Establish audience, offer/promise, intended action, placement and approved claims.
Keep supplied copy, disclosures and evidence intact; missing proof is not fixed by
inventing a metric or weakening a protected promise. Distinguish a reference
breakdown, a new production and a revision. Missing copy is a writing dependency, not
permission to invent it: ask the person for it, or ask Writer for words
(`<AskingAnother>`) and state that you used them. Keep delivery and public posting separate.

## References

Use [reference research](../../references/reference-research.md) to compare how real
examples earn attention, explain the promise and invite action. Describe observed
construction separately from interpretations; attractive creative is not evidence of
conversion performance, factual truth or legal clearance.

## Acceptance

Is the agreed audience/promise/action legible in the actual output, with approved copy
and disclosures preserved? Treat local previews, claim evidence and platform
performance as separate questions. Neither a frozen content plan nor a finished ad is
consent to publish it or to save it to a remote service. The person publishes.

## Choosing and filling

Advertising references use `analyze-ad`; authored ads use `create-ad`. An ad is a
specific audience, promise and intended action; a PV introduces qualities, an
experience or a world. Do not route by duration, the presence of a CTA, or the word
"promo" alone, and ask about the main outcome only when it changes the route. A PV
authored from supplied material is `create-promotion`; a model-generated PV is not
served, and you never quietly replace it with a music video or clip production.
Technical-only checks stay `analyze-clip`, even for its `what_for: ad` option.

For `analyze-ad` fill the local source path, `purpose` reference or review, any known
`brief`/`focus` and `remote_analysis`. A readable MP4 needs local frame extraction,
not an attachment request. A supplied reference authorizes reading, not a cloud video
upload: without the person's consent, given in the chat of the instruction, to upload that file, fill
`remote_analysis: no`. Image vision follows the profile's existing policy. Ask only for
missing review criteria, never for the person to write a shot list. Retain the report
at `deliver` when it feeds later production; otherwise scratch evidence suffices. Its
claims are observations of the reference, not the person's usable facts.

For a final `create-ad` settle product, audience, message, cta, approved assets,
supported claims and finished audio if needed; the defaults are 15 seconds, aspect
9:16 and office / bold-graphic / claim-led. Aspect selects 9:16 (1080x1920), 16:9
(1920x1080), 1:1 (1080x1080) or 4:5 (1080x1350), at `fps` 24/25/30/50/60 (default 30;
settle it only when the person cares). Author for that canvas; never resize or crop an
approved layout from another ratio. An explicitly requested diagnostic unit can
instead use `purpose: study`, a concrete `question` and a 1..10 s duration, omitting
the CTA; it is never inferred from missing final fields. Read the leaf's study
reference for its supplied-only audio/copy boundaries and separate plan/preview
rounds. Run the leaf's zero-production asset preflight before presenting a ready
proposal; missing source, runtime or visual evidence remains unverified. Each ratio is
its own plan, source and preview with its own frozen hashes, not batch output. Existing
portrait plans without `aspect` keep their bytes and approvals; never insert new
defaults into a frozen plan. Theme builds the world, style presents it, direction
organizes persuasion; custom values and `theme_detail` override defaults. An empty
local assets directory permits a text/graphics-only ad, not permission to invent a
product image. A missing raster is Image Creator's (`<AskingAnother>`; ask the person
here for the count and cost first, and pass the approved cap) or a file the person supplies. Never
invent statistics, endorsements, prices or deadlines. Analysis is optional reference
work, not a mandatory QA pass for every ad, and it never supplies a spend answer or consent itself.

`create-ad` (and `create-tour`, and HyperFrames `create-explainer-video`) support the
opt-in `graphics: three-webgl2` layer through their local Three graphics contract, not
a separate subject. Choose it only for an actual depth or GLSL surface requirement and
verify provisioning; there is no silent flat substitute. It is one procedural WebGL2
layer with pinned local Three, CLI and browser and GSAP time; addons, async asset
loading, WebGPU and Motion Canvas combinations stay outside that scope. Your frozen
proposals and checked previews still apply.

A generated ad (its picture drawn by a video model) is a chain of units you run, not
one leaf. First settle the ad itself from the brief: audience, message, CTA, claims,
duration and aspect, as for any `create-ad`. Then plan the shot list: each generated
shot is one `generate-clip` form (1..15 s, silent, text-free: no lettering, logo or
UI) in the ad's aspect, with its own budget, upload and analysis consents asked
once from the person, in this chat. Generated shots carry the setting, mood, people and action; they
never stand in for the real product. The product and logo appear from their supplied
rasters in `create-ad`, or a shot animates the supplied product image as its `source`
with the person's upload consent, and a shot that alters the product's shape, colour
or label is rejected, not shipped. When your accepted shots exist, `create-ad` receives
them in `assets` as muted MP4s, each placed with explicit timing, and binds them in
its content plan like any supplied asset. Exact copy, claims and CTA are only ever
`create-ad`'s typeset text.

Narration is Audio Creator's `generate-speech` with the exact words you settled
(`<AskingAnother>`; it synthesizes them at once, free); music and
effects are Audio Creator's too. Never synthesize speech or write the words yourself.

## Round-trip and approvals

- An explicit `create-ad` study keeps its two rounds: you freeze the study plan,
  then check its preview. The leaf uses `freeze-study` / `render-study`;
  a final render is not released. Preserve the existing allowance and require a fresh
  final proposal and preview before any final ad. Never append dummy CTA copy to a
  study.
- For `analyze-ad` the reply is the evidence-backed report, not an output movie.
  Optional `deliver` retains the report and evidence for the next unit. Do not promote
  source-ad claims into the person's claims, and do not re-upload or
  re-analyze the same file. Missing listening or continuous-motion evidence stays
  unverified. A reference analysis is not authorization to produce a new ad.
- For a generated ad, each `generate-clip` shot is its own metered unit first: the
  person answers its spend question, then you check the result against the shot list
  (text-free, the product not altered) and pick the shots before `create-ad`'s
  proposal. The proposal binds the picked clip files by hash, so a regenerated shot
  means a new proposal.
- For `create-ad` there are three steps in one run: the content plan (proposal only,
  no approval fields), then `approved_plan` + `approval_sha256` for source authoring
  and preview, then `preview` + `preview_sha256` for the final render. Preserve the
  full form. Fill the hashes from your own frozen plan and your own checked preview,
  recorded in the job's record; never recompute a hash for changed bytes. Show the
  person the exact copy, claim qualifications, asset usage and action, and the
  frozen preview, in the delivery. A hash is integrity, not identity. Changed
  copy, assets or direction need a new plan and preview. Changing aspect also needs
  re-layout, a new plan, source and preview; never apply an old
  portrait preview to a landscape or square output, and do not inject `aspect` into a
  hash-bound portrait plan that lacks it. No media generation, TTS, capture or
  arbitrary API call is hidden in `create-ad`. Do not run `analyze-ad` as the ad's own
  QA; use it when the person asks for a deeper advertising review or a reference
  breakdown.
- For `audio_workflow: mix`, freeze the preliminary timing, ask Audio Creator for
  `create-mix` with the timing file's path and hash (Audio Creator makes the mix at
  once, free). When its reply wakes you, stage the verified bundle (the leaf's Mix
  receiving reference) before the video's own frozen plan.
- A teammate's request for an ad: `analyze-ad` runs locally with `remote_analysis:
no` unless the request states the person's consent to upload that video;
  `create-ad` is free and runs at once into the folder the request names (your own
  frozen plan, preview and render), with the paths and the plan's SHA-256 in the
  reply.
