# Illustration brief

Read it in the intake step of `generate-illustration`: it turns the person's brief into
the leaf's filled form and says what only the person decides. Never show the form to
the person. The kernel's `<Intake>` and `<Approvals>` apply; this holds what an
illustration adds.

## What to settle

A text-free still is this leaf. Exact copy in the picture is a card
([card brief](../../card/references/brief.md)); an icon, an emoji, a mascot, a kit and a
reimagined photo have their own leaves (see the [kit brief](../../kit/references/brief.md)
for kits). Settle, and infer from what the person already said before asking:

- **Use and audience** → `what_for`.
- **Subject** → `subject`: what the picture shows, with no words in it.
- **Look** → `style`: a named art style or a medium, in the person's words; never
  replaced by a nearby look.
- **Size and format** → `size` (WxH or an aspect; default 1536x1024) and `format`
  (png, webp, jpg).
- Optional `avoid`, `variants` and `note`.

## Choosing and filling

### Allowance

`generate-illustration` is metered. The default allowance is 4 variants + 1 corrective,
TOTAL across resumes, every call counted, failures included; ask it once, before the
first call, as the number of calls and the estimated cost, and the answer is the
grant. A smaller cap the person names overrides it and is never enlarged; a larger
batch is asked with its number of calls first.

A `reference` image leaves the machine for the backend: it needs the person's explicit
consent for that file, asked once in the same message as the spend question. A local
path is not consent, and without consent you work from the text alone and say so.

A base image for `create-pixel-art` is this leaf first; its delivery becomes the
`source` of the pixel unit.

## Round-trip and approvals

- The variants come back with one recommended; the person asks for another afterwards.
  A corrective is `intent: revise <path of the previous delivery>` with the change
  only, within the grant; beyond it, ask the person once for more calls. Every call
  spends and counts against the grant.
- A teammate's request for an illustration generates at once within the cap the
  request states as the person's approval: fill the form, write `prompt.txt` into the
  folder the request names and save the variants there. Without the cap (or the
  reference's consent), generate nothing and say in the reply exactly what the asker
  must get approved: the number of calls and the estimated cost, and any reference
  upload.
