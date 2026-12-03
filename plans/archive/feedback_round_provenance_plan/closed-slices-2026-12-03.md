# Feedback Round Provenance Plan: closed slice charters

Append-only; each charter as it landed.

### Slice 1 - Golden-path probe and the approval-order owner

Status: done
Proposed commit message: `test(feedback): pin the documented closeout order end to end`
Why: the cheapest information is a synthetic round run in exactly the order the skills document;
no existing smoke did that, and the skills and the existing smoke disagreed on the approval order.
Expected paths:
- `scripts/smoke-feedback-golden-path` (new, written by a Codex write run, reviewed and adjusted by
  the parent) and `scripts/BUILD` (`shell_sources`)
- `.agents/skills/thesis-supervisor-feedback-review/SKILL.md` (step 28)
- `.agents/skills/thesis-supervisor-feedback/SKILL.md` (step 23)
- `.agents/skills/thesis-quantitative-claims-review/SKILL.md` (step 7; the probe reproduced the
  failure)
Tasks:
- A POSIX dev smoke on two anonymized synthetic cases (Claude handback approval, reviewer-written
  Codex-style approval) runs readiness, `review-round-start`, `prepare-review-round` with its
  readiness check, every required role output registered as its skill says (the quantitative
  claims seeded and validated with `check-evaluation-claims`), the draft, the final and its checks,
  `init-review-manifest --run-checks`, the approval, and one `review-round-closeout` with only
  `--skip-repo-hygiene`. It asserts the first closeout passes, then runs `mark-sent` and asserts
  the closed-round manifest failure owned by Slice 4.
- Steps 23 and 28 now order `init-review-manifest --run-checks` before the approval (the approval
  writer refuses otherwise) and leave the post-approval manifest refresh and completeness check to
  closeout.
- Quantitative step 7 registers through the preset without `--role` and with `--agent`.
- Both skills stop telling the parent to run `check-review-wave --wave final` after the approval
  in a prepared round (it reads the pre-approval manifest and rejects a valid review); closeout runs
  that wave. A standalone review without trace and role plan keeps the explicit manifest refresh
  and completeness check. Accepted materiality limitations stay in `workflow_limitations`.
- The smoke also runs the draft wave, pins the approval writer's refusal before the manifest
  refresh, asserts the recorded reviewer, provider and basis, and compares the whole post-delivery
  error set.
Out of scope: manifest, registration or approval semantics (Slices 2-4, 6); GitHub-backed rounds
(Slice 5); the same approval-order text in `.agents/skills/thesis-opponent-report-review/SKILL.md`
(Slice 5).
Verification:
- `scripts/smoke-feedback-golden-path`
- `scripts/smoke-review-round-closeout`
- `scripts/smoke-review-approval`
- `pants test tests/test_review_round_closeout.py tests/test_review_approvals.py`
- `python3 tests/test_plan_contract.py`
- `git diff --check`
- `scripts/check-private`
- `scripts/check-scripts`

### Slice 4 - What a closed round attests

Status: done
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
