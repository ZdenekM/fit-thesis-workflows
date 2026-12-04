# Feedback Round Provenance Plan
Status: in_progress
Created: 2026-12-03

## Start Here

State: Slices 1 and 4 done. Slice 3 chartered (Codex charter review, narrow re-check) and in
implementation: a Claude reviewer's handback freezes the reviewed and basis files, and the
parent's approval must name and match that sign-off.

Next action: implement Slice 3 per its charter, run its verification, then the internal round, one
Codex round and a narrow recheck; then charter Slice 2.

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

Status: in_progress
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
- `check-private`: flag sign-off records (`work/reviews/signoffs/*.json`) in tracked paths.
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
- `scripts/smoke-feedback-golden-path`, `scripts/smoke-review-round-closeout`,
  `scripts/smoke-supervisor-report`, `scripts/smoke-opponent-report`, `scripts/smoke-opponent-closeout`,
  run sequentially
- `pants lint` on the touched files, `scripts/check-scripts`, `scripts/check-private`, `git diff --check`

### Slice 4 - What a closed round attests

Charter form: compacted
Landed: 60fd50e, 160ed1f, 76f1a84, 4c3b380 and the closure commit
A passed supervisor-feedback closeout records the context it judged; `check-review-manifest` judges a
closed round's operation log by that record and, once a delivery decision covers the current final
feedback, its case, profile, deadline and checker context too, while everything the round owns is
still judged against disk. A re-closeout retires the previous record first.
Full charter: `plans/archive/feedback_round_provenance_plan/closed-slices-2026-12-03.md`.
Decisions: the 2026-12-03 Slice 4 charter review, internal-round and Codex-round entries of the Decision Log.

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
- 2026-12-03: Slice 4 implemented (Codex write run, read and tightened by the parent). The
  golden-path smoke now passes after `mark-sent`, a re-closeout, a `case.md` edit and a round
  advance, and still fails on a final-feedback edit.
- 2026-12-04: Slice 3 probe (temporary dump hook, one cheap reviewer subagent on a synthetic case):
  PostToolUse Read/Write and PreToolUse `SubagentHandback` of a reviewer subagent carry `agent_id`,
  `agent_type` and the file path or handback message; hooks edited mid-session take effect.
- 2026-12-04: Slice 3 implemented (Codex write runs, read by the parent; skills by the parent). The
  three smokes approve a Claude round through the hook; the feedback smoke refuses an approval after
  a parent edit of the signed-off final with the hash-differs message.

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
  - Narrow recheck of the fixes: none at medium or above; a short-path guard added in
    `delivery.py::current_feedback_decided`.
- 2026-12-04, Slice 3 charter review (`scripts/agent-review --profile plan-critic`, gpt-6.2-astra
  max; maintainer artifact `.ai/local/review-provenance-slice3-charter-codex.json`, citations 5/5);
  verdict needs-attention, all accepted, charter rewritten.
  - F1 (a) observations of an earlier reviewer could back a later approval, and a delta replay could
    pass: approval names one sign-off by `--run-id`; a delta after `signed_at` refuses.
  - F2 (a) per-tool logging hashes partial reads, misses Grep and is a new ledger (Scope): dropped;
    the hook freezes the files at `SubagentHandback`, which the probe confirmed.
  - F3 (a) hook output could land outside the ignored round: destination confined to the active
    round; `check-private` flags sign-off records.
  - F4 (b) a provider-wide gate reaches similarity and custom approvals: three named profiles only;
    write policy unchanged, so its registry contract test still holds.
  - F5 (b) report smokes omit the Claude route and order checks differently from their skills: Claude
    routes added, skill order aligned, mismatch message asserted specifically.
  - Narrow re-check (1 Sonnet subagent): F1-F5 closed, no (a); (b) the hook's profile source and the
    `signed_at` format/tie rule were unspecified, (c) empty round and `agent_id` filename: all fixed
    in the charter.
- 2026-12-04, Slice 3 internal round (2 Sonnet subagents, correctness and approach; Codex drafted
  the code, so this is the independent review; maintainer artifact
  `.ai/local/review-provenance-slice3-internal.md`). Nothing high. Accepted and fixed:
  - omitting `--provider` skipped the gate (the Codex path passed none): the three profiles require an
    explicit provider unless `--human-reviewer`; case-insensitive; callers pass `--provider codex`;
  - containment compared resolved with unresolved paths: both resolved; symlinked `cases/` tested;
  - every delta's stamp parsed strictly: only the reviewed artifact's deltas, naive = UTC;
  - non-atomic hook write and silent errors: `os.replace`, one stderr line;
  - no skill said how to fix a validator failure after the handback: SendMessage to the same
    reviewer, whose next handback replaces the sign-off; docs: the sign-off binds file versions only.
  Rejected: requiring a sign-off in the approval validator (approvals are judged against disk, so
  every earlier Claude-approved round would fail). Residuals: a deliberately false provider, a
  backdated delta stamp, and a same-second delta refused conservatively.
- 2026-12-04, Slice 3 Codex round (`scripts/agent-review --profile slice-review`, gpt-6.2-astra
  xhigh, on d02a168..02d6bec; Codex authored the slice; maintainer artifact
  `.ai/local/review-provenance-slice3-codex.json`, citations 6/6). All accepted; fixes get a narrow
  subagent recheck, not a second Codex round.
  - F1 high, `--profile custom` could target a canonical approval path without sign-off: refused.
  - F2 high, `cases` redirected into the repository stored sign-offs in a trackable directory: refused.
  - F3 medium, `check-private` read `git ls-files` without `-z` and missed quoted non-ASCII paths.
  - F4 medium, skills had the Codex reviewer run `init-review-manifest`, outside its allowed writes:
    the parent refreshes the manifest and resumes the reviewer for the approval (all three skills).
  - F5 medium, the Claude commands omitted `--review-basis`: added. F6 medium, a JSON before-snapshot
    read as a delta blocked approvals: snapshot names skipped.

## Final Audit

Not started. Expected closeout: the Slice 1-4 verification commands, `scripts/smoke-opponent-report`,
`scripts/smoke-refresh-round-hashes`, `scripts/smoke-supervisor-report` and
`scripts/smoke-opponent-closeout`, run sequentially.
