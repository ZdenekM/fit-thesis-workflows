---
name: thesis-supervisor-report
description: DEEP workflow for drafting the formal BP/DP supervisor report for FIT IS from supervisor input, current thesis/code evidence, optional prior-feedback evidence, and reviewer profile style.
---

# Thesis Supervisor Report

Command routing: treat `scripts/<tool>` examples below as logical workflow
command names. On Windows, use the packaged
`dist\workflow-tools\bin\<tool>.cmd` or `.ps1` launcher from `README.md`; do
not run or click extensionless `scripts/<tool>` files.

Use this skill when the supervisor wants a reviewed draft of the formal
supervisor report (`posudek vedouciho`) for FIT IS. This is not student-facing
iteration feedback.

## Inputs

Required active-round inputs:

```text
notes/assignment.md
notes/supervisor-report-operator-input.md
```

Optional inputs:

```text
notes/previous-feedback-index.md
work/supervisor_report_feedback_history.json
```

Generated outputs:

```text
work/supervisor_report_trace.json
work/vedouci_posudek_draft.md
outputs/vedouci_posudek_revidovany.md
```

Boundary: `work/report_calibration_basis.json` is the current V1 application
contract for opponent reports only (`calibration_scope: opponent_report`).
Supervisor reports must not read or update it. They stay bound through
`work/supervisor_report_trace.json`,
`work/supervisor_report_confirmation.json`, and the optional
supervisor-report calibration artifacts under
`work/calibration/supervisor_report/`,
`work/supervisor_report_calibration_use.json`, and
`work/supervisor_report_calibration_advisory.json`.

`notes/supervisor-report-operator-input.md` is authoritative for student
activity, independence, consultation, communication, preparedness, completion
timing, grade/points calibration, and the private student comment. If the
supervisor does not know a dimension, the intake must say that explicitly.

## Process

1. Resolve the active case and round.
2. Use role-split agents and an independent review pass for the requested report workflow; no separate agent-use confirmation is needed.
3. Run `scripts/check-supervisor-report-ready <case-id> [round-id]`. If it
   fails, stop before generating a trace, draft, or reviewed output. Ask at
   once for a missing assignment or deadline/profile context. Missing
   supervisor-report intake fields join the single question batch of the
   operator clarification gate instead of a separate round of questions.
4. Read the effective reviewer profile. Profile style guides wording only; it
   cannot override supervisor input, current-case evidence, privacy, readiness
   gates, or unchecked-work limitations.
5. Inventory current thesis/code evidence, but start from
   `work/common_briefing.json`, current-evidence snapshots, materiality
   decisions, reusable evidence artifacts, and `work/context/claim_review_basis.json`
   when present. Open full thesis, code, source zips, README, result, or note
   artifacts only for the report field being drafted when a claim is missing an
   anchor, contradicted, P0/P1 or grade-impacting, challenged, changed since the
   current evidence snapshot, or not resolvable from capsules. Use the submitted
   PDF as the authoritative rendered thesis artifact. Use source zips and code
   for search, diffs, reproducibility, and evidence.
6. If previous supervisor feedback exists, use it only as optional secondary
   evidence. It may support responsiveness when later artifacts show concrete
   response to prior feedback. If feedback is absent, stale, incomparable, or
   inconclusive, record that limitation and rely on supervisor input.
7. When code is present, plan both `thesis-code-consistency` and
   `thesis-code-quality-review` for the role waves after the operator
   clarification gate, or record a typed limitation explaining why one could
   not be performed.
