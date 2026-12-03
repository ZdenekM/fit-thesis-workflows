# Feedback Round Provenance Plan
Status: planned
Created: 2026-12-03

## Start Here

State: planned; the intent was reviewed once by Codex and the Slice 1-2 charters once by a Claude
subagent (both in `## Decision Log`), with class (b) fixes applied. Nothing is implemented.

Next action: one narrow re-check of the charter-review fixes only (`plans/README.md` stopping
rule; no re-litigation), then implement Slice 1.

Do not read: `plans/review_manifest_closeout_repair_plan.md` beyond its `## Goal`; its overlap is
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

Status: planned
Proposed commit message: `test(feedback): pin the documented closeout order end to end`
Why: the cheapest information is a synthetic round run in exactly the order the skills document;
no existing smoke does that, and the skills and the existing smoke disagree on the approval order.
Expected paths:
- `scripts/smoke-feedback-golden-path` (new) and `scripts/BUILD` (`shell_sources`; executable bit
  and final newline per `scripts/check-scripts`)
- `.agents/skills/thesis-supervisor-feedback-review/SKILL.md` (step 28)
- `.agents/skills/thesis-supervisor-feedback/SKILL.md` (step 23, whenever step 28's order changes)
- `.agents/skills/thesis-quantitative-claims-review/SKILL.md` (step 7, only if the probe
  reproduces a failure from its `--role` registration)
- `scripts/smoke-review-round-closeout`
Tasks:
- Write a POSIX dev smoke on an anonymized synthetic case, built like the fixture of
  `scripts/smoke-review-round-closeout`, that runs `review-round-start`, `prepare-review-round`
  (with its readiness check; the fixture is made ready instead of skipping it), writes each planned
  role output, registers it as its skill says, writes the synthesis draft, the reviewed final and
  the approval, then `review-round-closeout`. The only allowed skip is closeout's
  `--skip-repo-hygiene`. Run it once with a Claude approval (`write-review-approval --provider
  claude` from a handback) and once with a reviewer-written Codex-style approval.
- Seed a valid `work/quantitative_claims.json` so the quantitative role activates, validate it with
  `check-evaluation-claims`, and register it exactly as that skill's step 7 says.
- After the passing closeout, run `mark-sent` and `check-review-manifest --require-complete`, and
  assert the closed-round result as owned by Slice 4.
- Count closeout invocations. Where the first closeout fails for a reason owned by Slice 2, 3 or 4,
  assert that exact failing gate and name the slice in the assertion message; the owning slice
  flips the assertion to a first-run pass.
- Decide whether the pre-approval `init-review-manifest --run-checks` is needed at all, given that
  closeout re-runs it, and write the one resulting order into steps 23 and 28 and the existing
  smoke.
- Record each observed first-closeout failure and its owning slice in `## Progress`.
Out of scope: any change to manifest, registration or approval semantics (Slices 2-4); GitHub-backed
rounds (Slice 5).
Verification:
- `scripts/smoke-feedback-golden-path`
- `scripts/smoke-review-round-closeout`
- `scripts/smoke-review-approval`
- `pants test tests/test_review_round_closeout.py tests/test_review_approvals.py`
- `python3 tests/test_plan_contract.py`
- `git diff --check`
- `scripts/check-private`
- `scripts/check-scripts`

### Slice 2 - Registration records what happened, derived where it is known

Status: planned
Proposed commit message: `fix(manifest): bind role registrations to the actual writer and evidence`
Why: the parent forgets registration fields the tooling already knows (classes 2-3), but deriving
them from the role plan alone would certify work nobody performed (Decision Log F1).
Expected paths:
- `src/thesis_review_workflow/review_manifest.py`
- `src/thesis_review_workflow/cli/init_review_manifest.py`
- `src/thesis_review_workflow/cli/register_review_artifact.py`
- `src/thesis_review_workflow/review_pipeline_orchestration.py`
- `src/thesis_review_workflow/agent_coverage.py`
- `tests/test_review_manifest_helpers.py`
- `tests/test_agent_coverage.py`
- `scripts/smoke-review-manifest`
- `scripts/smoke-feedback-golden-path`
- `.agents/skills/thesis-supervisor-feedback/SKILL.md` (step 23)
- the role skills that register with `--role <role key>` (starting set, not closed:
  `thesis-quantitative-claims-review`, `thesis-code-consistency`, `thesis-code-quality-review`,
  `thesis-figure-media-review`, `thesis-github-code-intake`, `thesis-theses-similarity-review`,
  `thesis-literature-citation-review`; the authority is `rg -- '--role [a-z_]+' .agents/skills`)
- `docs/agent-scheduling.md`
Stop condition: if Slice 1's first closeout passes, or fails outside the tasks below, re-derive
this charter in `## Decision Log` before implementing it.
Tasks:
- Take the artifact path from `registration_preset_for_role` and role and skill from
  `registration_defaults` and the role-plan record, with one role vocabulary, so a role completion
  registers with the artifact and the actual writer (agent, provider) only.
- Keep the generator check meaningful: a parent, fallback or limited writer with a derived role
  still fails required-fresh coverage in `agent_coverage.py`; a test pins it.
- Bind a `used_findings` selection to the evidence hash at the moment synthesis selects it; a
  rebuild or sidecar replay on changed evidence bytes fails with the command that re-selects,
  instead of re-certifying the old summary.
- Keep evidence the final feedback does not use internal only on an explicit "not used"
  declaration by synthesis; a required role output that nobody selected or declared unused still
  fails closeout, as the `not_recorded` placeholder makes it fail today.
- Preserve provider-written records, reuse decisions and typed limitations over derived fields.
- Flip the Slice 1 assertions this slice owns; shorten skill step 23 to what the parent still
  supplies.
Out of scope: approval basis (Slice 3); closed-round validity (Slice 4).
Verification:
- `scripts/smoke-feedback-golden-path`
- `scripts/smoke-review-manifest`
- `scripts/smoke-register-review-artifact`
- `scripts/smoke-review-round-closeout`
- `scripts/smoke-agent-coverage`
- `scripts/smoke-supervisor-report`
- `scripts/smoke-opponent-report`
- `scripts/smoke-opponent-materials`
- `scripts/smoke-opponent-closeout`
- `scripts/smoke-review-approval`
- `scripts/smoke-theses-similarity-report`
- `pants test tests/test_review_manifest_helpers.py tests/test_review_round_closeout.py tests/test_agent_coverage.py tests/test_review_pipeline_orchestration.py tests/test_supervisor_report_closeout.py tests/test_artifact_registry.py`
- `python3 tests/test_plan_contract.py`
- `git diff --check`
- `scripts/check-private`
- `scripts/check-scripts`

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
proposing any lighter path, and decide the fate of `plans/review_manifest_closeout_repair_plan.md`
from test evidence.
Boundary: a lighter profile is a proposal for the operator, not part of this slice.
Serves: the Goal's measurement and Decision Log next step 3.

## Progress

- 2026-12-03: Plan created after one Codex adversarial intent round. No implementation started.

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

## Final Audit

Not started. Expected closeout: the Slice 1-4 verification commands, `scripts/smoke-opponent-report`,
`scripts/smoke-refresh-round-hashes`, `scripts/smoke-supervisor-report` and
`scripts/smoke-opponent-closeout`, run sequentially.
