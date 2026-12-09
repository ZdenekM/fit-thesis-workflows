# Feedback Round Provenance Plan - closed slices (2026-12-09)

Moved verbatim from `plans/feedback_round_provenance_plan.md` when the slice closed.

### Slice 5 - Re-measure and close the overlap

Status: done
Proposed commit message: Close GitHub-backed feedback rounds on the documented path
Why: the re-measurement (`## Progress`, 2026-12-09) shows Slices 1-4 did not lower the helper
overhead in real rounds: one of three rounds closed on its first closeout, and two defects no smoke
covers caused most of the repair loop. The Claude-handback approval command documented in
`.agents/skills/thesis-supervisor-feedback-review/SKILL.md` step 28 omits what
`write_review_approval.py::reviewer_identity` and the observed-check validation require, while
`scripts/smoke-feedback-golden-path` passes those flags itself; and
`.agents/skills/thesis-github-code-intake/SKILL.md` `## Review Loop` says `--agent <producer
agent>`, which parents read as themselves although `scripts/import-github-code` produced the file,
so `agent_coverage.py::label_indicates_unsatisfied_role` refused it and the append-only
`generated_by` left a hand edit of the manifest as the only way out.
Expected paths:
- `scripts/smoke-feedback-golden-path`, `scripts/smoke-github-code-intake`,
  `scripts/smoke-supervisor-report`, `scripts/smoke-opponent-report`
- `src/thesis_review_workflow/cli/write_review_approval.py`,
  `src/thesis_review_workflow/review_approvals.py`,
  `src/thesis_review_workflow/cli/import_github_code.py`,
  `src/thesis_review_workflow/review_manifest.py`, `src/thesis_review_workflow/agent_profiles.py`
- `.agents/skills/thesis-supervisor-feedback-review/SKILL.md`,
  `.agents/skills/thesis-supervisor-feedback/SKILL.md`,
  `.agents/skills/thesis-supervisor-report-review/SKILL.md`,
  `.agents/skills/thesis-opponent-report-review/SKILL.md`,
  `.agents/skills/thesis-github-code-intake/SKILL.md`,
  `.codex/agents/thesis-github-code-intake-reviewer.toml`, `docs/agent-profile-matrix.md`
- `tests/test_review_approvals.py`, `tests/test_reviewer_signoff_hook.py`,
  `tests/test_review_manifest_helpers.py`, `tests/test_github_intake.py`
- `plans/feedback_round_provenance_plan.md`, `plans/archive/`, `TODO.md`
Tasks:
1. Probe first, through the real producers, each defect where its producer already runs: the
   Claude path of `scripts/smoke-feedback-golden-path` approves with exactly the flags step 28
   documents, and `scripts/smoke-github-code-intake` follows a `--no-checkout` import with the
   registration the intake skill documents and asserts that the record satisfies the
   `github_intake` generator role. Record in `## Progress` how both fail on today's tree, and
   whether `review-round-start`, `prepare-review-round` and `init-review-manifest` accept a
   manifest the import created before them. A defect the probe does not reproduce drops its task
   (recorded); a failure on anything else stops the slice for re-scoping here.
2. Approval: with `--run-id`, `scripts/write-review-approval` takes the reviewer agent from the
   sign-off's `agent_type` when neither `--reviewer-agent` nor `--human-reviewer` is given, refuses
   a differing one, and compares the signed run id with the recorded generators (the
   sign-off is read before `write_review_approval.py::reviewer_identity`). The Claude commands of
   step 28 and of the supervisor-report and opponent-report review skills name every `--check`
   their profile requires, observed-only ones included; the smokes' Claude paths use exactly
   those commands, and callers passing a differing reviewer agent are updated.
3. Intake (as landed after the review rounds): `scripts/import-github-code` writes the
   registration sidecar `work/review_artifacts/github_code_intake.json` (agent
   `import-github-code`, provider `deterministic-helper`), which every `init-review-manifest`
   replays without touching the parent's selection; the intake role may write it, and the intake
   skill has the parent add only `--feeds` and `--used-findings`. No refusal rule for parent labels.
4. Record without code: the opponent-report approval order was aligned in Slice 3 (charter review
   F5) and `.agents/skills/thesis-opponent-report-review/SKILL.md` orders the manifest refresh
   before the approval; the measurement held no opponent round. The three rounds already declared
   `review_phase: early`, so no lighter path is proposed here.
5. Decide and record in `## Decision Log`: Slice 7 from the measurement (no promotion or
   declared-non-use failure); `plans/review_manifest_closeout_repair_plan.md` by a closed rule:
   supersede and archive it if each of its slices is landed here, owned by
   `plans/opponent_methodology_pipeline_plan.md`, or covered by a named smoke; otherwise shrink it
   to the uncovered slices. Update this plan's `## Scope` line, `TODO.md` and the opponent plan's
   pointers in the same commit.
Out of scope: a retraction path for an already mislabelled `generated_by` entry (residual; the
affected private rounds are closed), a lighter early-phase profile (operator proposal only),
rewriting private case JSON, and any change to the semantic, independent-review or sendability
gates. Generator coverage by a deterministic helper label is today's behavior (the third measured
round closed with it); task 3 only records it at the producer.
Verification:
- `scripts/smoke-feedback-golden-path`, `scripts/smoke-github-code-intake`,
  `scripts/smoke-review-round-closeout`, `scripts/smoke-review-approval`,
  `scripts/smoke-register-review-artifact`, `scripts/smoke-agent-coverage`,
  `scripts/smoke-review-manifest`, `scripts/smoke-opponent-report`, `scripts/smoke-supervisor-report`,
  `scripts/smoke-opponent-closeout`, `scripts/smoke-refresh-round-hashes`,
  `scripts/smoke-opponent-materials`, run sequentially
- `pants test tests/test_review_approvals.py tests/test_reviewer_signoff_hook.py tests/test_review_manifest_helpers.py tests/test_github_intake.py tests/test_agent_coverage.py tests/test_agent_profile_contracts.py tests/test_plan_contract.py`
- `scripts/check-private`, `scripts/check-scripts`, `git diff --check`
- `pants run scripts:omen -- complexity --focus <each touched Python module>` (advisory)
