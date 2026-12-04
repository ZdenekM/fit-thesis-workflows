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

### Slice 2 - One role vocabulary in the role skills

Status: done
Proposed commit message: Register role outputs by producer agent, not by role key
Why: role skills tell the parent to run `register-review-artifact <case> <round> <output> --role
<role key>` and name no `--agent` (seven found by the 2026-12-04 scan, a starting set; the docs check
below owns completeness). Measured (Progress, 2026-12-04): for their `outputs/*.md` the manifest's
skill list comes from the output spec and `agent_coverage.py::role_label_matches` accepts the role
key, so `--role` only adds a second vocabulary; the missing `--agent` leaves the generator
`not_recorded`, which the final wave rejects, the defect Slice 1 fixed for the quantitative skill.
The stub's code-backed golden-path variant is replaced only for producer attribution, by a test over
every generator role spec; a first-run code-backed closeout stays with Slice 5's GitHub-backed variant.
Expected paths:
- `.agents/skills/thesis-github-code-intake/SKILL.md`, `.agents/skills/thesis-theses-similarity-review/SKILL.md`,
  `.agents/skills/thesis-literature-citation-review/SKILL.md`, `.agents/skills/thesis-code-consistency/SKILL.md`,
  `.agents/skills/thesis-figure-media-review/SKILL.md`, `.agents/skills/thesis-code-quality-review/SKILL.md`,
  `.agents/skills/thesis-typography-formal-review/SKILL.md`, `docs/opponent-review-workflow.md`, and any
  file the docs check names
- `tests/test_agent_coverage.py`, `tests/test_skill_registration_examples.py` (new), root `BUILD` (the
  metadata files target covers nested skills and all docs)
Tasks:
- Skills: each producer registration example becomes `register-review-artifact <case-id> <round-id>
  <output> --agent <producer agent>`, without `--role`, with the quantitative skill's sentence that
  without `--agent` the generator is `not_recorded` and coverage rejects it.
- Instrument 1 (`tests/test_agent_coverage.py`): build the role specs from one synthetic round
  fixture that carries every role's trigger inputs (code, GitHub, quantitative, similarity, media,
  literature, typography); for every resulting spec with `coverage_kind == "generator"`, register
  its evidence path through the CLI with `--agent` only (plus `--feeds` where the role feeds a
  synthesis), and assert directly that the
  manifest artifact records the spec's skill and that the recorded generator role and agent satisfy
  `role_label_matches` and are not `not_recorded`; a role failing this is named. Review-kind specs and
  the silent similarity assessment (`work/theses_similarity/assessment.json`, no default producer
  role) keep their existing tests.
- Instrument 2 (`tests/test_skill_registration_examples.py`): parse each backticked
  `scripts/register-review-artifact ...` command in `.agents/skills/**/SKILL.md` and `docs/*.md`,
  across line breaks; when its artifact path is the evidence path of a generator role spec, require
  `--agent` with an operand and allow `--role` only with that spec's skill id (one vocabulary). A
  bounded structural check of our own command examples: other artifacts (for example a work artifact
  with no default producer role) may still pass any `--role`.
Out of scope: what counts as a required role or an independent review; the coverage matcher itself
unless Instrument 1 shows a role whose documented registration cannot pass; derived authorship;
first-run code-backed closeout (Slice 5).
Verification:
- `pants test tests/test_agent_coverage.py tests/test_skill_registration_examples.py tests/test_review_manifest_helpers.py tests/test_agent_profile_contracts.py`
- `scripts/smoke-feedback-golden-path`, `scripts/smoke-agent-coverage`, `scripts/smoke-review-manifest`,
  run sequentially
- `scripts/check-scripts`, `scripts/check-private`, `git diff --check`

### Slice 6 - Registration integrity

Status: done
Proposed commit message: Keep a used_findings selection bound to the bytes it was written for
Why: Decision Log F1 of the intent round, reproduced by reading (Progress, 2026-12-04) and by the
charter review's probes. A registration sidecar under `work/review_artifacts/` is replayed by every
`init-review-manifest` run, and `review_manifest.py::register_artifact` binds its `used_findings` to
the evidence's current hash, so a summary written for old bytes is re-certified for new ones. One owner
of a selection fixes it: the `register-review-artifact --used-findings` call, bound at that call;
sidecars carry metadata only. Shrunk after the charter re-check (Decision Log): scope promotion and
declared non-use moved to Slice 7.
Expected paths:
- `src/thesis_review_workflow/review_manifest.py`, `src/thesis_review_workflow/cli/check_review_manifest.py`,
  `src/thesis_review_workflow/work_artifacts.py` (if the supporting-work validator is the right home)
- `.agents/skills/thesis-supervisor-feedback/SKILL.md`, `.agents/skills/thesis-supervisor-feedback-review/SKILL.md`,
  `.agents/skills/thesis-opponent-materials/SKILL.md`, `.agents/skills/thesis-opponent-materials-review/SKILL.md`
  (starting set: `rg -n used_findings .agents/skills`)
- `tests/test_review_manifest_helpers.py`; landed beyond the list: `cli/init_review_manifest.py` (standalone
  branch keeps a selection), `scripts/smoke-review-round-closeout` (re-selects the edited synthesis draft),
  log paths in `scripts/smoke-review-manifest` and `scripts/smoke-register-review-artifact`
Tasks:
- A sidecar carrying `used_findings` fails the rebuild, naming the sidecar and the CLI command to
  use instead; the existing sidecar-selection tests are rewritten to that contract.
- A metadata-only sidecar replay, and a CLI re-registration without `--used-findings`, keep the
  recorded selection and its evidence hash.
- `--used-findings` on a supporting work record binds its evidence hash at that call, as an output
  record already does; `check-review-manifest --require-complete` compares a bound selection hash
  with the current artifact hash for both `outputs/` and `work/` records and names the re-select
  command. The check lives only in complete validation, so coverage and materiality fixtures that
  write selections directly are unaffected.
- Skills: selections go only through `register-review-artifact --used-findings`; the sidecar
  paragraph says sidecars carry metadata only and drops the re-binding sentence; the opponent skills
  stop telling the parent to write selections into the manifest by hand.
- Tests: evidence edited after a CLI selection fails complete validation for an `outputs/` and a
  `work/` record; a sidecar with `used_findings` fails the rebuild; a metadata-only sidecar and a
  CLI re-registration without the flag keep the selection across two rebuilds.
Out of scope: scope promotion and declared non-use (Slice 7); derived authorship; rewriting existing
private case JSON. Residual: a selection an earlier replay already re-bound in an existing manifest
cannot be told from a CLI one; an in-flight round whose sidecar carries `used_findings` gets the CLI
instruction on its next rebuild.
Verification:
- `pants test tests/test_review_manifest_helpers.py tests/test_agent_coverage.py tests/test_review_round_closeout.py tests/test_work_artifacts.py tests/test_review_materiality.py tests/test_review_pipeline_orchestration.py`
- `scripts/smoke-review-manifest`, `scripts/smoke-register-review-artifact`, `scripts/smoke-feedback-golden-path`,
  `scripts/smoke-review-round-closeout`, `scripts/smoke-supervisor-report`, `scripts/smoke-opponent-report`,
  `scripts/smoke-opponent-closeout`, `scripts/smoke-agent-coverage`, run sequentially
- `scripts/check-scripts`, `scripts/check-private`, `git diff --check`
