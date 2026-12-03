# Feedback Round Provenance Plan
Status: in_progress
Created: 2026-12-03

## Start Here

State: Slice 1 done (golden-path smoke; approval and final-wave order in the feedback skills;
quantitative preset registration), reviewed by an internal round, one Codex round and a narrow
recheck. Slice 2 was re-derived to a stub after the probe passed (Decision Log).

Next action: implement Slice 4 (charter reviewed once and re-checked, Decision Log).

Do not read: `plans/review_manifest_closeout_repair_plan.md` beyond its `## Goal`, or the archived
charters in `plans/archive/feedback_round_provenance_plan/`; the overlap with the older plan is
settled in the Decision Log.

## Goal

A supervisor-feedback round that follows the documented order of
`.agents/skills/thesis-supervisor-feedback/SKILL.md` closes on its first `review-round-closeout`
run, the parent no longer restates by hand facts the tooling already holds, and a closed round
stays valid after legitimate later operator actions, without weakening any semantic,
independent-review, or sendability gate.

## Audit Base

Measured 2026-12-03 (case data stays under ignored `cases/`; only counts here):

- 57 maintainer-side Claude Code sessions, 27 of them ran a supervisor-feedback closeout:
  766 of 3591 Bash calls were provenance helpers, and 385 of those came from the session's first
  `review-round-closeout` onward. Of 145 closeout invocations, 46 failed (about 32 %).
- Failing gates in those 46 invocations: manifest completeness (after trace verdict 22, after
  trace update 17), review role plan closeout 22, review delta closeout 11, final review wave 3.
- Error classes under them, by frequency: (1) `outputs/feedback_student.md` changed after the
  approval was recorded, with the `check-agent-coverage` failure it cascades into; (2) role-plan
  roles `required_fresh` without current output (`evidence_calibration`, `text_assignment`
  sidecars, `synthesis` draft unregistered); (3) registration fields the parent had to pass by hand
  (`used_findings` for `covered_by_synthesis`, `generator_role`, `review_basis_path`, the
  quantitative skill id); (4) review deltas that require a rerun of the independent review.
- `review_run_trace.json` closeout event counts are NOT invocation counts: one failure can emit
  several `failed` events and some refusals emit none (Decision Log, intent round F5).
- `scripts/smoke-review-round-closeout` registers and approves the final feedback before it runs
  `review-round-start`, so no existing smoke follows the order the skill documents.
- Two role vocabularies: role skills tell the parent to register with `--role <role key>` (seven
  skills, e.g. `.agents/skills/thesis-quantitative-claims-review/SKILL.md` step 7; a starting set,
  not closed), while the default role comes from `review_manifest.py::REGISTRATION_ROLE_OVERRIDES`
  through `review_manifest.py::registration_defaults` (skill ids), and
  `agent_coverage.py::role_label_matches` accepts both.
  `review_pipeline_orchestration.py::registration_preset_for_role` returns only the path. Whether
  the mix causes the observed "does not record skill" failures is unproven; Slice 1 decides.
- Approval order: `.agents/skills/thesis-supervisor-feedback/SKILL.md` step 23 and
  `.agents/skills/thesis-supervisor-feedback-review/SKILL.md` step 28 both order
  `init-review-manifest --run-checks` after the approval, while
  `scripts/smoke-review-round-closeout` records checks before approval.
- `review_manifest.py` binds a `used_findings` summary to the artifact's current hash on every
  rebuild, so a replayed sidecar re-certifies its old summary for changed evidence bytes.
- `review_approvals.py::build_review_approval_payload` hashes whatever final and draft are on disk
  when the parent persists a Claude handback, not what the reviewer saw.
