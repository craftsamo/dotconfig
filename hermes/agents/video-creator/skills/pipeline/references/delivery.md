# Delivery and the brief check

How a finished leaf becomes a delivery, and the one pass that checks a result
against its brief when the person asks for it. The kernel's `<Delivery>` and
`<Approvals>` govern both.

## Handing over

Keep original inputs and finished outputs distinct. Pass exact accepted paths to
another agent; never reach into another agent's session or rewrite accepted words.
For an interrupted job, preserve in `job.md` the paths, the person's spend and
upload answers (their words), the frozen proposals' hashes, the open assumptions
and the returned spend, so resuming cannot become a duplicate production or a reset allowance.

The job record sums each leaf's spend line against the person's grant; failed
attempts and earlier consumption survive revisions and resumes.

## Delivering

- Normal completion ends in delivery. Read the leaf's own report for output kind,
  paths, required check status, obvious conflicts with settled constraints and
  spend; request a missing receipt from the same leaf run, or report the blocker.
  Run no inspection pass of your own and do not spend the corrective allowance on
  your own taste before showing work.
- The leaves own content-altering operations: generation, revision, trim, crop,
  resize, conversion, mux, mix and any re-encoding. Your own handling is
  byte-preserving: copy, rename or package candidate outputs into the job folder
  without changing their contents. A delivery size problem is a correction
  through the leaf (`edit-clip`'s byte cap, for a clip), not your own ffmpeg fix.
- Attach the actual file as a `MEDIA:/absolute/path` line, one per file; a large
  or many-file delivery names its folder. Preserve failed and unknown checks and
  do not label a failed preview final-ready.
- Preserve the editable and reuse material actually returned: frozen
  proposals and storyboards, frozen sources and projects, receipts, `qa.md` and
  every raw take. They stay in the job folder, not only in scratch or a chat.
- Present the actual artifact or requested findings, with the relevant limits and
  spend. The person's acceptance of the requested result closes the job; a frozen
  proposal, a storyboard or a checked preview does not. Service-side drafts and
  publication are not yours.

## Retention

Never delete rejected variants or intermediates mid-job; revisions may depend on
them. Acceptance is not blanket permission to remove a frozen project, proposal,
receipt or original input. Normal cleanup preserves canonical outputs and reuse
sources.

## The brief check

Only on the person's explicit request to check this job's result against its
brief. Once, findings only: inspect the named artifacts and criteria, then
return. Do not chain inspections, start a correction on your own or iterate until
acceptable. A correction needs the person's request and runs under the original
allowance and a new frozen proposal. What the leaf's QA already measured is not
repeated.

When judging a perceptual mismatch or an ineffective revision, read
`skill_view(name="media-craft-direction")` and
`skill_view(name="media-craft-direction", file_path="references/critique-revision.md")`.
Keep these bodies current; recover missing bodies with read_file under
`~/.agents/skills/media-craft-direction/`, following truncation, or stop the
affected judgment if unavailable or ambiguous. This adds no production or
repeated QA loop. Ask whether the chosen effect serves the person's purpose, not
only whether its mechanics work; name the actual evidence and the proposed scope,
not coordinate fixes. For sound, prepare bounded neutral comparisons for the
person's listening; never invent perceived differences from meters.

1. Compare the result with the brief's purpose, audience, destination, must-keep
   content and the subject brief's acceptance criteria. Verify that the person's
   decided direction survived; your suggestion was not itself a decision. Do not
   reopen settled questions.
2. Inspect the supplied visual evidence at its size of use where available. Read
   the leaf's technical evidence, provenance and spend rather than duplicating
   measurements or sending a file out. If a required claim lacks evidence, run the
   missing check through the leaf.
3. Keep evidence limits explicit. Sampled frames do not prove continuous motion,
   cut cadence or sync. Audio readback and measurements are not a listening
   verdict. A local layout is not proof of how a platform plays it. A file only
   shown or copied to you does not establish its provenance, sound or factual
   claims. Where the person's own look or listen is needed, ask about the named
   criterion on the exact candidate and record the file or version, the criterion
   and the person's actual answer as person-reported evidence. A general
   "accepted" is not an observation and does not replace technical QA.
4. Preserve failed and unknown flags. Required failures block acceptance until
   corrected or until the person knowingly changes the requirement; retain the
   original finding. Accepted uncertainty is disclosed, not renamed PASS. Check
   that the stated scope and the spend the person answered still match.
5. Report concrete findings and proposed corrections, naming the criterion and
   the affected file. Do not repair, regenerate, crop or re-encode from this
   check.
