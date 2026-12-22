# Promotion brief

Read it in the intake step of `create-promotion`: it turns the person's brief into the
leaf's filled form and says what only the person decides. Never show the form to the
person. The kernel's `<Intake>` and `<Approvals>` apply; this holds what a promotion
adds.

## What to settle

Settle from the brief only what changes the piece: `subject`, `what_for` (purpose,
destination, viewer), aspect, duration and fps if not obvious (fps defaults to 30; with
a reference you propose the reference's nearest allowed rate, e.g. 60 for a
59.94/60fps film), any exact copy they fix, supplied assets, and the look and energy in
their words; ask only what the brief lacks and cannot be assumed. Do not ask the person
for a storyboard, a shot list or timings: you decide them. A reference video is read
locally; it never authorizes an upload. The storyboard you freeze is the structure
(beats, timing, copy, seams, audio plan); the look is iterated after it, so do not ask
the person to sign off pixel sizes. Reproducing a third-party brand, logo or copy needs the person's
permitted-use statement (for example "internal study, not published"), quoted verbatim
in `note`; without it, the form says `inspiration`.

## Choosing and filling

`create-promotion` is the route for authored motion design: a launch or promo piece,
brand/sizzle video, feature reveal, kinetic typography or logo sting that you design
and draw yourself in HTML/CSS/SVG/GSAP, 3..60 seconds at 24/25/30/50/60fps (16:9
default, 9:16, 1:1, 4:5). It is not a UI task walkthrough (`create-tour`), a
CTA/claims advertisement from approved assets (`create-ad`), a learning explainer
(`create-explainer-video`) or model-generated footage (`generate-clip` /
`generate-music-video`). Ad means a specific audience, promise and intended action; a
PV primarily introduces qualities, an experience or a world, and neither duration nor a
CTA alone decides. A PV authored from supplied material is this leaf. A generated ad
is not a leaf of its own: its picture is text-free `generate-clip` shots, which
`create-ad` then composes as supplied muted footage with the exact copy, claims,
product/logo rasters, CTA and audio. A model-generated PV is not implemented; never
silently route a requested generated ad or PV to a music video.

"Reproduce this video" or "make one like this" with a motion-graphics reference is
this leaf with `reference_use: reproduce` or `inspiration`. A PV or showcase reel that
introduces a store, site, product or event through its own photos, page stills or
footage is this leaf too, with that material as `assets`; its facts (items, prices,
hours, claims) come only from the material or the person. A series (one reel per
store) is one delivered first episode, then one form per store with `series_of`
pointing at that episode's directory: each episode shares the series' look and
ending, opens on its own material, and gets its own frozen storyboard.

Plan the dependencies up front. You draw vectors and UI yourself but have no image
generation, TTS, music or SFX. The expected units: your frozen storyboard, then Audio
Creator's soundtrack (music and/or SFX, usually a Mix master; free) scored to the
storyboard's audio plan, then any raster asset the storyboard lists as pending through
Image Creator. Each is its own unit (`<AskingAnother>`); a raster generation spends, so
ask the person here for the count and cost first and pass the approved cap in the
request. A piece the person wants silent is `audio: none` in the storyboard, stated, not
assumed. Voice-over is Audio Creator's `generate-speech` with the exact words you
settled (it synthesizes them at once, free); unsettled words are Writer's. Never synthesize speech, generate images or
write the words yourself.

## Round-trip and approvals

- Round A returns `proposal-v<N>/storyboard.md`, its SHA-256, a status and a pending
  list. Record them in the job's record; the storyboard itself (beats, copy, design,
  motion language, audio plan) goes to the person in your delivery, and no one approves
  it. Never recompute a hash for changed bytes. Your own frozen storyboard,
  `approved_plan` + `approval_sha256`, releases authoring, draft renders and, once the
  pending items are resolved, the final render in the same run.
- For each pending id, ask its producer as its own unit (`<AskingAnother>`), naming the
  storyboard's path and hash, and place the finished file it delivers:
  - `audio`: brief Audio Creator from the storyboard's `## Audio plan` (tempo, energy
    curve, drop and hit times in seconds, SFX list with times, exact duration). The
    usual path is `generate-music` or `create-music` for the bed, `create-sfx` /
    `generate-sfx` for hits, then `create-mix` to place them on the storyboard's
    timeline and return one master WAV. These are free: when the reply wakes you,
    take the master's path from its subfolder, place it, and resolve `audio` in your
    inputs file.
  - `image:<name>`: Image Creator's fitting leaf with the storyboard's exact spec
    (subject, size, background/alpha, style); ask the person here for the count and
    cost first and pass the approved cap. Never generate it yourself.
- The frozen storyboard covers structure: beats, timing, verbatim copy, seams and the
  audio plan, with the look described in words. It does not fix sizes or layout. After
  freezing you iterate the look against the reference as far as the drafts show is
  needed: redrawing, resizing or restyling a scene needs no new storyboard. Changed
  beats, copy, duration, aspect or audio plan need a new numbered storyboard and hash.
  Keep what the person said about a reference verbatim, and analyze the
  reference yourself; never replace it with your own summary.
- For a series episode, `series_of` is the earlier episode's delivery
  directory (its `proposal-vN/` and final render) and this subject's own material is
  `assets`; never reuse an earlier episode's storyboard hash.
- A teammate's request for a promotion is free and runs at once: fill the form, run
  `propose` into the folder the request names and continue there, replying with the
  storyboard's path and SHA-256 and the paths of what you made.
