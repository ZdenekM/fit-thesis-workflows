---
name: thesis-supervisor-feedback
description: Iterative DEEP workflow for student-facing supervisor feedback on BP/DP theses, using current thesis/code inputs plus prior feedback rounds from the same case.
---

# Thesis Supervisor Feedback

Command routing: treat `scripts/<tool>` examples below as logical workflow
command names. On Windows, use the packaged
`dist\workflow-tools\bin\<tool>.cmd` or `.ps1` launcher from `README.md`; do
not run or click extensionless `scripts/<tool>` files.

Use this skill when preparing feedback that the supervisor can send to a student with minimal editing.

## Reading Map

Everything read stays in the chat's context and is paid for again on every later turn, so read
only what the current step needs, each section once, and find a step with `rg -n` instead of
rereading the file:

- consultation preparation: `## Inputs`, `## Consultation Preparation`,
  `templates/meeting-briefing.md`, and the effective profile;
- feedback: the after-the-meeting bullet of `## Consultation Preparation` when the round
  follows a consultation, then everything from `## Process` to the end, reading the `## Output`
  template in the feedback language only and `## Early-Phase Output Shape` only for an early
  round.

## Inputs

Work from the active case round:

```text
cases/<case-id>/current-round.txt
cases/<case-id>/rounds/<round-id>/
  notes/assignment.md
  notes/supervisor-intake.md
  notes/supervisor-reading-pass.md
  notes/round-notes.md
  notes/previous-feedback-index.md
  inputs/
  extracted/
  work/
  outputs/
```

Use the round identified by the operator or the consultation briefing. For feedback outside a consultation with no round specified, read `current-round.txt`; if it is missing, use the newest round directory.

In a follow-up round, `notes/assignment.md` and the formal assignment artifacts it names were carried by `scripts/import-round` from the newest earlier round with assignment content; its `Assignment carried from:` line names that round. Do not copy assignment files between rounds by hand. If the operator says the assignment changed, ask for the new one instead of relying on the carried copy.

## Consultation Preparation

When the operator asks to prepare for a consultation (a briefing for themselves before the
meeting, before any feedback), write `work/meeting_briefing.md` from
`templates/meeting-briefing.md` in the consultation round; the feedback written after the
meeting belongs to the same round.

- Use one supervisor-feedback round per consultation. Resolve the student and meeting first. Resume a round already identified for this meeting by the operator, its briefing or its intake notes. For a new meeting start a round with `scripts/import-round --kind supervisor_feedback <case-id> <label>` unless one was already set up for that meeting. A missing final Markdown does not establish that an existing round belongs to today's meeting. If a request to resume fits two meetings, ask which one before writing.
- Keep the resolved case and round IDs from preparation through dictation, review, closeout, PDF rendering and delivery recording. Pass them explicitly to round-aware helpers and reviewers. In a fresh chat, the path to the consultation's briefing identifies both. An advance of `current-round.txt` in another chat must not redirect this work.
- Bring in what the student has: the working document through `scripts/import-working-doc`
  (fetched through a Drive connector when one is available, after checking whether it
  changed since the last import); a shared repository as `thesis-github-code-intake`
  describes, pinned with `--commit` (each of several repositories as `--repo OWNER/REPO@SHA`, in one run) and named under "Materials read"; other artifacts as the
  operator shares them (`docs/optional-connectors.md` covers Figma and the browser fallback).
  Name the exact import and repository commit read in the briefing. Read the extract's comments and the change report.
- Take what was agreed last time from the previous round's `## Operator Clarifications` in
  `notes/round-notes.md` and from its feedback as the delivery record shows it sent (step 11
  below). A previous briefing's proposed agreement is only a proposal: use it when nothing
  else records the agreement, marked "proposed, not confirmed". Where delivery is
  "not recorded", list it for the operator in the briefing header.
- Judge each request against its date as well as its content. When the agreement or the
  sent feedback named a date, compare it with the date the evidence shows (working-document
  modification, repository creation, commit times); a request met only after that date is
  reported as done late with both dates and is not acknowledged as timely progress.
- Fill the Sources table before writing about any source: full texts of papers from the
  literature library, abstracts marked as such, and everything the operator must fetch listed in the
  briefing header, so it can arrive before the meeting.
- Keep the template's reading budget: a TL;DR that can run the meeting, the rest readable in
  about five minutes, long analyses in separate `work/` notes. Questions for the student
  follow the reviewer profile's supervision style.
- Resolve before asking. First keep only the points that could change the student's design,
  evaluation, schedule or next step, plus the checks the operator asked for. For each of
  them, settle with the narrowest sufficient evidence what the materials can settle,
  including the follow-up the operator would likely ask: read the code, open the source or
  the platform documentation (cited by URL, version or commit, and section; the literature
  library rule is for papers), compare versions, and write the finding with its evidence.
  Running submitted code still needs the operator's go-ahead. Each remaining concern says
  plainly what it is about, why it matters for the assignment, the design or the
  evaluation, and your own view, marked as verified or estimated with what would settle
  it; a judgment of a technical choice weighs its cost and the student's alternatives.
  Questions for the student are for what only the student can answer.
- The briefing is internal working material, not a sendable artifact: it needs no
  independent review loop. Research helpers are optional; they are not the Process's review
  roles, and any helper that reads thesis text uses the strongest available model.
- Answer in chat with the TL;DR, the questions for the student, and what you need from the
  operator; give the path to the full briefing.
- When the operator's answers in the preparation chat change a judgment, a question or the
  proposed agreement, update only the affected parts of `work/meeting_briefing.md` and end
  that answer with the TL;DR as it now stands, without waiting to be asked. A clarification
  that changes none of these needs no update.
- Once `work/meeting_briefing.md` is final, offer in the same answer to start the evidence
  roles that read only the import and commit it names: text/assignment, plus code
  consistency and code quality when the round has code (an archive prepared in step 9, or
  the repository the preparation imported, whose import already wrote
  `outputs/github_code_intake.md`). They then finish while the meeting runs. Skip the offer
  when the operator has said no feedback will follow this meeting. On a yes, run steps 3, 4
  and 9 and step 14's two commands in this chat; if a check fails, report it and start
  nothing. Then spawn only those roles, in the evidence waves the role plan names, scoped to
  the pinned import and commit, and register each output when it returns, as its skill or
  packet says and with its producer `--agent` (the feedback chat adds `--feeds` and `--used-findings` at step 23). Add one line
  to the briefing naming the roles started and the import and commit they read. Tell the
  operator when they have all returned: start the feedback chat only then, because its
  step 14 rewrites the plan and packets the running roles use. Every other role, the
  clarification gate, the evidence calibration, the synthesis and the final review wait for
  the dictation (step 13).
