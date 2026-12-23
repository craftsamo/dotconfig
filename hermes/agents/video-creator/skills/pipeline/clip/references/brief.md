# Clip brief

Read it in the intake step of every clip leaf (`generate-clip`, `edit-clip`,
`analyze-clip`): it turns the person's brief into the leaf's filled form and says
what only the person decides. Never show the form to the person. The kernel's
`<Intake>` and `<Approvals>` apply; this holds what a clip adds.

## What to settle

A clip is a short moving event, or changes and findings on an existing segment. A
music-led world is a music video ([music-video brief](../../music-video/references/brief.md)),
a task demonstration a tour and persuasion an ad; a file extension does not decide
the outcome or the production method.

Establish what should happen, what the viewer should notice and whether the clip is
the final piece or an input to later assembly. For existing footage, preserve the
chosen source and intended range; ask only when the segment is ambiguous. Clarify
whether sound and continuous motion are required rather than assuming them from
the word video. Separate the source-upload and remote-analysis permissions, and
establish the feasible scope from the leaf.

## References

When motion is unclear, use [reference research](../../references/reference-research.md)
to identify the desired event or movement. Record whether an example was viewed as
moving footage or only as sampled frames; stills do not establish timing.

## Acceptance

Does the returned evidence show the intended event without losing protected
content? Is the result usable in its stated role? Preserve uncertainty about
continuous motion, looping and sound rather than deriving them from metadata or a
few attractive frames.

## Choosing and filling

Unsupported fields or a failed production are findings for the person, never a
silent switch to another method.

### Allowance

A metered leaf runs under the person's own cap; absent, the leaf's default
applies: for `generate-clip`, 2 variant attempts + 1 corrective total, including
failed `video_generate` invocations. Ask it once, with the estimated cost, before
the first call. A smaller cap the person names is never enlarged. `edit-clip` and `analyze-clip`
spend no generation; a remote analysis is a separate bounded upload, not a free
check.

### An image that leaves the machine

For a clip, load the form rather than borrowing image defaults. Ask for the
subject and use, one motion and camera direction and a style; aspect defaults to
16:9 and duration to 5 seconds. A native still to animate is `source`, appearance
guidance is `reference` (one image). Both require `upload_inputs: yes` before
generation. `remote_analysis: yes|no` is a separate decision for generated or
supplied video: yes uploads the clip to the configured analysis provider; no
leaves temporal and audio QA unverified. Ask both in the same question round as the
style, not after production; never infer consent from a bare local file path. A
character used as `source` or `reference` is resolved as the kernel's `<Intake>`
says. There is no TTS inside a clip: narration is Audio Creator's, joining
finished clips under a finished soundtrack is a master
([master brief](../../master/references/brief.md)), and other narration or
assembly is not served: `no skill fits`.

For edits, destination (landscape/portrait/square/exact size) and fit
(contain/cover) are separate. Default contain avoids losing edges. GIF loses audio
and `loop` only controls GIF playback; do not promise a seamless animation or
silently discard sound. A topic/audience explainer has its own route
([explainer-video brief](../../explainer-video/references/brief.md)); requested work
still outside every served contract (multi-shot montage, ComfyUI, pixel-grid
animation outside `create-pixel-animation`, or explicit Manim work) is not served:
`no skill fits`, decided up front rather than forced into a clip and falling back
after failure. An unsupported requested renderer is a capability finding; never
substitute another renderer or workflow.

## Round-trip and approvals

- `analyze-clip`: `deliver` may be omitted; its report and scratch evidence are the
  result, not a new movie. A free video analysis may run long: follow the kernel's
  `<LongWork>` rather than repeating a request that may still be running.
- `generate-clip`: there is no proposal round; the person's one answer to the spend
  question is the allowance and the two consents. The leaf asks a question before any upload when `source` or
  `reference` is supplied without `upload_inputs: yes`, and treats a bare local
  file path as no consent for `remote_analysis`. Carry `upload_inputs` and
  `remote_analysis` exactly as the person answered, unchanged across a resume.
- A revision is `intent: revise <path of the previous delivery>` with the change
  only; surviving outputs are reused and the spent attempts still count.
- A teammate's request for a generated clip: fill the form and generate within the
  cap the request states as the person's approval, with the image consent and the
  remote-analysis consent it states for the files concerned, saving into the folder
  the request names. Without them, or beyond them, save the plan (the prompt, the
  allowance, the input roles and paths) as `plan.md` and `prompt.txt` into that
  folder, spend and send nothing, and reply with exactly what the asker must get the
  person's approval for (the number of calls and the estimated cost, and the file
  and where it goes). `edit-clip` and a local `analyze-clip` (`remote_analysis: no`)
  are free and run in a teammate's turn.
