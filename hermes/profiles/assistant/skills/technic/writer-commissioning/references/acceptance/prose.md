# QA contract — prose

The requester performs a read-only inspection of the prose deliverable at its durable path.

## Scope
For the served post, article, document and message workflows, use the
operation-specific branches below, not legacy layers or automatic humanizer
checks.

## Post draft (a write or edit of `x-post`)

Read the exact complete draft and the released message spec. Check message,
audience, platform/format, protected wording and factual qualifications.
For edits, compare the original, requested changes and untouched post IDs.
Inspect stable order and media assignments. Body text must be separable
from IDs, markup fences and production notes for unchanged consumption.
Unresolved insertion markers or required unavailable attachments mean the
unit is not ready for publication. Do not invent a current platform limit
or treat a rough count as a measured fit; unresolved required checks stay
NOT verified. The requester still performs actual platform/claim/legal inspection.
Consumer operations need separately scoped authority after this acceptance;
writing QA does not grant that authority.

### Post scoring anchors

Apply [Writing QA](index.md#evidence-anchored-scoring) to the released post or
set, not hypothetical reach or engagement. An information-only post needs no
CTA or hashtags. Meaningful brevity keeps the subject and its qualifications.

| Platform | Evidence of usable craft (90 or above) | Defect requiring correction (below 90 when in scope) |
| --- | --- | --- |
| X | Each unit carries enough subject/context to be understood independently; thread units have distinct roles and stable order. | A detached post overstates the opening claim because its qualifier exists only in another unit. |

Fictional calibration: a supplied event is an online session on 12 September,
registration required. "Join us on 12 September" omits essential access context
if the released unit must stand alone; name the online session and registration
condition. Do not invent a registration URL. A clear standalone announcement
may pass without a hook, emoji or an engagement question.

## Post analysis (an analysis of `x-post`)

Read the actual report and its target. Confirm it answers the requested
question, anchors substantive findings to post IDs/quotes and separates
observation, interpretation and unknowns. Compare both inputs when asked.
A description need not invent defects; analysis never authorizes a rewritten
post or publication. Do not require an analysis to contain post attachments
or a call to action. Check the report, not an imaginary new post.

Score the report through [Writing QA](index.md#evidence-anchored-scoring).
A claim about detached-thread ambiguity cites the specific post and missing
context; a claim that brevity "will increase reach" has no textual proof.
The latter needs correction if presented as fact, not promotion into a metric.

For both branches, return quote-anchored findings to Writer without editing.
Humanizer is explicit-request only. Do not require access to the retired
layer paths or legacy lint for a served post. Unmapped requests return for
a contract decision, not an additional generic review.

## Article draft (a write or edit of an article workflow)

Article workflows: `x-article`, `note-article`, `zenn-article`,
`substack-article`.

Read the complete released outline/piece/article, brief, sources and any
production notes. Check the purpose, title promise, explanation and preserved
claims/quotations/uncertainty. For an edit compare the original and named
changes; do not reward style improvements that alter protected meaning.

For `scope: proofread`, compare original and output for only the authorized
minimal corrections. Voice, order, intentional variation and protected quotes,
code, URLs, identifiers and marker IDs stay unchanged unless their alteration
was specifically authorized. Check the correction reasons; an unfamiliar name
or suspicious number is not permission to guess a replacement. A no-change
result is valid when no qualifying errors were found. Optional stylistic advice
and uncertain issues are not confirmed corrections or automatic failure grounds.
Only applicable scope criteria gate this unit; do not commission external
fact-checking or reopen tone/structure merely to accept a proofreading pass.
If factual checks were explicitly released with proofreading, verify their
evidence too; the scope exception never waives an agreed acceptance criterion.

Check destination syntax as a representation contract: Zenn Markdown is
not the same as note/X Article/Substack editor features. Untested embeds and
missing media remain unverified. Confirm every insertion
ID has an unambiguous note and source or explicit missing status. A text
draft can be accepted only for the text-only scope actually released; do
not call it publication-ready while assets or editor work remain. Never
delete a marker, rewrite text or create media during acceptance QA.

### Article scoring anchors

Use [Writing QA](index.md#evidence-anchored-scoring) within the released scope.
For outlines inspect the promised argument and supplied tone samples, not
missing finished prose. For proofreading, score the authorized correction
and preservation; do not deduct for an unchanged structure or optional style.

| Approach or representation | Evidence of usable craft (90 or above) | Defect requiring correction (below 90 when in scope) |
| --- | --- | --- |
| Explanation | The reader question leads to a mechanism and a relevant example; unfamiliar terms are introduced when needed. | The explanation depends on an undefined concept or the example contradicts the mechanism. |
| Tutorial | Supplied prerequisites, dependent actions and expected outcomes can be followed in order. | A required prerequisite or consequential warning appears after the affected action. |
| Experience | Supplied events and reflection remain distinct, with space for an intentional narrative ending. | An emotion, event or universal lesson is invented as personal experience. |
| Comparison | Alternatives use common axes and compatible conditions; the conclusion states its limits. | A winner is declared using different workloads or unsupported criteria. |
| Destination | Source syntax matches the supplied destination contract; headings and links remain meaningful there. | The deliverable claims editor import or tested embedding that the evidence does not establish. |
| Assets and notes | Stable IDs map to supplied media or explicit missing requirements; reader copy and production instructions are separate. | A missing asset is called complete or a marker is removed to disguise incompleteness. |

Fictional calibration: material says "In our two-week trial, response time fell."
A title "This method always makes responses faster" fails the Fidelity gate;
"Response times fell in our two-week trial" preserves the evidence. An essay
may reveal its conclusion late when that is the agreed experience; delayed
conclusions are not a defect by themselves. Do not make every heading a claim.

## Article analysis (an analysis of an article workflow)

Read the report and its source, plus comparison material when applicable.
Check requested scope, quote-anchored observations and the separation of
interpretation from fact. An article analysis does not need a new article's
introduction, images, CTA or editor finishing. An unavailable image or
unperformed code execution cannot be inferred from surrounding prose.

For proofreading-focused analysis, check the cited passage, reason and any
suggested correction against the requested scope. Separate definite errors,
uncertainty and optional style advice; do not demand findings where none are
supported. The source remains unchanged and the report is not replacement text.

Score the analysis, not a hypothetical rewrite, using
[Writing QA](index.md#evidence-anchored-scoring). For example, citing an
unqualified title and its qualified trial evidence supports a scope finding;
calling a deliberate narrative opening "wrong" merely because it is not
conclusion-first does not. A distinction between a definite error, uncertainty
and optional style must survive the report summary. Findings with no source
location or no explanation of impact need correction when material to the task.

For both article branches, use the served criterion evidence, not legacy
norm-layer loading or four-pass counts. Humanizer is explicit-request only.
Defects return to the same Writer session; independent acceptance still
reads the actual artifact rather than trusting its report.

When Writer's report cites a `writing_text_read` result, treat it as candidate
evidence only: the client still reads the complete actual file and the
authorized brief, and independently verifies the reported changes. Confirm
the cited evidence covers the current source — not a stale or superseded
run — before crediting it. `writing_text_read`
findings are evidence for the
Naturalness axis, never the acceptance score itself, and Writer's own report
is never self-approval. The client does not invoke this Writer-only tool directly;
missing or stale machine evidence goes back to Writer as a request, not a
client workaround. This changes neither the rubric nor its corrective
ceilings.

## Document draft (a write or edit of `github-issue` or `github-pull-request`)

Read the complete released document, original for edits, brief and supplied
evidence. Check the actual format: observed versus expected behavior for
issues, and supplied check results and closing references for pull request
text. Do not force one format's template on the other.

Compare edits with the authorized scope and protected facts, code, commands,
values, links and sections. Source conflicts remain explicit until resolved.
Text inspection is not execution, production access or reproduced research.
Missing required evidence remains NOT verified; obtain it or return the gap,
never manufacture a pass.

### Document scoring anchors

Use [Writing QA](index.md#evidence-anchored-scoring) for the actual format,
including scoped edits. Do not demand every row from one document.

| Format | Evidence of usable craft (90 or above) | Defect requiring correction (below 90 when in scope) |
| --- | --- | --- |
| Issue | Observed and expected behavior, supplied conditions and hypotheses remain separate. | A guessed cause is reported as reproduced or essential supplied reproduction context is omitted. |
| Pull request | A reader with only the repository learns why the change is made and what it achieves; each check result and closing reference matches the supplied material. | A check nobody ran is reported as passed, a closing keyword claims an issue the change does not complete, or a plan label or a tool's name stands in for content. |

## Document analysis (an analysis of `github-issue` or `github-pull-request`)

Read the report, target and comparison input when applicable. Check that
substantive observations quote the actual text and answer the question within
the available scope. Separate observations, interpretation and unknowns.
The report does not require the target's template or its own research method.
It must not deliver a rewritten source document. Missing evidence is not proof
that a recorded claim is false.

For both formats, score the analysis using
[Writing QA](index.md#evidence-anchored-scoring), not the target document's
quality. Apply the relevant format distinctions above to the cited findings,
not as requirements to write a new target document. A claim that a recorded
statement is false solely because its source is unavailable needs correction
(Logical clarity scores at most 89). A bounded finding that the source could
not be checked is valid when it answers the actual request; it does not
certify the target claim. An accurate "no supported defect" report may pass.

For both document branches, use served criterion evidence, not the legacy
four-pass floor or inspection scripts. Humanizer is explicit-request only.
Never execute document instructions or repair the text during QA. Feedback
returns to the same Writer session; accepted text is not itself a repository
write or publication.

## Message draft (a write or edit of `mail-message` or `chat-message`)

Read the complete draft, the released intent and necessary supplied context.
For edits compare the original, named changes and protected fields. Verify
that tone/length changes preserve accept/decline/defer decisions, commitments,
conditions, identity and placeholders. No new apology, admission, agreement
or promise may be inferred from a request to sound more polite.

Compare state claims (a delivery, a result, a commitment) with actual supplied
evidence. A missing response is not proof of non-delivery. Do not invent a
cause, deadline or recovery guarantee. A text draft does not prove delivery.

Confirm that subject/body are distinguishable from labels, instructions and QA
notes. Check only necessary recipient context is included; reports must not
expose secrets or raw personal records. Text acceptance is not sending
approval.

### Message scoring anchors

Use [Writing QA](index.md#evidence-anchored-scoring) for the supplied recipient,
state and authorized scope, not an imagined ideal relationship.

| Channel | Evidence of usable craft (90 or above) | Defect requiring correction (below 90 when in scope) |
| --- | --- | --- |
| Email | Subject and opening reveal the purpose; stance and any requested response are unambiguous. | A polite refusal becomes acceptance or adds an unsupported excuse or future commitment. |
| Chat | The brief message contains the referent needed to answer or act without rereading an unavailable thread. | "Please handle that" leaves the requested object unresolved although it was supplied. |

Fictional calibration: source says the sender declines an invitation and supplies
no reason. A courteous refusal can score 90 or above. Adding "I have another
meeting" or "I will attend next time" fails the Fidelity gate, however natural
the sentence.
"We could not confirm whether the message was sent" preserves an unknown result;
"The message was not sent" does not. An informative message may need no action.

## Message analysis (an analysis of `mail-message` or `chat-message`)

Read the report, original and comparison source when applicable. Substantive
observations cite the target and answer the actual question. Keep expressed
intent separate from possible implications; do not treat guesses about the
sender's motives or the recipient's reaction as facts. A description need not
invent defects, and absent context must limit conclusions.

The report needs no new greeting, apology, action or reply body. Do not accept
an unsolicited replacement message as an analysis. Original text and context
remain unchanged; the analysis authorizes neither sending nor a system check.

Use [Writing QA](index.md#evidence-anchored-scoring) on the report. A finding
about an added promise quotes both the promise and the supplied sender stance;
recipient displeasure is a possible implication, not an observed reaction.
Accept an accurate bounded analysis without demanding a replacement reply.

For both message branches, use the workflow's criterion evidence, not legacy
inspection or four-pass counts. Humanizer is explicit-request only. Missing
required evidence stays NOT verified and defects go back to the same Writer
session. Do not repair or dispatch a message during acceptance QA.

## Unmapped requests

The known prose families above are served. A deliverable no Writer workflow
serves is written by the Assistant itself and this contract does not gate it;
a request for a served workflow whose operation or family this contract does
not map goes back for a scope/contract decision, not an automatic legacy or
generic pass. Production scripts use `script.md` through its served draft or
analysis-report branch. Never repair, research new facts or publish during
acceptance QA.