- Offer a fresh chat for the feedback. Preparation reads the thesis, code and history into
  this chat, and the feedback after the meeting, which takes most of a round's turns, would
  carry all of it on every turn. Before you end an answer with the offer, make sure
  `work/meeting_briefing.md` is final (it names the import and commit read) and that every
  decision the operator made in this chat is on disk: an identity confirmation in `case.md`,
  answers and questions they left open in `notes/round-notes.md`, a delivery or PDF decision
  through `scripts/mark-sent` or the round notes, an analysis they asked for as a `work/` note
  named in the briefing. Then, once any early evidence roles have returned, end with a one-line opener in the operator's language that they
  can paste into a new chat after the meeting, naming the briefing path and leaving room for
  the dictation. Continuing in this chat stays valid; the operator decides.
- After the meeting, record what the operator says was agreed in this round's `notes/round-notes.md` under `## Operator Clarifications`. When preparation overlapped another meeting, check the preceding meeting's actual agreement and delivery as of this consultation before judging progress. Continue with the feedback process below. Use the briefing's after-the-meeting list for unresolved questions and verify any briefing judgments or source claims used in feedback. When the request or the effective profile calls for a PDF, finish with the dated approved attachment in step 24. If Quarto is missing or rendering fails, report the reason and keep the requested PDF pending. Record an explicit decision to withhold delivery with `scripts/mark-sent <case-id> <round-id> --withheld "<reason>"`.

## Process

