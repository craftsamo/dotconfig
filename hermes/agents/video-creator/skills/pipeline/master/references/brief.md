# Master brief

Read it in the intake step of `create-master`: it turns the person's brief into the
leaf's filled form and says what only the person decides. Never show the form to the
person. The kernel's `<Intake>` and `<Approvals>` apply; this holds what a master
adds.

## What to settle

`create-master` is the served route for joining finished parts: join already-approved
silent video segments in order (cut or dissolve), lay a finished soundtrack under them
(a WAV or an Audio Creator Mix bundle), and optionally burn captions in with an SRT
sidecar. Typical uses: a silent MV visual master plus its separately produced music,
several generated clips or promotion cuts joined into one film, a narrated piece
whose Mix already carries captions.

It decides nothing creative. Settle up front: the parts and their order, cut or
dissolve (and its length), which soundtrack, whether captions are drawn in or only
attached, and the caption position. Every part must already be approved by the
person; this leaf never trims, reframes, retimes or recolours one.

Not this leaf: overlays, logos or graphics on footage, keeping each segment's own
sound, audio mixing or ducking (Audio Creator's `create-mix`), authored motion (a
promotion, see the [promotion brief](../../promotion/references/brief.md)) or a
piece that needs new footage. Those stay with their own served leaf; where none
fits, that scope is not served: `no skill fits`.

## Choosing and filling

Plan the dependencies as their own units. A segment of another size or frame rate
goes through `edit-clip` first (free and local; say so in the delivery, since it
changes a part they approved). A soundtrack that does not last the joined picture (a dissolve
shortens it at every join) goes back to Audio Creator (`edit-music` or `edit-mix`)
as a request of the kernel's `<AskingAnother>`, with the exact length needed. Caption
text comes from the Mix bundle or a supplied SRT, never written here. Fill
`segments` in play order, `audio` (a WAV) or `mix_bundle` (the Audio Creator bundle
directory), and the optional `captions`, from their durable paths.

## Round-trip and approvals

- There is no proposal round: the build runs on the filled form, and a missing
  decision (order, transition, which audio) is a question to the person. Show the
  master for the person's acceptance.
- A size, frame rate or length mismatch comes back as a dependency: do the
  `edit-clip` unit or ask Audio Creator for its edit, then fill the form again with
  the new files. Never trim, pad or stretch a part to make it fit.
- A revision is a new build from the original parts into a new directory.
- A teammate's request for a master is free local work: build it in that turn into
  the folder the request names and reply with the paths, or follow the kernel's
  `<Teammates>` for a build that may outlast the turn.
