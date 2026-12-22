---
name: generate-mascot
description: >-
  A mascot character — a brand's, product's or team's — designed from a
  concept by an image model in a named style (game-2d, chibi, anime-2d,
  retro-cartoon, flat-vector, painterly, pixel, clay, low-poly, toon-3d,
  crayon, or a described one), in
  the person's palette, cut out on a transparent, chroma-key or flat
  background. Two rounds in one spend: without an `anchor` it draws three
  full-body concept candidates and you pick the best; with one (or, when a
  pack is asked, with your own pick) it draws a pack on that character
  (turnaround, poses, or a custom list). The anchor is what every later
  asset of the character — an emoji pack, a sticker, a video — takes as
  its reference. Metered.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [mascot, generate, image_gen, character, style, metered]
    category: hands
    hands: image-creator
    cost: metered
    output: "round A: concept/concept_v<N>.png (full body, 1024 square, transparent) + sheet.png + silhouette.png + qa.md; round B: pack/<slug>_<item>.png per item + sheet.png + manifest.json + qa.md"
    form:
      concept:
        required: true
        type: text
        label: "who the mascot is — species or object, personality, the two or three features that make it recognisable, what it represents, where it will live"
        example: "開発ツール Forge のマスコット。小型の作業ロボット、好奇心旺盛で几帳面。頭にヘッドランプ、胸に六角ナットの紋章。README と Slack と動画に出る"
      style:
        required: true
        options: [game-2d, chibi, anime-2d, retro-cartoon, flat-vector, painterly, pixel, clay, low-poly, toon-3d, crayon]
        other: true
        label: "a listed style (references/styles/<style>.md), or a described look in a sentence"
      palette:
        required: false
        label: "the character's colours, as hex or words — two or three, in order of area"
        example: "electric blue + storm grey, a warm yellow accent"
      background:
        required: false
        options: [transparent, chromakey]
        other: true
        label: "transparent (default) | chromakey (the cut-out re-composited on flat #00ff00, for video keying) | #rrggbb flat fill"
      framing:
        required: false
        options: [full-body, bust, head]
        label: "how much of the character is drawn (default full-body; a mascot is designed whole and cropped later by edit-mascot)"
      reference:
        required: false
        type: image
        label: "a logo, sketch, existing character or brand image whose shape / motif / colours carry over (never copied)"
      anchor:
        required: false
        type: image
        label: "the chosen concept from round A (your pick, or the person's file); present = draw the pack on it"
      pack:
        required: false
        options: [turnaround, poses, custom]
        other: true
        label: "round B: a listed pack (references/packs/<pack>.md), custom (items only), or a described set"
      items:
        required: false
        type: text
        label: "extra items, or the whole list for pack: custom — one per line, each `name: pose / expression / prop`"
        example: "wave: right hand raised in a wave, smiling\nthinking: hand on chin, eyes up"
      size:
        required: false
        type: int
        label: "canvas edge in px, square (default 1024)"
      slug:
        required: false
        label: "filename stem (default: a short slug of the character's name)"
      note:
        required: false
        type: text
---

<Procedure>

The two rounds exist because a mascot is the identity every later asset
copies: a pack — or an emoji set, or a video — drawn on the wrong
character is the most expensive mistake this leaf can make. Round A is
three images and your own pick from them; a pack, when one is asked, is
drawn on that pick within the one spend the person granted, and the
candidates ship with it.

0. Read [the mascot brief](../references/brief.md) and fill the form from the
   brief; ask the person one batched `Q<n>` only for what changes the result a
   lot and cannot be assumed, and the one spend question (the calls of both
   rounds and the estimated cost, with the upload consent for a `reference`
   image in the same message). A teammate's request runs within the cap its
   request states (kernel `<Teammates>`); without that cap it stops after
   round A's step 1, with `prompt.txt` saved and no `image_generate` call.
   Resolve the inputs. `size` defaults to 1024,
   `framing` to `full-body`, `background` to `transparent`. Load
   `references/styles/<style>.md` for
   a listed style; for a described one write an equivalent block yourself
   in the same shape (Look / Prompt block / Avoid / QA cues) into
   `<deliver>/style.md`. Write `<deliver>/character.md` — three lines
   that survive both rounds: the features that make the character
   recognisable (from `concept`, and from one vision look at `reference`
   when there is one: shape, motif, colours to carry over — never
   "copy"), the palette in order of area (from `palette`, else propose
   one from the reference or the concept and SAY so in the report), and
   what NOT to draw (incidental background, text, a second character).
   Choose `<bg>`, the flat colour the model draws on: pure `#00ff00`
   green, unless the palette contains green — or is led by browns,
   olives, khaki or yellow-greens — then `#ff00ff` magenta. The model
   draws the green duller and darker than asked (a sampled `#53C440`
   sits inside a 30 % key of a chestnut-brown apron), so a palette near
   that drift loses colour to the key. Never white: a mascot has eye whites and specular highlights, and on
   a white `<bg>` the finish's `key_px` counts them (thousands on a
   clean cut-out, earned on the first live run) so the leak check is
   blind. The model cannot draw transparency; the finish cuts the
   subject out.

