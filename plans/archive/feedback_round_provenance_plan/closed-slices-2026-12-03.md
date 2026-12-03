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