- Closed consultation rounds fail `check-review-manifest --require-complete` after
  `render-feedback`, `mark-sent`, round advance or profile edits: the shared briefing hashes
  `case.md`, profiles and `work/operation_log.jsonl`, helper checks hash `case.md` and
  `current-round.txt`, and complete validation compares a digest of the workflow modules
  (`cli/init_review_manifest.py`, TODO.md P0 item "Keep a closed supervisor round's review manifest
  valid").

## Scope

In scope: the supervisor_feedback profile's provenance contract from role completion to closeout,
the shared manifest/registration/approval code it uses, the two skills that document it, and the
smokes and tests that pin it. Changes to shared code keep supervisor_report and
opponent_report_review behavior and are verified with their smokes.

Out of scope:

- Weakening `check-review-manifest --require-complete`, the independent-review requirement,
  semantic staleness, or the `record-review-delta` path for post-review edits.
- A new ledger, closeout surface, or a wrapper that only chains existing calls.
- Automatic review-scope declaration (dropped, Decision Log F3); the parent-owned
  `set-review-scope` stays.
- Instrumenting `review_run_trace.json` (dropped, Decision Log F5).
- Rewriting existing private case JSON.
- The opponent-only items of `plans/review_manifest_closeout_repair_plan.md`.

## Slices

### Slice 1 - Golden-path probe and the approval-order owner

Charter form: compacted
Landed: 33b3a9d, 825121f, ccdf058
`scripts/smoke-feedback-golden-path` runs a supervisor-feedback round in the documented order for a
Claude handback and a reviewer-written approval and closes on the first closeout; it pins the
closed-round staleness after `mark-sent` for Slice 4. The feedback skills now refresh the manifest
before the approval and leave the final wave to closeout; the quantitative skill registers through
its preset with `--agent`.
Full charter: `plans/archive/feedback_round_provenance_plan/closed-slices-2026-12-03.md`.
Decisions: the 2026-12-03 Slice 1 result, internal-round and Codex-round entries of the Decision Log.

### Slice 2 - One role vocabulary in the role skills

Charter form: stub
Objective: re-derived after the Slice 1 probe (Decision Log, Slice 1 entry). Six role skills still
tell the parent to register with `--role <role key>`, which replaced the skill id and failed the
final wave for the quantitative role; check each against the coverage spec with a code-backed
variant of `scripts/smoke-feedback-golden-path`, and fix the instructions or the coverage match.
Boundary: no change to what counts as a required role or an independent review.
Serves: error class 3 of `## Audit Base`. The superseded full charter is in
`plans/archive/feedback_round_provenance_plan/superseded-charters-2026-12-03.md`.

### Slice 3 - Approval basis frozen for the Claude handback

Charter form: stub
Objective: the reviewer confirms a frozen final-and-draft hash pair and the parent re-checks it
before persisting a Claude approval, after the precedent in `docs/agent-workflow.md` ("What a
parent-written record cannot attest"); a test edits the final between handback and persistence.
Later editor edits stay detected at the next enforced check, with the delta/re-review path unchanged.
Boundary: no change to Codex-written approvals or to what counts as a material edit.
Serves: error class 1 and Decision Log F2.

### Slice 4 - What a closed round attests

Status: in_progress
Proposed commit message: Judge a closed feedback round against the context its closeout attested
Why: after a passed `review-round-closeout` of a supervisor-feedback round, `mark-sent`, a
`case.md` edit or a round advance fails `check-review-manifest --require-complete` (measured, probe
in `## Progress`), and so, derived from `init_review_manifest.py::helper_dependency_hashes` and
`init_review_manifest.py::workflow_checker_version`, do a profile edit and any change to the
workflow code, although nothing the round owns changed; `case-doctor` then reports a sent round as
broken. Re-running `refresh-round-hashes` and `init-review-manifest` (the quick path) re-attests
context the review never saw and costs a repair per round. Scoping report calibration out of
supervisor briefings would fix only the operation log and break the deliberately workflow-neutral
briefing (`tests/test_supervisor_packets.py::test_common_briefing_is_workflow_neutral_across_packet_generators`).
The right fix: the closeout records the context it judged, and a closed round is judged against
that record instead of disk, for the context only.
Definitions:
- Attested context: `checker_version`, and the sha256 (or absence) of `case:case.md`,
  `case:current-round.txt`, `repo:profiles/default.md`, `repo:profiles/local/default.md`,
  `repo:config/supervisor-deadlines.tsv` and `round:work/operation_log.jsonl` (a missing file is an
  absent key, as in `init_review_manifest.py::hash_existing_paths`), built by its own function and
  written by `review-round-closeout` into its `passed` closeout event only.
- Closed round: the trace's `profile_id` is `supervisor_feedback` and its last event is a
  `closeout` event with status `passed` that carries an attested context. Other profiles, older
  closed rounds without the record, and a passed event followed by any later event stay open.
- Delivered closed round: a closed round whose operation log holds a `mark-sent` delivery or
  withheld decision of this round for the current final feedback
  (`delivery.py::current_feedback_decided`). A closed round judges only the operation-log
  record by the attestation (`render-feedback` appends to it before sending); a delivered one
  judges the whole attested context, so pre-send drift is still reported.
- Closed-round judgement, requested explicitly by `check-review-manifest` only, per key: helper-check
  `checker_version` and each recorded `case:`/`repo:` dependency key must equal the attested value
  (absent equals absent); the briefing's `common_inputs`, `reviewer_profile_inputs` and
  operation-log calibration record, mapped by prefix (`case:`, `repo:`, `round:`), must match the
  attested hash or absence, and the operation log's presence in the expected calibration sources
  is judged by the attested presence, not by disk. Everything else, including outputs, drafts, approvals, review records,
  evidence, helper-check targets and the other `round:` keys, is judged against disk as today.
Expected paths:
- `src/thesis_review_workflow/review_materiality.py`, `src/thesis_review_workflow/cli/review_round_closeout.py`,
  `src/thesis_review_workflow/cli/init_review_manifest.py`, `src/thesis_review_workflow/delivery.py`,
  `src/thesis_review_workflow/review_pipeline_orchestration.py`
- `src/thesis_review_workflow/cli/check_review_manifest.py`, `src/thesis_review_workflow/work_artifacts.py`,
  `src/thesis_review_workflow/review_packets.py`
- `tests/test_review_materiality.py`, `tests/test_review_round_closeout.py`,
  `tests/test_review_manifest_helpers.py`, `tests/test_work_artifacts.py`, `tests/test_supervisor_packets.py`,
  `tests/test_delivery.py`
- `scripts/smoke-feedback-golden-path`, `docs/workflow-command-surface.md`, `TODO.md`
Tasks:
1. `review_round_closeout.py::append_closeout_trace` writes the attested context into the
   `passed` event; a predicate next to `review_materiality.py::declared_review_phase_from_trace`
   returns the closed round's attested context or nothing (unreadable or invalid trace: nothing).
2. `check_review_manifest.py::validate_helper_check_freshness` takes the attested context and, when
   given, compares `checker_version` and `case:`/`repo:` keys with it; `round:` keys with disk.
3. The attested context is passed as an explicit keyword through
   `work_artifacts.py::validate_supporting_work_artifacts` to
   `review_packets.py::validate_common_briefing_payload`, defaulting to today's strict behavior, so
   packet handoffs and `refresh-round-hashes` self-checks stay strict.
4. `check-review-manifest` prints one `WARNING:` line for a closed round naming the closeout time;
   `init-review-manifest --run-checks` and `case-doctor` must not record or report it as a failure.
5. Pants tests over a round closed under a temporary repo root. Pass on the closed round: operation
   log created; `case.md` edit and round advance; profile edit; checker change (a new module under
   the root's `src/thesis_review_workflow`). Fail: final feedback edit; `notes/assignment.md` edit;
   the same edits on an open round (no trace, last event `started`/`failed`, a later event after
   `passed`, a passed event without attested context); the same edits on an `opponent_materials`
   or `supervisor_report` trace; recorded context that differs from the attested one.
6. `scripts/smoke-feedback-golden-path::check_delivery` flips to a pass after `mark-sent`, a
   re-closeout of the delivered round, a `case.md` edit and a round advance, then requires that a final-feedback edit fails with
   `outputs/feedback_student.md: artifact_sha256 does not match current file`.
7. One paragraph in `docs/workflow-command-surface.md`; delete the TODO.md P0 item "Keep a closed
   supervisor round's review manifest valid".
Out of scope: any relaxation for an open round or another profile; approval and amendment
validation (`review_approvals.py` stays strict); manifest-validator rules added after a round
closed; rewriting existing case JSON (older closed rounds stay strict until re-closed).
Verification:
- `pants test tests/test_review_materiality.py tests/test_review_round_closeout.py tests/test_review_manifest_helpers.py tests/test_work_artifacts.py tests/test_supervisor_packets.py tests/test_refresh_round_hashes.py tests/test_review_pipeline_orchestration.py tests/test_review_approvals.py tests/test_delivery.py tests/test_case_doctor_summary.py`
- `scripts/smoke-feedback-golden-path`, then one at a time `scripts/smoke-review-round-closeout`,
  `scripts/smoke-review-manifest`, `scripts/smoke-agent-coverage`, `scripts/smoke-refresh-round-hashes`,
  `scripts/smoke-opponent-closeout`, `scripts/smoke-supervisor-report`, `scripts/smoke-opponent-report`
- `pants run scripts:omen -- complexity --focus <each touched module>` (advisory)
- `scripts/check-scripts`, `scripts/check-private`, `git diff --check`,
  `python3 tests/test_plan_contract.py`

### Slice 5 - Re-measure and close the overlap

Charter form: stub
Objective: re-run the transcript measurement over the consultation rounds after Slices 1-4, add a
GitHub-backed variant to the golden-path smoke, compare the existing declared early phase before
proposing any lighter path, fix the same approval-before-manifest order in
`.agents/skills/thesis-opponent-report-review/SKILL.md` if its approval writer refuses the same way,
and decide the fate of `plans/review_manifest_closeout_repair_plan.md` from test evidence.
Boundary: a lighter profile is a proposal for the operator, not part of this slice.
Serves: the Goal's measurement and Decision Log next step 3.

### Slice 6 - Registration integrity

Charter form: stub
Objective: a `used_findings` selection stays bound to the evidence bytes it was written for (sidecar
replay no longer rebinds it), and `init-review-manifest` does not promote unused internal evidence
to `covered_by_synthesis`; both with tests. No derived authorship.
Boundary: integrity only; not an overhead change, so it may follow Slices 3-4.
Serves: Decision Log F1.

## Progress

- 2026-12-03: Plan created after one Codex adversarial intent round.
- 2026-12-03: Slice 1 implemented. First probe run (skill text followed literally): the approval
  writer refused before the manifest refresh (missing helper-check records), and the first closeout
  failed at `Final review wave` on `quantitative_claims ... does not record skill
  thesis-quantitative-claims-review`. After the two skill fixes both providers close on the first
  closeout; after `mark-sent` the closed-round manifest fails on
  `work/common_briefing.json: report_calibration_sources item 3: existing file records must
  include sha256` (Slice 4).
- 2026-12-03: Slice 4 probe (the golden-path smoke extended after closeout): `mark-sent` fails
  the closed round on the operation-log calibration record; a `case.md` edit or a round advance
  adds `common_inputs` staleness and `dependency_sha256` staleness in five helper checks; a
  feedback edit fails the artifact, approval, snapshot, helper-target and coverage checks.

## Decision Log

- 2026-12-03, intent round: `scripts/agent-review --profile plan-critic`, gpt-6.2-astra, effort
  max, on a maintainer intent brief (ignored `.ai/local/`); verdict needs-attention, citations 5/5.
  - F1 high, role-plan-derived registration would certify unperformed work; sidecar replay rebinds
    `used_findings` (`review_manifest.py` evidence_hash). Accepted: Slice 2 captures the actual
    writer and the synthesis-time selection.
  - F2 high, a parent-written Claude approval hashes the disk at persistence
    (`review_approvals.py`). Accepted: Slice 3.
  - F3 high, automatic scope from `prepare-review-round` would let a closeout retry (closeout calls
    prepare) replace another round's live scope. Accepted: dropped; ~2 scope calls per wave remain.
  - F4 high, closed-round staleness includes helper-check and checker-version hashes. Accepted:
    Slice 4.
  - F5 medium, trace events overcount invocations, and feedback checks hash the whole trace.
    Accepted: baseline from invocations; trace instrumentation dropped; Slice 1 probe instead.
  - Next steps: two producer defects into Slice 1; GitHub variant and early-phase comparison into
    Slice 5; the older repair plan stays `planned` until Slice 5 decides it.
- 2026-12-03, charter review (one read-only Claude subagent, plans/README.md Plan-Change Review);
  no class (a) finding; all verified against code and accepted.
  - (b) quantitative "defect" cited the wrong mechanism (`registration_preset_for_role` returns a
    path; role from `REGISTRATION_ROLE_OVERRIDES`; seven skills use `--role <key>`): Audit Base
    restated, step-7 edit made conditional on the probe, Slice 2 takes one role vocabulary.
  - (b) probe would not activate the quantitative role (`supervisor_packets.py` activation path):
    Slice 1 seeds `work/quantitative_claims.json`.
  - (b) Slice 2 verification narrower than its shared-code scope: supervisor/opponent/approval/
    similarity smokes and three Pants tests added.
  - (b) derived role could make the generator check tautological, and "unused stays internal" could
    let an unselected required output pass: both pinned as Slice 2 tasks with tests.
  - (b) no probe-to-charter stop condition; Slice 4 ownership unreachable: stop condition added,
    probe extended with `mark-sent` + `check-review-manifest --require-complete`.
  - (c) wrong symbol for approval hashing, step 23 order, allowed skips: fixed in the same commit.

- 2026-12-03, Slice 1 result triggers the Slice 2 stop condition: the documented order closes on
  the first run once the approval order and the quantitative preset are fixed, so the
  synthetic path does not reproduce classes 2-3 beyond the `--role` override.
  (i) What the overhead goal needs: agents that follow one correct order, and the six other
  `--role <key>` instructions checked. (ii) Deleting derived authorship is cheaper than building it,
  and F1 showed it is risky. (iii) Cheapest information: a code-backed probe variant.
  Decision: Slice 2 becomes "one role vocabulary" (stub); the F1 integrity fixes become Slice 6;
  the old charter is archived verbatim.

- 2026-12-03, Slice 1 internal round (1 Sonnet subagent; maintainer artifact
  `.ai/local/review-provenance-slice1-internal.md`): 6 findings; uncatchable counter assertion and
  missing refusal pin accepted (smoke); standalone Codex review lost the completeness check
  accepted (step 28); "final review wave" wording accepted (quantitative skill); exact Slice 4 pin
  kept by design; SIGKILL leak false-positive (same as other smokes). Fixed in 825121f.
- 2026-12-03, Slice 1 Codex round (`scripts/agent-review --profile slice-review`, gpt-6.2-astra
  xhigh, on 4155194..825121f; Codex also drafted the smoke, so the independent review is the
  internal round above). Citations 5/5. All accepted:
  - F1 high, a standalone review without trace/role plan cannot use closeout, and a separate final
    wave right after the approval rejects a valid review (reproduced by the parent with the smoke):
    step 28 split into prepared vs standalone; both skills route the final wave through closeout.
  - F2 high, accepted materiality limitations live only in manifest `workflow_limitations`
    (`check_review_manifest.py`): step 23 wording restored for that case.
  - F3 high, preset registration without `--agent` records `not_recorded` (mutation confirmed):
    step 7 example names `--agent`.
  - F4 medium, smoke skipped the draft wave and did not check the recorded provider: added.
  - F5 medium, smoke compared only the first error: whole set compared, item 3 bound to
    `work/operation_log.jsonl`.
  Residual: these fixes get a narrow recheck by a subagent, not a second Codex round.
- 2026-12-03, Slice 4 charter review (one read-only Sonnet subagent, Plan-Change Review); all
  verified against code and accepted; the rewrite gets one narrow re-check.
  - (a) `review-round-closeout` writes passed events for every profile (opponent_materials and
    supervisor_report skills call it): the closed state is limited to `supervisor_feedback`.
  - (a) a bare passed event attests nothing: the closeout records the context it judged, and a
    closed round is compared with that record instead of skipping the comparison.
  - (a) `review_approvals.py::_validate_required_helper_freshness` serves approvals and amendments
    and only an opponent check: left strict, out of the slice.
  - (a) an implicit mode in the briefing validator would relax packet handoffs and
    `refresh-round-hashes`: explicit keyword, set by `check-review-manifest` only.
  - (b) check-review-manifest reaches the briefing through `work_artifacts.py`, not
    `validate_common_briefing_artifact`: threaded there; tests and smokes for the shared code added.
  - (b) scoping report calibration out of supervisor briefings: rejected in Why (neutral-briefing test).
  - (c) profile edit and checker change labelled derived, not measured.
  - Narrow re-check: no (a), two (b) under-specifications (operation-log presence; per-key
    comparison with prefix mapping) fixed in the charter.
- 2026-12-03, Slice 4 internal round (2 Sonnet subagents, correctness and approach; Codex drafted
  the code, so this is the independent review; maintainer artifact
  `.ai/local/review-provenance-slice4-internal.md`). Accepted and fixed:
  - relaxing from closeout on hid pre-send case/profile drift: whole-context judgement only after a
    recorded delivery, operation log from closeout on (`cli/check_review_manifest.py::closed_round_judgement`);
  - deleted P0 item left the three older sent rounds unowned: narrower TODO item kept;
  - key lists could drift apart: `review_packets.py::ATTESTED_BRIEFING_FIELDS` plus an alignment test;
  - `_validate_record_list` complexity: attestation and disk checks split into two helpers;
  - warning names the attested checker version; `parents` guard; docs say unattested keys and
    re-run refresh tools stay strict, and start from what closeout records.
  Accepted as residual: attested checker version means later validator rules for recorded helper
  checks do not re-apply to delivered rounds (charter out of scope). Kept: cumulative edits in the
  closed test (realistic order); the attested-log-edit case is covered at unit level in
  `tests/test_work_artifacts.py`. Noted: trace-validator `isinstance` guards are part of the slice.
- 2026-12-03, Slice 4 Codex round (`scripts/agent-review --profile slice-review`, gpt-6.2-astra
  xhigh, on 5d6c83c..76f1a84; maintainer artifact `.ai/local/review-provenance-slice4-codex.json`,
  citations 5/5). All accepted; fixes get a narrow subagent recheck, not a second Codex round.
  - F1 high, any delivery record (foreign case/round, earlier version) unlocked the whole context:
    `delivery.py::current_feedback_decided`, with tests for each case.
  - F2 high, a re-closeout after `mark-sent` failed against the previous attestation (reproduced by
    the smoke): closeout retires a closed round's attestation with a `started` event first; the
    smoke re-closes the delivered round.
  - F3 high, a record regenerated after an attested file was deleted passed, and unattested
    dependencies were dropped: keys come from `init_review_manifest.py::helper_dependency_paths`
    (declared files), attested keys from the record, the rest from disk; two tests.
  - F4 medium, a briefing could drop an attested input row: `review_packets.py::_require_attested_rows`.
  - F5 medium, every profile built the attestation: only `supervisor_feedback`, with a test.

## Final Audit

Not started. Expected closeout: the Slice 1-4 verification commands, `scripts/smoke-opponent-report`,
`scripts/smoke-refresh-round-hashes`, `scripts/smoke-supervisor-report` and
`scripts/smoke-opponent-closeout`, run sequentially.