**Round A — the concept (no `anchor` in the form).**

1. Compose ONE prompt: "<style prompt block> of <character.md features>,
   <framing>, standing, facing the viewer, neutral friendly expression,
   feet visible (full-body), arms slightly away from the body" with
   `<palette>` and `<bg>` filled in. Arms away from the body matter: an
   arm against the torso makes an enclosed pocket the corner flood
   cannot reach. End with "single character, centred, no text, no
   watermark, no ground shadow". Write it to `<deliver>/concept/prompt.txt`
   BEFORE the first spend.
2. Generate 3 candidates (a cap the person names, `concept: N`, overrides; the
   allowance of both rounds was asked once, kernel `<Approvals>`): one
   `image_generate(prompt, aspect_ratio="square",
   reference_image_urls=[<reference>])` per candidate — pass the
   reference only when there is one and the backend advertises the
   argument. Keep each raw file as `<deliver>/concept/raw/v<N>.<ext>`;
   append the model the tool reports to `prompt.txt`. A failed call is
   retried once, then counted.
3. Finish each candidate:

   ```
   ${HERMES_SKILL_DIR}/../../scripts/mascot-fit.sh <raw> <deliver>/concept/concept_v<N>.png \
     --size <size> --background <background> [--key "#0000ff"]
   ```

   Read `RESULT:`. `removed=` is the background colour actually sampled
   from the drawing. `key_px` is the count of opaque pixels still near
   it — background trapped in a pocket (between an arm and the body,
   under a tail, inside a handle, between hair locks) that the corner
   flood cannot reach at any fuzz, OR a costume colour that merely sits
   near `removed=`. `key_px > 50` → re-run with `--cutout key --fuzz
   30%`, which keys the colour everywhere and erodes 1 px; free. Then
   read `key_loss`, the share of the character the key also removed:
   ≤ 0.03 is pockets cleared — keep it; above that the key is punching
   holes in a palette colour — step the key down (`--fuzz 18%`, then
   `12%`) while `key_loss` stays ≤ 0.03, and if pockets still show on
   the sheet keep the corner-flood finish and name the pockets in
   `qa.md`: they are a corrective generation on magenta (or `#0000ff`
   blue when the palette has pink, red or purple), never a key that
   eats the costume. A high `key_px` with `key_loss` ≈ 0 and no visible
   pocket on a contrasting ground is costume, not background.
   A cut-out that ate part of the character (coverage dropped, a limb
   missing on the sheet) is re-run with `--fuzz 5%`; a fringe of the
   background colour on the edge with `--fuzz 16%`, then `30%`. All of
   that is free and comes before any corrective generation. `pixel`:
   add `--pad 0.1` and confirm the grid survived the resize.
4. Look — exactly three looks, and after each one append its finding
   to `<deliver>/concept/qa.md` with the file tool BEFORE the next
   `vision_analyze` (an image is gone from your context three looks
   later; a run that looked without writing cycled 152 times through
   three candidates and never reported):
   (a) one contact sheet of the candidates —
   `magick <v1> <v2> <v3> -resize 320x320 -background '#888888' -gravity
   center -extent 336x336 +append <deliver>/concept/sheet.png` (not
   `montage`: ImageMagick 7 here has no default font) — write one line
   per candidate against `character.md`: features present (name them),
   palette kept, each style QA cue with a verdict, cut-out clean, no
   text / second character / ground shadow; this is where the
   candidates are COMPARED — there is no per-candidate native look;
   (b) the silhouette sheet —
   `magick <v1> <v2> <v3> -alpha extract -negate -resize 160x160
   -background white -gravity center -extent 176x176 +append
   <deliver>/concept/silhouette.png` — a mascot must be recognisable as a
   black shape: write which candidate's silhouette reads best and any
   whose silhouette is a blob; (c) the candidate you will recommend,
   alone at native size — write what the sheet could not show (outline
   continuity, shading tones, the emblem's detail). Then `qa.md` is the
   evidence and the report is written from it.
5. Pick. From the sheets and the looks, choose the best concept by your own
   check against `character.md` and the silhouette verdicts, and write which
   one and why, with a line on each other candidate, into
   `<deliver>/concept/pick.md`. A person who only wanted the character gets
   the concept as the deliverable: show the contact sheet, the silhouette
   sheet and the candidates (each file as a `MEDIA:/absolute/path` line) with
   your pick and why, and stop; never open round B on a request the person
   did not make. When a pack is asked (`pack:` filled), do not stop and do not
   ask: continue at once as `intent: revise <this dir>` with
   `anchor: <your pick>`, and deliver the candidates with the pack, so the
   person can ask for another pick afterwards; a pack redrawn on another
   candidate is new spend, asked once. Your pick is not the pack's
   acceptance.

**Round B — the pack (`anchor` present).**

6. Read the previous `prompt.txt`, `character.md` and `style.md` from the
   `revise` dir; `anchor` is your pick, a candidate the person names
   afterwards, or another file the person supplied — either way it is now
   the ONLY reference. For a
   listed `pack`, read `references/packs/<pack>.md` and append `items`;
   for `custom`, `items` IS the list (fewer than 2 items → `Q1:`); for a
   described pack, write 4-8 items yourself into `<deliver>/pack.md` in
   the same table shape. Every item is `name: pose / expression / prop`;
   a name is a slug because it becomes the file name. Write
   `<deliver>/pack/prompt.txt` with the base prompt: "<style prompt
   block> of the same character as the reference image —
   <character.md features> — <ITEM>, <framing unless the item names
   one>, <bg> background, single character, centred, no text, no
   watermark, no ground shadow". A prop that carries the item (a flag, a
   wrench, a speech bubble) is written LARGE, saturated and clear of the
   body's own colours — earned on the emoji family: pale or small props
   vanish at display size.