8. Operator clarification gate. Before spawning any role agent, make a cheap
   parent-only sketch of what each report field will say, held in context and
   not written to `work/vedouci_posudek_draft.md`, and check it against
   `notes/supervisor-report-operator-input.md` and anything the supervisor
   dictated in chat. Ask the operator one compact batch of concrete questions
   about whatever is unclear, missing, or in tension with the current evidence
   and would change the report, such as how consultations actually went,
   whether agreed dates were kept, how the student reacted to prior feedback,
   the last phase of the work, or a proposed grade the drafted fields do not
   yet support, together with any intake fields the readiness check reported
   missing. Do not ask about anything the intake or case files already
   settle; a dimension marked explicitly unknown is settled. When nothing is
   open, say so in one line and continue. The questions concern the case, not
   permission to use agents, which this workflow already includes. Write the
   answers into the matching fields of the operator input, which stays the
   authoritative supervisor input, and anything that fits no field under
   `## Human Notes`. Record a question left unanswered as unknown (the
   section's `Co je explicitne nezname / nehodnotit:` field where it has one);
   never guess it. Rerun `scripts/check-supervisor-report-ready <case-id>
   [round-id]`; it must pass before any role agent is spawned. When
   `work/common_briefing.json` or `work/current_evidence_snapshot.json`
   already exists, rerun
   `scripts/refresh-round-hashes <case-id> [round-id]` after the edit, and
   regenerate `work/supervisor_report_trace.json` and the draft when they
   exist, since they were built from the old input. Asking first helps the
   supervisor recall forgotten details, and a review run on an incomplete
   picture has to be redone.
9. Before spawning role agents, use the optimized deterministic boundary: `scripts/review-round-start --profile supervisor_report
   <case-id> [round-id]`, then `scripts/prepare-review-round --profile
   supervisor_report <case-id> [round-id]`. The second command delegates to
   supervisor-report packet preparation, refreshes current evidence and final
   `supervisor_report` materiality, and writes `work/review_role_plan.json`.
   Treat that role plan as the source of truth for role states, packet paths,
   expected outputs, registration presets, reuse, and typed limitations.
   When text/assignment or evidence-calibration packet roles are active, their
   findings are role-owned sidecars named by `work/review_role_plan.json`; do
   not create parent-authored filler files for those roles.
10. Resolve every required materiality next action before trace/draft synthesis:
   use current structured/reviewed evidence, synthesis-covered evidence, or a
   typed limitation. Consume compact packet handoffs and `## Synthesis Handoff`
   sections first; open full artifacts only for material verification,
   contradiction checks, missing anchors, or reviewer challenges. This routing
   does not waive code roles, independent review, report confirmation, or
   manifest gates.
11. When metrics, user studies, experiments, figures, literature, GitHub PRs,
   imported Theses.cz similarity reports, or final typography are material to
   the report, use the same specialist workflows as supervisor feedback and
   opponent materials. Clean or resolved similarity-report findings should stay
   silent in formal prose unless the supervisor explicitly needs an
   institutional note.
   For code-backed work, include implementation-text readability and test-layer
   fit in the evidence calibration when material: distinguish high-level
   explanation from function inventories, prefer visual summaries for complex
   algorithms or workflows, and separate unit evidence for deterministic
   algorithmic components from integration evidence for runtime wiring.
12. Write or update `work/supervisor_report_trace.json` with field-level
   evidence refs, supervisor-input refs, optional feedback-history status,
   grade/points state, uncertainty, manual checks, and limitations.
13. Generate or update `work/vedouci_posudek_draft.md`. Keep the official report
    fields separate from `Komentar pro studenta`, which is visible only to the
    student in IS and is not part of the printed official report.
14. Run an independent reviewer using `thesis-supervisor-report-review`. The
    reviewed draft goes to `outputs/vedouci_posudek_revidovany.md`.
15. Refresh provenance with `scripts/init-review-manifest --run-checks <case-id>
    [round-id]`, then treat the reviewed Markdown as a draft for the human
    supervisor until
    `work/supervisor_report_confirmation.json` confirms grade, points, official
    text, and private student comment for IS entry.
16. After confirmation, run `scripts/review-round-closeout --profile
    supervisor_report <case-id> [round-id]`. The shared closeout validates the
    role plan, manifest, coverage, approvals, unresolved
    `work/review_deltas/*.json`, and then delegates profile-specific report
    checks to `scripts/supervisor-report-closeout`.

## FIT IS Fields

Cover these sections:

- `Informace k zadani`
- `Prace s literaturou`
- `Aktivita behem reseni, konzultace, komunikace`
- `Aktivita pri dokoncovani`
- `Publikacni cinnost, oceneni`
- `Celkove hodnoceni`: grade `A-F`, points `0-100`, and official free text
- `Komentar pro studenta`: non-printed private student comment

## Evidence Rules

- Do not infer student activity, independence, preparedness, communication, or
  deadline behavior from indirect artifacts when supervisor input is missing.
- Do not treat absence of prior feedback as negative evidence.
- State process facts without attributing a cause or motive. Name what was
  observable, such as a slower start or an irregular consultation cadence, and
  stop there, even when a cause is privately suspected, including a
  supervisor-side one.
- Word bounded or unexecuted evidence as limited scope, never as
  non-functionality. An unexecuted runtime, orientation-only manual testing, or
  an operational number that was reported but not independently reproduced
  becomes a limited-verification statement, not a claim that the result does not
  work.
- Do not copy student-facing feedback into the report without adapting it to the
  official FIT IS fields and current grade/points calibration.
- Do not name publications, awards, open-source release, external impact, or
  assignment non-fulfillment without current evidence or supervisor input.
- In routine cases with no publication or award evidence, do not turn that
  absence into report prose. If the required report field must be non-empty, use
  a neutral one-line comment rather than explicitly saying that publications or
  awards are absent.
- Do not use plagiarism/authorship wording from a similarity report unless
  `outputs/theses_similarity_review.md` records a reviewed unresolved concern
  that supports that narrow statement.
- Keep internal paths, hashes, packet names, review state, and local workspace
  details out of official prose.
- After role outputs are written, register them through
  `scripts/register-review-artifact` (or a metadata-only role-plan sidecar)
  before final manifest refresh, so generator role, source hashes, checks and
  limitations are not reconstructed manually at closeout. Record synthesis use
  for each evidence artifact the report uses with `scripts/register-review-artifact
  <case-id> <round-id> <artifact> --feeds outputs/vedouci_posudek_revidovany.md
  --used-findings <summary>`: the summary is bound to the file's bytes at that
  call, and a sidecar carrying `used_findings` fails the refresh.
- Post-review operator corrections belong in `work/review_deltas/*.json` via
  `scripts/record-review-delta`; material claim and evidence-challenge deltas
  reopen profile review, while style/preference deltas need a current approval
  or typed exception.

## Below The Passing Band And Contested Fulfilment

The reserve register that fits a good thesis with reserves misdescribes a weak
one. These rules are derived from the FIT IS field structure and from what a
grade has to survive before a committee, not from an attested corpus of weak
reports, so treat them as the required shape rather than as observed style, and
record the first real case as calibration evidence.

- Separate assignment fulfilment from quality. They are distinct IS judgements:
  a fulfilled assignment can still be a weak thesis, and an unfulfilled
  assignment can contain good parts. Do not let one verdict carry the other.
- When fulfilment is contested, map the contested assignment points explicitly:
  which point, and on what evidence it is unmet. A non-fulfilment claim without
  that mapping is not defensible.
- State non-fulfilment plainly when that is the supervisor's judgement. Softening
  it into a reserve makes the grade unreadable and is unfair to the committee and
  to the student.
- Stop calling defects `rezervy` once they define the grade rather than qualify
  it. Below the passing band the word understates and leaves the grade
  unjustified.
- Invert the justification axis. Above the middle band the report argues why not
  higher; at and below the middle band it argues why this still passes, and at a
  failing grade why it does not. Lead with what is missing, then with what
  nevertheless holds.
- Do not carry a length budget calibrated on strong reports downward. A weak-case
  report is normally longer, because it has to carry the per-point mapping and the
  floor argument.
- Record what supervision was offered when engagement is part of the judgement:
  consultations available, feedback given, revisions requested. Not to shift
  responsibility, but because the committee will ask.
- These rules do not relax anything above: no cause or motive is attributed for a
  process problem, bounded evidence stays limited-verification wording rather
  than a non-functionality claim, praise stays specific, and the official/private
  split holds. At a low grade the private comment normally carries more, not less,
  because the student needs to know what to do at the defense.

## Style

Use the effective reviewer profile's `Supervisor Report Style` section when it
exists. Default shape is compact Czech supervisor voice: one short paragraph per
field, clear assignment/result/process calibration, concise literature and
only evidence-bearing publication/open-source remarks, and a proportionate
overall assessment.

## Agent Final Response Contract

When acting as a workflow agent, write the full trace, draft, or reviewed report
to the owned round files. Keep the chat final response compact using the default
handoff shape in `docs/agent-scheduling.md#subagent-handoffs`, plus report-trace
state, checks run, limitations, and validation status. Do not paste full
Markdown artifacts that are already on disk.

## Model And Reasoning

Use the strongest available model with high reasoning effort for semantic
reading, grading calibration, synthesis, and reviewed wording. Mechanical helper
summaries may use cheaper models only when validator-backed and consumed by a
high-reasoning semantic pass.

## Output

Draft: `work/vedouci_posudek_draft.md`

Reviewed output: `outputs/vedouci_posudek_revidovany.md`
