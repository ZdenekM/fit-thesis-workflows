# Closed slices of feedback_round_provenance_plan (2026-12-04)

Full charters moved here verbatim at closure (append-only).

### Slice 3 - Approval basis frozen for the Claude handback

Status: done
Proposed commit message: Bind a Claude approval to the files its reviewer signed off
Why: under Claude the reviewer subagent writes or reads the final and reads the draft, then the
parent runs validators and `init-review-manifest --run-checks` and only then persists the approval,
which hashes whatever final and draft are on disk at that moment (Decision Log F2). A parent edit in
that window, typically a fix for a failing validator, is recorded as reviewed text. The precedent in
`docs/agent-workflow.md` ("What a parent-written record cannot attest") has the reviewer echo a
frozen basis the parent handed it; that cannot cover a final the reviewer writes itself, and a
Claude reviewer has no shell to hash anything. The probe (Progress, 2026-12-04) showed the harness
fires a PreToolUse event for the reviewer's `SubagentHandback` carrying its `agent_id` (the id the
parent's Agent call returns), its `agent_type` and the handback message. So the hook freezes the
reviewed and basis files at the reviewer's sign-off, and the parent's approval must name that
sign-off and match it. Rejected: per-tool read/write logging (Read hashes a file the reviewer may
have read in part, Grep leaves nothing, a new append-only ledger; charter review F2) and a
parent-run freeze command (parent-timed, attests nothing the approval write does not). Like the
precedent this is traceability, not authentication; the parent stays trusted.
Expected paths:
- `.claude/hooks/pre_tool_use_reviewer_signoff.py` (new), `.claude/settings.json`
- `src/thesis_review_workflow/review_approvals.py`, `src/thesis_review_workflow/cli/write_review_approval.py`
- `src/thesis_review_workflow/cli/check_private.py`, `tests/test_check_private.py`
- landed beyond the first list: `docs/agent-profile-matrix.md`, `scripts/smoke-opponent-closeout`,
  `scripts/smoke-render-feedback`, `scripts/smoke-review-approval`, `scripts/smoke-review-round-closeout`,
  `tests/test_closeout_preflight.py`, `tests/test_feedback_render.py`, `tests/test_supervisor_report.py`,
  `tests/test_write_guard.py` (explicit provider, symlink skips; internal and Codex rounds)
- `.agents/skills/thesis-supervisor-feedback-review/SKILL.md`,
  `.agents/skills/thesis-supervisor-feedback/SKILL.md`,
  `.agents/skills/thesis-supervisor-report-review/SKILL.md`,
  `.agents/skills/thesis-opponent-report-review/SKILL.md`
- `docs/agent-workflow.md`, `docs/workflow-command-surface.md`
- `tests/test_reviewer_signoff_hook.py` (new), `tests/test_review_approvals.py`,
  `scripts/smoke-feedback-golden-path`, `scripts/smoke-supervisor-report`, `scripts/smoke-opponent-report`
Tasks:
- Profiles: `review_approvals.py` names the Claude reviewer agent type for exactly the three profiles
  whose Claude path has the parent persist the approval: `supervisor-feedback`,
  `supervisor-report`, `opponent-report-review`. Other profiles, `custom` and
  `theses-similarity-review` are unaffected. `.claude/hooks/reviewer_write_policy.json` is not
  changed.
- Sign-off hook (PreToolUse, matcher `SubagentHandback`): for a spawned subagent (`agent_id`
  present) whose `agent_type` is one of those reviewer types, in the session's active round scope
  (same scope source as the write guard), write `work/reviews/signoffs/<agent_id>.json` with
  `agent_id`, `agent_type`, `profile`, `signed_at`, the sha256 of the handback message, and the
  round-relative path and sha256 of each existing reviewed-artifact and review-basis candidate of
  that profile. No file contents. The profile data comes from `review_approvals.py` itself (the hook
  puts the repo's `src` on `sys.path`; a failed import writes no record). `signed_at` is UTC
  `YYYY-MM-DDTHH:MM:SSZ`. Write nothing when the scope has no round or `agent_id` is not
  `[A-Za-z0-9_-]+`; resolve the destination and refuse to write unless it lies inside the exact
  active round directory. Always exit 0: the hook never blocks a handback; a missing record only
  makes the approval refuse later.
- Approval writer: for those three profiles with `--provider claude`, require `--run-id` naming a
  sign-off in the round; refuse, naming the file, when its agent type is not the profile's reviewer,
  when the reviewed artifact or the chosen review basis is absent from it or differs from the
  current file, or when a review delta for the reviewed artifact has `generated_at` at or after
  `signed_at`, or a delta record cannot be read (an old sign-off cannot back an approval after a
  reopening delta; an equal-second case is tested). The refusal says to re-run the
  review and leaves an existing approval file untouched. No new approval field: `run_id` already
  persists the binding. Codex, human and other-provider approvals are unchanged.
- `check-private`: flag sign-off records (`work/reviews/signoffs/*.json`) in tracked paths, reading
  tracked paths NUL-delimited.
- Landed from the review rounds: the three profiles require an explicit `--provider` unless
  `--human-reviewer`; a `custom` approval may not target their paths; the hook refuses a `cases`
  redirected inside the repository; the parent refreshes the manifest under either provider and
  resumes a Codex reviewer for its approval; the delta scan skips `-before.json` snapshots.
- Skills and docs: the Claude path passes the reviewer's agent id as `--run-id`; the two report
  review skills put `init-review-manifest --run-checks` before the approval, as Slice 1 did for
  feedback; the docs say what a sign-off attests.
- Tests: hook unit tests on synthetic payloads (reviewer sign-off recorded with the hashes; parent,
  non-reviewer and unscoped calls write nothing; a destination outside the active round is
  refused; malformed input exits 0). Approval tests: matching sign-off passes; final edited
  between sign-off and approval, draft edited, wrong agent type, missing sign-off, delta after
  sign-off each refuse with their own message and keep a prior approval; other providers
  unaffected.
- Smokes: the golden-path Claude round and a Claude route in the supervisor-report and
  opponent-report smokes create the sign-off by running the hook on a synthetic payload, then
  approve. The opponent route pins the basis returned in the handback for both its basis choices.
  The feedback smoke edits the final after sign-off, re-runs the validators and
  `init-review-manifest --run-checks`, and asserts the sign-off mismatch message specifically.
Out of scope: Codex-written approvals; what counts as a material edit; the delta/re-review path for
edits after the approval (still detected at the next enforced check); authenticating the parent;
approval schema changes; parsing the verdict out of the handback text.
Verification:
- `pants test tests/test_reviewer_signoff_hook.py tests/test_review_approvals.py tests/test_write_guard.py tests/test_check_private.py tests/test_agent_profile_contracts.py`
- `pants test tests/test_feedback_render.py tests/test_supervisor_report.py tests/test_closeout_preflight.py`
- `scripts/smoke-feedback-golden-path`, `scripts/smoke-review-round-closeout`,
  `scripts/smoke-supervisor-report`, `scripts/smoke-opponent-report`, `scripts/smoke-opponent-closeout`,
  `scripts/smoke-review-approval`, `scripts/smoke-render-feedback`, `scripts/smoke-refresh-round-hashes`,
  run sequentially
- `pants lint` on the touched files, `scripts/check-scripts`, `scripts/check-private`, `git diff --check`