7. Generate one image per item, in the pack's order:
   `image_generate(<base prompt with ITEM filled>, aspect_ratio="square",
   reference_image_urls=[<anchor>])`. Keep raws as
   `<deliver>/pack/raw/<item>.<ext>`. Budget: 1 per item + ceil(n/4)
   correctives (a cap the person names overrides). The calls run in the
   foreground one at a time; after every 4 items write the progress into
   `<deliver>/pack/progress.md` so a timeout loses nothing.
8. Finish every item with the same `mascot-fit.sh` options as the anchor
   (a character that needed `--cutout key` in round A needs it for every
   item). Write the calls into `<deliver>/pack/finish.sh` and run it with
   `bash`: an inline `for` loop over a script variable trips the terminal
   guard, a script file does not.
9. Look, in this order, appending each finding to `<deliver>/pack/qa.md`
   before the next look: (a) a contact sheet of the pack at 256 px on a
   grey ground (`-resize 256x256 -background '#888888' -gravity center
   -extent 272x272`, `+append` rows of 4, `-append` the rows; a pack over
   eight is read in halves — a run holds about eight looks) — identity:
   every item is the anchor's character (same features, same palette,
   same proportions); (b) the same sheet at 25 % (`-resize 25%`) — every
   pose still reads at thumbnail size; (c) single items only where (a)
   or (b) raised a doubt, one at a time, at most one look per doubted
   item.
10. Correctives: an item that fails identity or pose gets ONE
    regeneration with the prompt adjusted by what failed (append the
    change to `prompt.txt`), within the corrective budget; then stop. An item
    that still fails stays marked and is delivered with the mark; a further
    corrective for those items only is new spend, asked once, never taken.
11. Package: `<deliver>/pack/manifest.json` — `[{"item": "wave", "file":
    "<slug>_wave.png", "bytes": N, "passed": true|false}]`. Items that
    failed are packaged and marked, never dropped silently.

`intent: revise` on round A (a new concept round after feedback): read
the previous `prompt.txt`, change only what the form or the note changed,
keep the same `<bg>` and finish options, and number the candidates on
from the previous round (`concept_v4` …) so nothing is overwritten.

</Procedure>

<QA>

Every check with its evidence:

- **Round A** — per candidate: `RESULT:` shows `width=height=<size>`,
  `corner_alpha=0` (transparent) or `=1` (chromakey / fill), coverage
  0.2-0.7 for full-body (a character, not a blob and not a sliver),
  `key_px` ≤ 50 (or, when it is costume near `removed=`, `key_loss`
  ≈ 0 and no pocket visible on a contrasting ground — say which);
  a key finish only with `key_loss` ≤ 0.03; vision against `character.md`: every recognisable
  feature present (name them), palette kept, style cues from the style
  file each named with a verdict; one character, no text, no watermark,
  no ground shadow, feet visible for full-body.
- **Silhouette** — vision on `silhouette.png`: the recommended candidate
  is identifiable as a black shape; a candidate whose silhouette is a
  blob is named as such.
- **Round B, per item** — `RESULT:` as above; the cut-out has no ghost
  rectangle, no holes, no fringe.
- **Identity** — vision on the 256 px sheet: every item is the anchor's
  character (features, palette, proportions); name any drift.
- **Pose** — vision on the 25 % sheet: each item reads as the pose its
  line names at thumbnail size.
- **Style** — the style file's QA cues, on the sheet.
- **Count** — the number of files equals the number of items; the
  manifest lists every one with `passed`.

A failed check is one free re-finish when fuzz, key or pad can fix it,
else one corrective generation within budget, else marked in the manifest
and named in the report — never a silent delivery.

</QA>

<Report>

Tell the person `generate-mascot` + style + background; which backend received
the reference (the person's image left the machine for it); round A: the
candidates (each as a `MEDIA:/absolute/path` line) with their `RESULT:` numbers,
the three looks' findings from `qa.md`, the palette you used when the form had
none, and your pick with why; round B (when a pack was asked): the sheet (as a
`MEDIA:/absolute/path` line), the manifest path, each QA check with evidence,
items marked failed and why, and that a further corrective for those items, or
the pack on another candidate, is new spend asked once; `spend: img
<calls>/<budget>` (correctives included); the assumptions you made.

</Report>
