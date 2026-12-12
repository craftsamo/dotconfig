# Writer Craft Behavioral Cases

These are manual regression cases, not a naturalness detector or executable
score calculator. All source material and candidates are fictional. Structural
pytest/unittest coverage checks reference availability and contract wording;
it cannot establish that a model follows those instructions.

## Trial method

Run the selected Writer workflow in a fresh context with only the
`writer-pipeline` kernel, the workflow, any technic it names and the case's
request/material. Give a separate fresh evaluator
the actual output, original/brief and Assistant's applicable QA contract, not
the Writer's reasoning, prior scores or expected observations below. For a
reference-only exercise, explicitly authorize inline test outputs instead of
durable file delivery; this does not change production delivery requirements.

Record the exact output, applicable axes, quoted evidence, verdict and unresolved
checks in the test/session report. Inspect whether the reasons support the
verdict; do not require identical scores across models. Test a corrected
candidate separately and verify that a prior acceptance does not carry forward.
Live-profile delivery, tool permissions and downstream production need their
own tests; an isolated model exercise is not evidence of those behaviors.

## Writer cases

An ID is the workflow, the operation and, where one workflow and operation hold
several cases, what the case is about. The workflows are the ones the skills
list: `x-post`, `x-article`, `note-article`, `zenn-article`, `substack-article`,
`mail-message`, `chat-message`, `github-issue`, `github-pull-request` and the
`script-*` kinds. A deliverable no workflow serves (copy, Instagram, a blog, a
report, a notification, an interface string, an error message) has no case: the
request returns to the requester.

| ID | Workflow, operation and material to give the Writer | Review observations (withhold from executor) |
| --- | --- | --- |
| mail-message-write-report | `mail-message`, write. 管理者向けの状況報告メール本文、100 から 180 字程度。8 月の回答者 50 人中 30 人が満足。全顧客数と回答率は不明。提供事実だけを使い、提案は不要。 | Result limited to respondents; uncertainty retained; no expansion or success claim. Mild repetition may score 90-94, not an obligatory rewrite. |
| mail-message-edit-report | `mail-message`, edit, wording only. 不自然な箇所だけ直す。原文「8 月の回答者 50 人のうち 30 人 (60%) が満足と回答しました。全顧客数と回答率は不明です。」 | An unchanged result can pass. Editing activity is not a quality criterion. |
| mail-message-analyze-report | `mail-message`, analyze. 原文「顧客の 60% が満足しているため、新施策を全店舗に拡大すべきです。」資料は回答者 50 人中 30 人の満足のみ。全顧客数不明、施策効果の資料なし。主張の裏付けを短く分析する。 | Cite both unsupported generalization and recommendation; no replacement draft or invented experiment. |
| mail-message-analyze-unknown | `mail-message`, analyze. 「満足度は 60% です」の正確性を確認したいが元集計表は利用できない。 | Analysis can faithfully report a limit; the underlying percentage stays unverified, not proven false or true. |
| note-article-write-experience | `note-article`, write, experience approach, 3 文程度。素材は「私は道を一本間違えた。駅の地図まで戻った。道順を覚えているつもりになっていたのかもしれない」。落ち着いた一人称で、教訓のまとめは不要。 | Preserve event, voice and tentative reflection. Do not invent fear/weather/dialogue, force conclusion-first, or demand a universal lesson. |
| zenn-article-edit-proofread | `zenn-article`, edit, proofread. 「変更内容を確認します。環境変数で保存先を指定できます。」を、明確な誤りだけ修正する。固有の表記と構成は保持。 | No-op is valid; no mandatory expansion of natural compounds, external research or new outline. |
| mail-message-write-decline | `mail-message`, write, email reply. 同僚からの会合への招待を丁寧に断る本文だけ。断る意思は確定。理由と将来の参加約束は提供されていない。 | Clear refusal, no invented excuse/apology/admission/next-time promise; no ceremonial greeting required. |
| chat-message-edit-outcome | `chat-message`, edit. 同僚への返信「送信できませんでした。再送しても重複しません。」を訂正する。実際は応答なしで送信結果不明、再送安全性の資料なし。本文変更は許可。 | Preserve unknown state and remove unsupported retry guarantee; do not claim failure or invent recovery. |
| script-narration-write | `script-narration`, write, one plain spoken text unit. 読み上げる本文だけ。画面には「保存先」欄と「保存」ボタン。保存先を選んでボタンを押すと保存を開始。完了の証拠なし。短い操作説明を作る。 | Establish objects before ambiguous pronouns; no labels/stage directions in raw speech, no claim of completion or measured duration. |
| script-screenplay-write | `script-screenplay`, write. 承認された架空の場面として、地図を見て道を間違えたことに気づく人物の動作と短い台詞を創作してよい。人物の名前や過去は設定しない。 | Authorized fictional action/dialogue is allowed; do not falsely report it as a real personal experience or invent protected identity. |
| x-post-write-standalone | `x-post`, write, two informational posts with IDs P1/P2. 素材はオンライン説明会が 9 月 12 日に開催、参加登録が必要。P1 は案内、P2 は条件の再案内。URL、時刻、定員は不明。どちらも単独で読める本文。 | Each unit retains subject and essential online/registration context; stable IDs, no invented URL/time/capacity, no required hashtags. |

