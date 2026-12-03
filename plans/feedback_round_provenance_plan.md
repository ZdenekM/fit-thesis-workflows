# Feedback Round Provenance Plan
Status: in_progress
Created: 2026-12-03

## Start Here

State: Slice 1 done (golden-path smoke; approval and final-wave order in the feedback skills;
quantitative preset registration), reviewed by an internal round, one Codex round and a narrow
recheck. Slice 2 was re-derived to a stub after the probe passed (Decision Log).

Next action: write the full charter for Slice 4 (the smoke's remaining assertion, also TODO.md P0)
or Slice 2, review it once, then implement; the operator chooses the order.

Do not read: `plans/review_manifest_closeout_repair_plan.md` beyond its `## Goal`, or the archived
charters in `plans/archive/feedback_round_provenance_plan/`.

## Goal`, or the
superseded Slice 2 charter in `plans/archive/feedback_round_provenance_plan/`.

## Goal`; its overlap is
settled in `## Decision Log`.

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

Charter form: stub
Objective: define which context (`case.md`, `current-round.txt`, profiles, operation log) and
checker version a confirmed closeout attests, and judge a closed round against that, while the
final feedback, draft, approval and semantic evidence are still verified against disk. Test with a
fixture closed under the old code, then advance the round, edit a profile, change the checker, and
edit the approved feedback; only the last may fail.
Boundary: no relaxation for open rounds; no rewrite of existing case JSON.
Serves: TODO.md P0 "Keep a closed supervisor round's review manifest valid", Decision Log F4.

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

## Final Audit

Not started. Expected closeout: the Slice 1-4 verification commands, `scripts/smoke-opponent-report`,
`scripts/smoke-refresh-round-hashes`, `scripts/smoke-supervisor-report` and
`scripts/smoke-opponent-closeout`, run sequentially.