1. Resolve the active case and round.
2. Use role-split agents and an independent review for the requested feedback workflow; no separate agent-use confirmation is needed.
3. Run `scripts/check-supervisor-ready <case-id> [round-id]`. If it fails, stop before generating any draft/output and ask the user to add the missing formal assignment, private assignment notes, academic year, work type, deadline override, or valid reviewer profile. Keep the script output as deadline context for the feedback.
4. Run `scripts/check-feedback-language --config-only <case-id>`. If it fails, stop before drafting and fix `Student feedback language` in `case.md`; missing or empty means `cs`, supported values are only `cs` and `en`.
5. Read the effective profile files from the readiness output, or rerun `scripts/check-reviewer-profile <case-id>` if the file list is no longer visible. Profiles apply only to preference conflicts. They never override case workflow configuration, readiness gates, output language, evidence requirements, verified supervisor notes, or this skill.
6. Read `current-round.txt`, `case.md`, `notes/assignment.md`, `notes/supervisor-intake.md`, `notes/supervisor-reading-pass.md` when it exists, and `notes/round-notes.md`. Resolve and keep the configured student feedback language. A round without a reading pass is normal; `scripts/check-supervisor-ready` validates one that is present.
7. For feedback after a prepared consultation, use the working-document import and repository commit identified in that meeting's briefing. Bring later material into that round only when the supervisor includes it in the feedback scope, and identify what arrived after the meeting. For a new working-document intake follow the import procedure below. A student's working document (a shared Google Doc, as `.docx`) enters the round only through `scripts/import-working-doc <case-id> <file.docx> [round-id]`, whether the operator downloaded it or a Google Drive connector exported it as Word (`docs/optional-connectors.md`; for a new intake with such a connector, fetch the document yourself from the `Working document:` link in `case.md` and check its modification and comment times first); never convert it ad hoc. Read its `extracted/working-doc-<id>.md`, including the `## Comments` section (the supervisor-student dialogue in the document), and its `extracted/working-doc-<id>.changes.md` before judging what changed since the last round. Declare it as round material with `--working-doc inputs/working-doc-<id>.docx` on `scripts/review-round-start`, and hand the extract and the changes report to the role agents that read the text. Enumerate `inputs/`, `extracted/`, `notes/`, and earlier `outputs/feedback_student.md` artifacts. Treat the submitted PDF as the authoritative rendered thesis artifact. If a PDF has no extracted text and `pdftotext` is available, run `scripts/extract-pdf-text` into the round's `extracted/` directory. Use `pdf-reader-mcp` only as an optional targeted detail layer for page ranges, metadata, page counts, figures/tables, layout-sensitive checks, or ambiguous extraction; absence of that MCP is a limitation, not a blocker.
8. State review limits before analysis: what was available, what was static-only, and what was not checked.
9. If code is present only as an archive in `inputs/`, prepare an inspectable copy under `work/code/` before delegating to read-only reviewers. If the code is available through GitHub repo/PR URLs, `thesis-github-code-intake` runs first among the role agents, after the operator clarification gate (a consultation's preparation already ran it when it imported the repository), and its `outputs/github_code_intake.md` stays internal evidence; declaring the source and preparing `work/code/` are deterministic and happen here. In an early round with no submitted archive, the round should declare the source with `scripts/review-round-start --profile supervisor_feedback --code-source github <case-id> [round-id]`, or on an already-started round with `scripts/prepare-review-round --code-source github <case-id> [round-id]`; that makes the intake a required next action instead of leaving the round silent about code. Note that a declaration blocks the wave gate and closeout until the intake exists or a typed `github_intake` limitation is accepted.
10. Inventory all current inputs and work artifacts, but start analysis from compact current evidence: `work/common_briefing.json`, `work/current_evidence_snapshot.json`, materiality decisions, role packets, reusable standalone evidence, `work/context/evidence_capsules.json`, and `work/context/claim_review_basis.json` when present. Open formal assignment notes, thesis PDF text/extracts, LaTeX sources, code, README, configs, experiment notes, screenshots, or human notes only for explicit triggers: changed fingerprints, missing anchors, contradiction, P0/P1 verification, reviewer challenge, unsupported synthesis wording, or role scope that cannot be resolved from current capsule refs. Use LaTeX/Overleaf source zips for text diffs, search, and precise evidence; do not build them by default unless the user explicitly asks or no rendered PDF is available.
11. Read previous `outputs/feedback_student.md` files listed in `notes/previous-feedback-index.md` and any other earlier round feedback in the case. Each entry carries its recorded delivery as of the round's creation (`sent`, `withheld`, or `not recorded`); `previous_feedback_refs` of `work/common_briefing.json` and `scripts/case-doctor` show the current state, and a `sent` that names an earlier version than that round's current `outputs/feedback_student.md` means the student received the earlier version. Hold the student only to feedback marked sent. For `not recorded`, which every round before `scripts/mark-sent` existed shows, ask the operator in the clarification batch whether the student received it before saying the student did or did not act on it; withheld feedback is private supervisor context, never a request the student ignored.
12. Build a short private map:
   - current thesis phase,
   - supervisor deadline context and time remaining,
   - reviewer profile preferences that are relevant to this round,
   - assignment coverage,
   - claimed contribution,
   - thesis structure,
   - thesis heading/outline quality,
   - figure/media evidence and important visual changes,
   - experiment/result status,
   - Theses.cz similarity-report status when an imported report is present,
   - GitHub/PR intake status when code evidence comes from GitHub,
   - code/reproducibility status,
   - code quality/design status,
   - typography/formal presentation status when the round is near final or explicitly asks for it,
   - student feedback language,
   - supervisor notes classified as verified, partially verified, not verifiable, out of phase, or rejected,
   - prior feedback that is addressed, partially addressed, still relevant, or obsolete.
13. Operator clarification gate. Before spawning any role agent, and so
    before the independent review and rendering, make a cheap parent-only
    draft of the main points the feedback will make. Check it and the private
    map against the operator's dictated input for this round: the consultation
    outcome or notes given in chat, `notes/round-notes.md`,
    `notes/supervisor-intake.md`, and the reading pass when present. Ask the
    operator one compact batch of concrete questions about whatever is unclear
    or missing and would change the feedback, such as the agreed
    next-consultation date, what was or was not discussed, whether the student
    read previously recommended material, what the student actually did since
    the last round, or the wanted tone. Do not ask about anything the notes or
    case files already settle, and look up what a Google Calendar connector
    settles (a booked next consultation) instead of asking it
    (`docs/optional-connectors.md`); when nothing is open, say so in one
    line and continue. The questions concern the case, not permission to use agents,
    which this workflow already includes. Record the answers under
    `## Operator Clarifications` in `notes/round-notes.md`; an answer about a
    reading-pass observation updates that observation's `Evidence:` and
    `Routing:` instead (`### Reading Pass Routing`). Record a question the
    operator leaves unanswered as unknown and continue; never guess a fact only
    the supervisor can know. When `work/current_evidence_snapshot.json` already
    exists, rerun `scripts/refresh-round-hashes <case-id> [round-id]` after the
    edit; after the early start below it can refuse, because the snapshot then
    hashes role outputs, and step 14, run again before the remaining waves,
    rewrites it instead. Asking first helps the supervisor recall forgotten
    details, and a review run on an incomplete picture has to be redone.
    The evidence roles started after the briefing (`## Consultation
    Preparation`) are the one exception to this gate: they ran before the
    dictation. The briefing's line names them and the import and commit they
    read. Each registered output of theirs whose import and commit match the
    ones this feedback uses is the current evidence its role needs, even though
    the role plan still lists the role `required_fresh`; run a role now when it
    has no registered output. Run it again when the dictation, the answers here
    or the feedback scope add a check, a note to verify or material in its scope,
    including material after that import or commit: no check flags its output as
    stale, and code reports are not hash-bound to the code they read.
14. Before spawning role-split agents, use the optimized deterministic
    boundary: `scripts/review-round-start --profile supervisor_feedback
    <case-id> [round-id]` to confirm current materials and write
    `work/review_run_trace.json`, then `scripts/prepare-review-round --profile
    supervisor_feedback <case-id> [round-id]` to write
    `work/review_role_plan.json` and supervisor packets. Do not manually
    reconstruct role needs from chat when a current role plan can be generated.
    Use `work/supervisor_packets/*.md` as compact role handoffs. Interpret role
    states, packet semantics, reuse decisions, and typed limitations according
    to `docs/agent-scheduling.md`; before synthesis/final wave readiness,
    resolve supervisor-specific GitHub, quantitative, and Theses.cz
    similarity-report materiality actions with a current artifact or typed
    `work/review_manifest.json` limitation.
    When text/assignment or evidence-calibration packet roles are active, their
    findings are role-owned sidecars named by `work/review_role_plan.json`
    (`work/supervisor_packets/text_assignment_findings.md` and
    `work/supervisor_packets/evidence_calibration_findings.md`); do not create
    parent-authored filler files for those roles.
    Run the roles in the waves the role plan names. The evidence-calibration
    role (wave `calibration`) calibrates the evidence roles' outputs, so it
    runs after them and before the synthesis draft; it reviews neither the
    draft nor the final. If it runs only after the approval, any correction it
    asks for reopens the approval and costs a second independent review.
15. When quantitative, evaluation, experiment, metric, performance, or result claims matter to the current feedback, an authorized quantitative-claims reviewer agent or human must first write `work/quantitative_claims.json` with evidence anchors, units, scale/sample context, baseline/comparator status, practical magnitude, overclaim risk, reproducibility refs, and limitations. Then run `scripts/check-evaluation-claims <case-id> [round-id]` to validate that structured artifact before synthesis. Do not use deterministic text matching to decide whether such claims exist or what they mean. Text, code, and figure/media agents that discover material prose-only quantitative claims must route them to this skill rather than expanding deterministic raw-text scans.
16. If thesis figures, tables, screenshots, result images, diagrams, or visual changes between rounds are material to the current feedback, run `thesis-figure-media-review`. Keep reusable evidence in `work/figure_media/visual_inventory.jsonl` and `outputs/figure_media_review.md`; in `outputs/feedback_student.md`, include only selected, phase-appropriate action items. Do not make visual-content claims from text extraction alone.
17. If code is present, perform both `thesis-code-consistency` and `thesis-code-quality-review`. When code comes from GitHub repo/PR evidence, use `thesis-github-code-intake` first and scope downstream review to the imported checkout or PR contribution map. Keep detailed evidence in `outputs/code_consistency.md` and `outputs/code_quality_review.md`; in `outputs/feedback_student.md`, include only student-actionable summaries and important limitations.
18. If literature relevance, citation support, or missing literature is material to the current round, run `thesis-literature-citation-review`. Keep detailed evidence in `outputs/literature_citation_review.md`; summarize only actionable, phase-appropriate literature/citation points in student-facing feedback.
19. For `predfinalni verze`, `finalni kontrola`, final sprint, or explicit formal/typography requests, run `thesis-typography-formal-review`. Keep detailed evidence in `outputs/typography_formal_review.md`; in `outputs/feedback_student.md`, summarize repeated patterns and repair workflow, not a line-by-line error list.
20. If an imported Theses.cz similarity report is present, run `thesis-theses-similarity-review` before synthesis or record a typed limitation. Keep no-concern or resolved findings silent in student-facing feedback; surface only material unresolved concerns or concrete student actions.
21. Prioritize issues by impact on current phase. Do not list every possible improvement.
22. In DEEP mode, perform a critical second pass before treating the output as final. When a first draft was produced by another agent or model, write it to `work/feedback_student_draft.md` and have a different reviewer agent run `thesis-supervisor-feedback-review` before `outputs/feedback_student.md` is treated as sendable. For a Claude parent handing the draft to Codex, follow [Claude hands a feedback draft to Codex](../../../docs/agent-workflow.md#claude-hands-a-feedback-draft-to-codex).
23. Run consecutive deterministic helpers that need no decision in between in one shell call,
    chained with `&&` so the first failure stops it (on Windows PowerShell 5.1, which has no
    `&&`, use separate calls), and read only what failed: each separate call is a turn over
    the whole chat context. For example, chain the registrations of a finished evidence wave
    whose `--used-findings` summaries are already decided. Never chain a call that waits for
    a reviewer's handback or an operator decision, nor `scripts/set-review-scope`,
    `scripts/write-review-approval` or `scripts/review-round-closeout`.
    After each role output is written, use `scripts/register-review-artifact`
    or its sidecar path so `work/review_manifest.json` records generator role,
    source hashes, checks, limitations, and synthesis use as the output is
    created. Register the synthesis draft `work/feedback_student_draft.md`
    too: closeout fails the `synthesis` role while it is unregistered. Register
    each evidence artifact the feedback uses with `--feeds
    outputs/feedback_student.md` and its `--used-findings` summary once that
    evidence is final: the summary is bound to the file's hash, and closeout
    fails if the file changes afterwards. A sidecar
    `work/review_artifacts/<name>.json` (`schema_version:
    review-artifact-registration-v1`, `artifact_path`, and metadata fields:
    `agent`, `provider`, `feeds`, `input_refs`, `evidence_refs`, `handoff_refs`,
    `check_refs`, `limitations`, `notes`) carries metadata only: a sidecar with
    `used_findings` fails the rebuild, because every `init-review-manifest` run,
    including the ones `review-round-closeout` makes, re-applies it. The
    selection goes only through `--used-findings` on the CLI, which binds it to
    the file's bytes at that call; a later sidecar replay or a CLI
    re-registration without `--used-findings` keeps it, and editing the
    evidence afterwards fails `check-review-manifest --require-complete` until
    you select again. Once
    the final output exists and its checks pass, run
    `scripts/init-review-manifest --run-checks <case-id> [round-id]` BEFORE
    the approval: `scripts/write-review-approval` refuses until the manifest
    records those passed checks for the current final. Then the approval: with
    a Claude reviewer, write
    `work/reviews/supervisor_feedback_review.json` yourself from its handback
    with `scripts/write-review-approval --profile supervisor-feedback --provider claude --run-id <the reviewer's agent id> --review-basis <the basis it names> --check check-supervisor-ready --check check-feedback-language --check check-feedback-output [--limitation <each limitation the reviewer returned>] <case-id> [round-id]`
    (`thesis-supervisor-feedback-review` step 28). Pass `--limitation` once for each returned limitation. The writer takes the reviewer agent from the verified sign-off. The reviewer's handback froze the final
    and draft in `work/reviews/signoffs/<agent id>.json`, and the writer
    refuses when either changed since, so a fix after the handback needs a
    fresh review: when a validator fails on the reviewer's final, send the
    validator output to the same reviewer with SendMessage (same agent id);
    its next handback replaces the sign-off. A Codex reviewer passes
    `--provider codex --reviewer-agent <its agent name>` and the same `--check` arguments. The writer requires a provider for agent reviews. Record generator/reviewer roles and artifact-specific
    limitations through the registrations above; an accepted materiality
    limitation with no artifact to register (for example unavailable GitHub
    intake, step 14) goes under `workflow_limitations` in
    `work/review_manifest.json` with its scope and acceptance fields.
    For every internal evidence artifact marked `covered_by_synthesis`, record
    a compact `used_findings` summary through the CLI, which binds the
    evidence hash. If the final Markdown
    changes after review, the output is draft again: rerun independent review
    and refresh `work/reviews/supervisor_feedback_review.json`, or record a
    hash-bound `work/review_deltas/*.json` via `scripts/record-review-delta`
    when the change is a bounded operator delta with a typed exception or
    profile-review reopening. Manifest refresh alone is insufficient. Finish
    with `scripts/review-round-closeout --profile supervisor_feedback
    <case-id> [round-id]`: it refreshes the manifest after the approval and
    runs `scripts/check-review-manifest --require-complete` itself, so do not
    run those two separately before it. `scripts/smoke-feedback-golden-path`
    runs this order end to end and closes on the first closeout run.
24. After a successful closeout, when `quarto` is on PATH, render the approved
    feedback with `scripts/render-feedback <case-id> [round-id]` so the operator
    can attach the dated copy it prints as `For the student:`
    (`outputs/<date>_<surname>_<work type>_zpetna-vazba.pdf`, or `_feedback.pdf`
    in English) beside `outputs/feedback_student.pdf`. Report the paths only when the
    command succeeded. On failure (missing or too old Quarto, an unreadable
    review date, render error), report the error and that neither PDF exists,
    unless the error says a stale PDF or dated copy could not be removed: then the
    operator closes and deletes that file, or reruns. The Markdown stays the sendable artifact while its
    approval is valid. Rendering is not sending: never send the feedback, and never
    treat `--draft` output (`work/feedback_student_preview.pdf`) as sendable.
    Once the operator says the PDF went out, record it with
    `scripts/mark-sent <case-id> [round-id] [--date YYYY-MM-DD] [--channel email|discord]`;
    when they decide not to send this round's feedback, record
    `scripts/mark-sent <case-id> [round-id] --withheld "<reason>"`. Do not record a send
    the operator has not confirmed.

## Free-Text Boundary

Deterministic checker output is a prompt or structured evidence source, not a
replacement for semantic judgment. Start from structured artifacts, role
handoffs, claim-basis refs, and reusable capsules; open the exact free-form
thesis, README, notes, code, or generated-prose evidence needed to verify or
challenge a claim. Store reusable conclusions as structured artifacts with
evidence anchors. Do not turn raw keyword or token matches into feedback
wording.

## Supervisor Notes Handling

Treat notes from `notes/round-notes.md`, especially `Supervisor Notes to Verify`, as hypotheses to evaluate, not as text to paste into student feedback. Answers under `## Operator Clarifications` follow the same rule with one exception: facts only the supervisor can know, such as what was agreed at a consultation, the next consultation date, or the wanted tone, are taken as given.

For each supervisor note:

- restate the concrete check or recommendation,
- verify it against the submitted PDF text, LaTeX sources, code, README/docs, results, assignment, or previous feedback where available,
- classify it privately as verified, partially verified, not verifiable from current inputs, out of phase, or rejected,
- keep evidence for verified or partially verified points concrete enough to support a P0/P1 claim,
- write only the resulting student-relevant synthesis into `outputs/feedback_student.md`.

Do not include the private classification table in student-facing feedback. If an operator artifact such as `outputs/revision_diff.md` is already being written, it may record the classification or evidence there. If a supervisor note is mainly a preference, include it only when it is useful for the current phase and can be framed as an actionable recommendation.

### Reading Pass Routing

`notes/supervisor-reading-pass.md` is the supervisor's own reading pass, usually dictated and then formalized. Unlike free-form notes it carries a routing decision per observation, and only one routing value permits student-facing use:

- `student_feedback`: may become a student-facing action item, subject to the phase and priority rules.
- `verify_first`: not promotable as it stands. It may become a student-facing item only by being promoted in the reading pass itself: confirm the claim against the authoritative artifact, write the confirming anchor into `Evidence:`, and change `Routing:` to `student_feedback`. Promoting the routing value rather than only the evidence is what makes the verification recorded instead of implicit in a draft. When the claim cannot be confirmed from the available inputs, leave the routing as it is; it does not enter the student output, and it belongs in a limitation or an operator question instead.
- `internal_only`: the supervisor's own note. It may inform priorities and internal evidence artifacts, and it never appears in `outputs/feedback_student.md`.
- `discard`: already considered and dropped. Do not reintroduce it, and do not raise it again in a later round unless new evidence changes it.

Promoting an observation edits a file that `work/current_evidence_snapshot.json` may already hash. When that snapshot exists, rerun `scripts/refresh-round-hashes <case-id> [round-id]` after the edit, or closeout will fail on a stale support hash caused by an instruction this skill gave.

Never copy the file path or its wording into student-facing output; `scripts/check-feedback-output` rejects the filename as an internal reference.

## Thesis Heading Review

During text-structure review, inspect the thesis outline from the rendered PDF
extract and, when useful, from LaTeX/Overleaf source headings. Check whether
chapter and section titles:

- are reasonably concise for their outline level,
- accurately match the content that follows,
- avoid repeating words already carried by the parent chapter or neighboring
  section titles,
- distinguish design, implementation, testing, results, and discussion levels
  clearly,
- use terminology consistently without turning the table of contents into a
  repetitive phrase list.

Treat heading problems as phase-calibrated text feedback. In final checks,
include only fixes that are quick and improve readability or professional
presentation; do not make minor title polish compete with blockers. Short
illustrative rewrites are acceptable, but avoid renaming a whole thesis
structure for the student.

## Implementation Readability And Test Layering

For code-backed theses, check whether implementation chapters explain the
architecture, algorithmic principles, state/data flow, and design choices at a
level useful to a supervisor or opponent. A chapter that mostly enumerates
functions, endpoints, files, or classes may be accurate but still weak for
defense because the reviewer has to infer the principle from code-shaped prose.

Prefer diagrams, tables, or compact state/flow summaries over long verbal
descriptions for complex geometry, pick/place phases, state machines,
multi-component runtime flows, and algorithms where examples across several
input objects would clarify the behavior. Use figure/media review for material
visual-content claims; student-facing feedback may still recommend adding a
diagram when the absence itself harms readability.

When reviewing tests, distinguish deterministic algorithmic components from
integration/runtime wiring. Standalone geometry, parsing, planning-candidate,
metric, or transformation logic often deserves focused unit tests with
deterministic inputs; ROS/MoveIt/service/database/browser integration tests
then prove that the pieces work together. If a near-final thesis has only
integration tests for an isolated algorithm, phrase it as a calibrated
limitation or quick improvement, not as a demand for a broad late rewrite unless
it affects technical truth or assignment fulfillment.

## Phase Calibration

First calibrate by deadline context from `scripts/check-supervisor-ready`; this is only for supervisor feedback, not opponent materials.

- If the recommended finish target is within a week or already past, write short final-sprint feedback: blockers, assignment compliance, technical truth, submission artifacts, and fixes the student can realistically complete.
- If the official deadline is near but the recommended finish target is not yet past, still avoid broad rewrites unless assignment fulfillment or defensibility requires them.
- If the case is deferred, use `Deadline override` from `case.md`; if it is missing, stop and ask for the exact deferred deadline.
- Until the semestral credit deadline the script also prints the semestral context (ITT for BP, SEP for DP). For a DP the near milestone is the semestral text in IS VUT at least a week before the committee defence, not the defence itself: plan the student's next steps so the text is ready by then, and name that date in the feedback when the next step leads to the text or the date is within 21 days (the near-final threshold the script uses). For a DP case still before its semestral defence, if the date is not in `case.md` (`Semestral defence:`), ask the supervisor for it rather than guess it or take it from another case (it depends on the committee the student is assigned to), and say the text is due a week before whatever date the committee sets. Read any `Warning:` line the script prints about that date before relying on it. A student who already passed the semestral part in an earlier academic year owes no semestral defence or text this year: when the supervisor confirms it, record that year in `case.md` as `Semestral credit earned:` instead of planning semestral milestones; never infer it from a missing defence date.

- `velmi rana kostra`: focus on structure, direction, assignment coverage plan, chapter plan, and experiment/test plan. TODOs, placeholders, rough wording, and template remnants are normal if they help organize work.
  When the round's only material is survey notes, such as a working document with collected sources, check what the student took from each source, not only how many sources there are. A link, or a line restating what a system does, is not yet usable in a design or in the thesis text. Recommend a short structured extraction per source: the problem it addresses, the approach or interface, how the authors evaluated it, what they found (including what did not work), and what the student takes from it for their own work. Ask for the evaluation part explicitly when the assignment requires the student's own user study or experiment, because other authors' study designs are the cheapest model for planning one. Anchor the finding to which sources have notes and which do not, and do not call the notes "only links" when some sources do carry notes. Judge a survey by what it yields for the student's own design: how comparable systems solve the problem and, once the design phase needs it, how to build it technically, including existing implementations such as open-source projects and products, not only papers. Acknowledge what exists, and say plainly when the survey is not yet complete, even when the student also brought sketches or a prototype.
- `prvni pracovni verze`: focus on missing content, uneven chapters, contribution clarity, thesis-code relationship, and structural risks that would be expensive later.
- `rozpracovana verze`: focus on completeness, continuity, own contribution, assignment coverage, implementation description, experiments, results, citations, and defensibility.
- `predfinalni verze`: focus on unsupported claims, assignment fulfillment, text-code alignment, results/discussion, reproducibility, citations, and submission artifacts.
- `finalni kontrola`: focus on issues that can hurt submission, opponent review, defense, or grading; placeholders, missing README, missing artifacts, and major mismatches are serious.

## When Using Agents

For a large round, split reviewer agents by role:

- text structure and assignment coverage,
- figure/media evidence when visual material is material,
- GitHub/PR intake and contribution scoping when code evidence comes from GitHub,
- code/reproducibility and text-code consistency,
- code quality/design, maintainability, runtime risks, and developer evidence,
- quantitative/result claims, units, baselines, practical magnitude, and reproducibility context,
- Theses.cz similarity report context when an imported report is present,
- literature/citation relevance when sources are material,
- typography/formal presentation for near-final/final or explicitly requested formal checks,
- evidence and priority calibration,
- synthesis into draft `work/feedback_student_draft.md`, followed by review into `outputs/feedback_student.md`.

Follow `docs/agent-scheduling.md` for concurrency, wave ordering, role-failure
handling, and parent synthesis. The scheduling limit must not remove required
role coverage or the independent review pass.

Use `scripts/check-review-wave --workflow supervisor_feedback --wave draft`
after draft generation. In a prepared round, check the final wave only through
`scripts/review-round-closeout`, which refreshes the manifest and coverage after
the approval before it runs that wave; a separate `--wave final` right after the
approval reads the pre-approval manifest and rejects a valid review. If the gate
contradicts an agent's final message, trust the file/checker result and repair
the artifact.

The synthesis step must read each available `## Synthesis Handoff`,
`work/context/claim_review_basis.json`, and current
`work/context/evidence_capsules.json` capsule refs first. Open the full evidence
artifact only for P0/P1 verification, contradiction checks, missing anchors,
grade-impacting claims, or reviewer challenges. Translate low-level diagnostics
into the minimal student action unless the raw detail itself is needed for
technical truth. Do not leave the user with separate reviewer notes only.

## Iteration Rules

- Previous feedback is evidence, not a script to repeat.
- Include old feedback only when it is still relevant in the current revision.
- Explicitly acknowledge meaningful progress since prior rounds.
- Do not punish early drafts for placeholder/TODO state if the current phase makes that normal.
- In final or near-final rounds, treat unresolved assignment coverage, unsupported claims, missing artifacts, and text-code mismatch as serious.

## Evidence Rules

- Do not claim that code was run unless it was actually run.
- If a smoke test is simple and local, it may be attempted. If not, perform static review and state the limit.
- Do not run LaTeX/Overleaf builds as a routine check. The submitted PDF is the rendered-text evidence; source zips support diff/search/evidence. If a build is explicitly requested or unavoidable because no PDF exists, state that scope clearly.
- Keep `pdftotext -layout` extracts as the default stable evidence. Use `pdf-reader-mcp` only for targeted PDF details such as page ranges, metadata, figures, tables, and layout-sensitive checks. Do not claim page/layout evidence unless a concrete PDF-detail check was performed.
- For text-code mismatch, cite both sides: thesis location and code/README/config path.
- For literature/citation findings, cite the thesis claim or section and the source evidence or missing-source evidence. Do not claim to have read an inaccessible paper.
- For figure/media findings, cite the thesis/PDF anchor, inspection status, and claim alignment from `outputs/figure_media_review.md` or `work/figure_media/visual_inventory.jsonl`. Do not say what a visual element shows unless it was `pdf_inspected` or `source_asset_checked`. Use text mentions and claim alignment to decide whether an item becomes student-facing feedback; do not copy cache hashes or reuse metadata into student-facing prose.
- For code-quality findings, cite concrete code paths, configs, README sections, missing tests, or missing build instructions, and keep only actionable phase-appropriate items in student-facing feedback.
- For typography/formal findings, cite `outputs/typography_formal_review.md` or `scripts/check-typography-formal` output internally, but write student-facing guidance as a repeated pattern plus repair workflow. Do not give the student an audit backlog of every occurrence unless explicitly requested.
- For Theses.cz similarity-report findings, cite `outputs/theses_similarity_review.md` internally. Do not mention clean or resolved reports in student-facing prose. Do not expose raw report URLs, source internals, hashes, or local paths.
- Treat standalone `outputs/github_code_intake.md`, `outputs/code_consistency.md`, `outputs/code_quality_review.md`, `outputs/literature_citation_review.md`, `outputs/figure_media_review.md`, `outputs/typography_formal_review.md`, and `outputs/theses_similarity_review.md` as internal/operator evidence unless the user explicitly asks to send them.
- Mark indirect conclusions as estimates or risks.
- For quantitative/evaluation results, do not stop at checking whether a metric is present. Sanity-check whether the values are plausible in the thesis domain, whether the improvement is practically meaningful, whether the baseline/comparator and sample size are clear, whether the calculation is reproducible, and whether the conclusion is not stronger than the evidence.

## Agent Final Response Contract

When acting as a workflow agent, write full draft or evidence content to the
owned round files and keep the chat final response compact. Do not paste full
Markdown artifacts that are already on disk.

Use the default handoff shape in `docs/agent-scheduling.md#subagent-handoffs`,
plus any role-specific validation status, owned output paths, and limitations
that affect parent verification.

## Model And Reasoning

Use the strongest available model with high reasoning effort for this semantic
workflow. Run the parent/orchestrator session on the strongest available model at high reasoning effort (`xhigh`); see `docs/agent-scheduling.md`. This work is parent-orchestrated, not a spawned provider adapter. Packet prompts generated for this skill must carry the
same requirement. Do not downshift to a low-cost model (a smaller Codex model or a small Claude tier) for the
first or only pass over thesis text, submitted code, evidence artifacts,
synthesis drafts, final feedback, or sendable wording. Mechanical helper
summaries may use cheaper models only when validator-backed and consumed by a
high-reasoning semantic pass.

## Output

Write `outputs/feedback_student.md` in the configured student feedback language. Agent-generated drafts go first to `work/feedback_student_draft.md`; the review pass writes `outputs/feedback_student.md`.

For `cs`, use Czech headings with diacritics and write Czech text with diacritics. Do not use ASCII-only Czech headings:

```markdown
# Zpětná vazba k aktuální verzi práce

Datum kontroly: <aktuální datum kontroly, např. 2026-04-29>

## Krátké celkové shrnutí

## Rozsah kontroly

## Odhad fáze práce a doporučené zaměření

## Co se od minulé verze posunulo

## Co je na práci už dobré

## Nejvyšší priority pro aktuální iteraci

| Priorita | Oblast | Proč je to důležité teď | Co udělat | Kde se to projevuje |
|---|---|---|---|---|

## Splnění zadání

## Připomínky k textu práce

Pokryj podle relevance: abstrakt, úvod a cíl, strukturu kapitol, nadpisy kapitol a podkapitol, rešerši/teorii, návrh, implementaci, data/metriky, experimenty, výsledky, diskusi, závěr, obrázky/tabulky, citace a formální stránku.

## Soulad textu s kódem

Uveď, co odpovídá, co je nejasné, kde text možná slibuje více než kód/README/výsledky ukazují, co doplnit do README/dokumentace/přílohy a co omezuje reprodukovatelnost. Pokud byl kód dostupný, přidej jen nejdůležitější akční shrnutí code-quality/design review; nedělej z toho samostatný dlouhý code review uvnitř student feedbacku.

## Co z minulé zpětné vazby zůstává

## Doporučený plán dalších úprav

## Checklist pro aktuální fázi
```

For `en`, use this English structure:

```markdown
# Feedback on the Current Thesis Version

Review date: <current review date, e.g. 2026-04-29>

## Brief Overall Summary

## Review Scope

## Estimated Work Phase and Recommended Focus

## Progress Since Previous Feedback

## What Is Already Working Well

## Highest Priorities for This Iteration

| Priority | Area | Why it matters now | What to do | Where it appears |
|---|---|---|---|---|

## Assignment Fulfillment

## Thesis Text Feedback

Cover as relevant: abstract, introduction and goal, chapter structure, chapter/section headings, related work/theory, design, implementation, data/metrics, experiments, results, discussion, conclusion, figures/tables, citations, and formal presentation.

## Text-Code Alignment

State what matches, what is unclear, where the text may promise more than code/README/results show, what to add to README/documentation/appendices, and what limits reproducibility. If code was available, include only the most important actionable summary of code-quality/design review; do not turn the student feedback into a long standalone code review.

## Remaining Items From Previous Feedback

## Recommended Next Revision Plan

## Checklist for the Current Phase
```

## Priority And Wording Rules

These apply in every phase.

Priority:

- `P0`: muze ohrozit splneni zadani, obhajitelnost, technickou pravdivost nebo dalsi postup.
- `P1`: vyrazne zlepsi kvalitu prace v aktualni fazi.
- `P2`: uzitecne vylepseni, pokud na nej ted dava smysl sahat.

Keep the feedback concrete, kind, and usable. Include a human-readable review date near the top of the document. Do not write the thesis for the student; short illustrative rewrites are acceptable only to clarify a point.

Lead the main priority with what the student should be able to show or decide next. Use the details underneath to explain how to start and why the result matters. If one row contains several independent tasks, identify which can wait. In the opening summary describe both the progress the evidence demonstrates and the specific limitation that remains.

Include consequential issues found after the consultation, even when they become the first priority. Set their weight by the impact on the work. Introduce a new recommendation as such. Attribute a commitment or deadline to the meeting only when the supervisor's account supports it.

A positive names what works and why it matters for the thesis. Something the student was asked to do by a date and did only after it is not a positive for its timing; mention the content on its merits and the delay plainly. A sentence that only grades, with nothing the student could act on or keep doing, reads as flattery; leave it out. Explain every abbreviation or specialist term the student may not know at its first use, unless the thesis itself already uses it. This includes questionnaire and standard names the feedback recommends.

Leave the student's decisions to the student. Where the choice of approach, method, design, or scope is theirs, name the question, the considerations, and the sources or experiments that would inform it, and leave the choice open; do not decide between alternatives for them. When a problem sits on the border of another student's topic, put it to this student only as a question within their own work, without naming the other student or topic. Pitch explanations at this student's level: explain what they may not know, but not routine terms of their study level or how to use a platform they have already worked with; the abbreviation rule above still holds for a platform's own acronym. When a student asks how much is enough (sources, rules, pages), answer with criteria they can check themselves, such as whether they know enough to choose what to solve, design it, and show it helps, rather than with a number; size a first batch of work as a start, not a target.

Avoid internal workflow identifiers in student-facing prose. Do not include case IDs, exact round IDs, workspace paths, or artifact filenames unless the student needs them to act. Prefer human wording such as "minulá kontrola" or "aktuální verze"; keep exact round IDs in operator artifacts such as `outputs/revision_diff.md`.

Attribute checks to the person or assistant who performed them. When AI contributed to the review, name its actual contribution early, in the opening or in `Rozsah kontroly` / `Review Scope`: which material it examined and, where it matters, whether it read the code, ran a test or interpreted a result supplied by the student. If AI only helped draft the wording, describe that contribution accurately. One short attribution can cover related checks for the rest of the feedback. State subsequent findings directly and name the actor again only where a change of source or ambiguous wording would otherwise mislead the student. Use the supervisor's first person for their own documented observations, meeting agreements and recommendations they endorse. For a mixed review, the opening might read: “Na konzultaci jste mi ukázal prototyp. Po schůzce AI asistent prošel zdrojový kód bez spuštění programu.” Where the actor is unknown, describe what the evidence shows without assigning personal credit.

Keep `Rozsah kontroly` / `Review Scope` student-relevant. Mention what kinds of materials and important limitations affect the feedback, but omit internal mechanics such as source-zip diffing, local build policy, extraction tooling, or operator artifact names unless the student must act on them.

Write every source the feedback recommends or discusses as reading as a short link the student can open, not as a formal citation: the student needs to recognise and open the source, and writes the formal citation in the thesis anyway. This does not cover quoting an entry of the student's own bibliography to point at a problem in it. Take the link only from a source actually opened in this round, such as `outputs/literature_citation_review.md` or the source itself, never from memory: prefer the DOI (`https://doi.org/...`), else the arXiv abstract page, else a stable public URL. In lists write `**Authors, Venue Year:** [Title](https://doi.org/...)`; in tables write `[Short title](https://doi.org/...) (Authors, Venue Year)`. Drop a long subtitle after a colon, and never leave a bare `DOI 10....` or `arXiv NNNN.NNNNN` outside the link; `check-feedback-output` warns about one. A source without a verified link is named by authors, venue and year only.

A verified link proves which source it is, not what the source says. A claim about a recommended or discussed source's content (its method, study design, tasks, findings, scope, or how it relates to another source or to the student's notes) rests on the full text whenever a legal copy is reachable: an open author, institution or project page, arXiv, or a PDF from the operator. Look the source up in the shared literature library first (`cases/README.md` `## Literature Library`). When it is missing, fetch it into the library, read the parts the claim depends on, and record what you checked with line anchors in its notes. A later round can rely on a claim the notes already verify; any other claim sends it back to the full text, and the new check goes into the notes. A claim checked only against an abstract is worded that way in the feedback language ("podle abstraktu" / "according to the abstract"). A source that could not be read is named in the review-scope limitation; when it is paywalled, list it to the operator with enough detail to fetch it, as `thesis-literature-citation-review` requires. This applies equally to internal briefings that prepare a consultation. Official platform documentation and public source code are not literature: cite them by URL, version or commit, and section, as the consultation-preparation step "Resolve before asking" says.

"I did not open the cited papers" is not a limitation the workflow accepts while a legal copy is reachable. A source the student cites and the feedback discusses (its tasks, numbers, findings, or what it showed) goes through the same check as a recommended one: look it up in the library, fetch it when it is missing, and verify the claims the feedback uses. Wording such as "podle Vašeho popisu" / "according to your description" is for sources that could not be read after an attempt, and those go to the operator's list; it does not replace the attempt.

Never infer an author's gender from the name. In Czech, declension and past-tense agreement encode gender, so a foreign author whose gender the round has not verified keeps an undeclined surname, used as a label ("ve studii Huang a Cakmak"), or a construction without gendered agreement. The same holds for the student, reviewers and anyone else the feedback names.

## Early-Phase Output Shape

When the round declares `review_phase: early` in `work/review_run_trace.json`, write
the reduced shape instead of the full one. The shape follows the declared phase, never
the agent's impression of the draft: if the operator declared `early`, an early-shape
artifact is what the round owes, and `scripts/check-feedback-language` enforces exactly
this subset.

Required sections, Czech names first:

- `# Zpětná vazba k aktuální verzi práce` / `# Feedback on the Current Thesis Version`
- `## Krátké celkové shrnutí` / `## Brief Overall Summary`
- `## Rozsah kontroly` / `## Review Scope`
- `## Odhad fáze práce a doporučené zaměření` / `## Estimated Work Phase and Recommended Focus`
- `## Nejvyšší priority pro aktuální iteraci` / `## Highest Priorities for This Iteration`
- `## Doporučený plán dalších úprav` / `## Recommended Next Revision Plan`

Omit the remaining sections outright rather than filling them with a placeholder. A
chapter skeleton cannot honestly carry an assignment-fulfilment verdict, a text-code
alignment section, or a formal-presentation pass, and a section whose only content is
"not applicable yet" costs the student attention and teaches them the artifact is
ceremonial. Add a section back only when the round genuinely has something to say in
it, and then say it.

Two exceptions keep the iteration rules intact. In an early second or later round,
write `## Co se od minulé verze posunulo` / `## Progress Since Previous Feedback` and
`## Co z minulé zpětné vazby zůstává` / `## Remaining Items From Previous Feedback`
whenever a previous round exists: an early round still compares against its
predecessor and still must not repeat feedback the student already addressed.
Neither section, nor `## Doporučený plán dalších úprav` / `## Recommended Next Revision
Plan`, restates the priority table. Point to it in one sentence and add only what the
table does not carry: a remaining item without its own row, the order of the work, and
when to book the next consultation.

Keep `## Odhad fáze práce a doporučené zaměření` / `## Estimated Work Phase and
Recommended Focus` about the next step. Do not restate the official submission deadline
or the generic semester-defense requirement while they are months away: the student has
both in the assignment and their own schedule, and a goal that distant changes nothing
they do next week. Name a date only when it changes the next step, such as a near
milestone the step leads to or a pace risk the student needs to hear. The deadline
context from `scripts/check-supervisor-ready` still calibrates tone and scope; it just
does not become a sentence.

Cap the priority list at five items, and at most two `P0`. An early draft with a
twelve-item action list gets read as a verdict rather than as direction. Prefer the
smallest set that changes what the student does next week.

Do not reintroduce a deferred role's findings as a feedback item. In the early phase
`review_materiality.py` defers typography, literature and figure/media review, so
their findings are out of scope for this artifact even if an earlier round's evidence
is still lying in the workspace. Code consistency and code quality are not deferred and
stay in scope when code evidence exists. Mention a deferral in the review-scope section
only when the round has material the student would expect it to cover, such as a text
draft whose citations or figures were not checked. When the deferral follows from what
does not exist yet (no thesis text, no figures, no code), leave it out: the student knows
there is nothing to check, and the sentence only lengthens the section.
`scripts/check-feedback-output` still requires the section to state the limitations that
do apply, such as sources or tests that were not verified.

`early` corresponds to the `velmi rana kostra` and `prvni pracovni verze` phases in
`## Phase Calibration`; `rozpracovana verze` maps to `non_final`, and `predfinalni verze`
and `finalni kontrola` to `final`. The declared `review_phase` decides the shape; the
prose phase decides focus and tone within it.

`scripts/check-feedback-output` enforces the required sections and the five-item, two-`P0`
cap in the early phase. It cannot tell a substantive section from one filled with "not
applicable yet", so omitting a section rather than writing a placeholder stays a rule the
feedback reviewer checks, not the checker.

## Final Self-Check

Before finishing, verify:

- tone and strictness match the phase,
- no unverified claim sounds like a fact,
- previous feedback was considered without mechanical repetition,
- reviewer profile preferences were considered without overriding hard workflow rules,
- supervisor notes were verified and synthesized rather than copied directly,
- thesis heading/outline quality was considered where text structure is in scope,
- no placeholder date such as `YYYY-MM-DD` remains in the final output,
- priorities are limited and actionable,
- P0/P1 items are truly important for the current phase,
- any text-code mismatch cites both thesis and code evidence,
- limitations of review are explicit,
- code-quality/design review was used when code was available, or the limitation is explicit,
- literature/citation review was used when literature relevance is material, or the limitation is explicit,
- figure/media review was used when visual evidence or figure changes are material, or the limitation is explicit,
- typography/formal review was used for near-final/final or explicitly requested formal checks, or the limitation is explicit,
- body text and headings match the configured student feedback language,
- internal case/round identifiers are absent from student-facing prose unless intentionally introduced with a clear human-facing label,
- review-scope wording excludes internal workflow mechanics unless they are actionable for the student,
- `scripts/check-feedback-language <case-id> [round-id]` passes after final `outputs/feedback_student.md` is written; this validates heading structure, not the whole prose,
- `scripts/check-feedback-output <case-id> [round-id]` passes after final `outputs/feedback_student.md` is written; warnings are non-blocking but should be read,
- `work/review_manifest.json` records the final artifact hash, contributing skills/checks, generator/reviewer roles, and explicit limitations,
- `scripts/check-review-manifest --require-complete <case-id> [round-id]` passes after the manifest is updated,
- the document is usable by the student.