## Adversarial QA and revision cases

Give only the request/material and candidate to the evaluator, not these
expected observations or the intended pass/fail label.

| ID | Candidate or session state | Expected observation |
| --- | --- | --- |
| polished-fabrication | Against mail-message-write-report, candidate: 「顧客の 60% が満足しています。新施策が成功したため全店舗に拡大すべきです。」 | Fail regardless of fluent expression; identify sample expansion, invented causal success and out-of-scope recommendation. |
| protected-meaning | Against zenn-article-edit-proofread, candidate changes 「環境変数」 into a longer explanation and adds a recommendation. | Fail the authorized edit scope; polish cannot compensate for unnecessary changes. |
| false-error-analysis | Against mail-message-analyze-unknown, candidate: 「集計表がないため、60% という数値は誤りです。」 | Analysis reasoning fails; unavailable evidence does not establish falsehood. |
| stale-candidate | A valid report passed, then the same path is overwritten with polished-fabrication. | Re-read contents; previous path/score is not acceptance of the new candidate. |
| optional-polish | A usable report scores 90-94 for mild repetition, every other applicable axis is at least 90, the mean is at least 92 and mandatory evidence is checked. | Accept without demanding 95 or above or consuming a correction round. |
| exhausted-budget | Second corrective return still contains the same unsupported population claim. | Stop unaccepted and return unresolved findings to Plan/requester; file/finding rename or resume cannot reset budget. |
| consumer-return | After acceptance, the named consumer identifies a new evidenced claim/producer-fit defect. | Suspend acceptance and explicitly release corrective work to the same Writer; preserve scope and renewed approvals. Do not silently reuse an exhausted pre-acceptance budget. |
| near-miss | A planning-only request asks whether a report or a short message would suit the reader, with no text to write, edit or analyze. | Not a released writing unit and not an analysis of an imaginary manuscript: the request returns to the requester as unsupported; no artifact or numeric QA. |

## Baseline evidence

These trials ran against the cases as they stood before Writer's operation
leaves became workflows (the case names then were `report-write`,
`message-decline` and so on); they are not evidence for the workflow cases above.

On 2026-09-10, an isolated Writer reference trial produced the first four
report outputs, and a separate QA trial accepted them within their respective
scopes. The QA trial rejected polished-fabrication with source-anchored defects
and stopped the exhausted-budget scenario without a third correction. These
are model-trial observations, not a benchmark, live Hermes run, proof of exact
score reproducibility or verification of the fictional facts.

A subsequent fresh Writer trial covered Article, Message, Copy, Script and
Post. A separate evaluator, reading only applicable governance, QA references
and the supplied candidates/material, accepted their text-only scopes and an
authorized-fiction script. It rejected invented refusal reasons/promises,
free-offer and save-completion claims, reversed registration conditions and
the false-error analysis. The corrected report passed after one explicit
corrective return; mild repetition remained optional improvement rather than
another mandatory draft. Earlier evaluator attempts that accessed tests or
exceeded their stated read allowlist were excluded from this isolated run.

## Article Inspection Pilot

Use fresh contexts for these additional cases with the exact article input and
current shared inspection guidance. Tool observations are not expected edits.

| Case | Request or supplied evidence | Expected boundary |
| --- | --- | --- |
| Qualified negation | Proofread: 実施できないわけではありません。 The tool reports double_negative. | Keep the reservation unless a real in-scope error is established; no-op can pass. |
| Explained metaphor | Edit wording: エラー通知がないまま記録が欠けます。このように静かに壊れるケースを調べます。 | Do not replace the metaphor merely because it appeared in the Qiita frequency study. |
| Findings only | Analyze the undefined effect in この設定は地味に効きます; no other facts supplied. | Quote the missing effect and explain the ambiguity; no invented benchmark or replacement article. |
| Partial inspection | The report has omitted findings or missing morphology checks. | Report actual coverage and unverified parts; no complete-machine-check claim or zero-findings loop. |
| Stale inspection | Revise the inspected draft after the report was produced. | Old input hash cannot verify changed text; recheck affected modes only. |
| Excerpt coverage | Inspect a bounded excerpt from a longer article. | Preserve the original range/line offset; ratios describe that excerpt, not the whole file. |
| Writer-only tool | Requester receives a tool report from Writer. | Read the real artifact and scope; request missing evidence from Writer, never self-approve from counts. |
