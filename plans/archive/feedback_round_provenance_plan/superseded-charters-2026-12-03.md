# Feedback Round Provenance Plan: superseded charters

Append-only. The Slice 2 full charter below was written before the Slice 1 probe ran. The probe's
first closeout passed once the documented order was fixed, which triggered the charter's own stop
condition (see the plan's `## Decision Log`, 2026-12-03 Slice 1 entry). Kept verbatim.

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
