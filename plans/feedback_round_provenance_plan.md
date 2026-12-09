# Feedback Round Provenance Plan
Status: in_progress
Created: 2026-12-03

## Start Here

State: Slices 1-4 and 6 done and reviewed; Slice 5 implemented 2026-12-09 and in its review
rounds; Slice 7 was dropped to `TODO.md` (Decision Log).

Next action: finish Slice 5's internal round and Codex diff round, compact its charter, then run
the Final Audit and archive the plan.

Do not read: `plans/review_manifest_closeout_repair_plan.md` beyond its `## Goal` and slice
headings, or the archived charters in `plans/archive/feedback_round_provenance_plan/`.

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

Charter form: compacted
Landed: 93d4bc6, 34cf746, 8e48709 and the closure commit
Seven role skills and the opponent workflow doc register their output with `--agent <producer
agent>` instead of `--role <role key>`; a test registers every generator role's evidence that way and
a structural test holds every documented example to it.
Full charter: `plans/archive/feedback_round_provenance_plan/closed-slices-2026-12-04.md`.
Decisions: the 2026-12-04 Slice 2 charter review and internal-round entries of the Decision Log.

### Slice 3 - Approval basis frozen for the Claude handback

Charter form: compacted
Landed: d02a168, 9605d28, 02d6bec, 570d967 and the closure commit
A PreToolUse hook on a reviewer subagent's `SubagentHandback` freezes the reviewed output and basis
hashes in `work/reviews/signoffs/<agent id>.json`; for supervisor feedback, supervisor report and
opponent report review a Claude approval must name that sign-off by `--run-id` and match it, and every
approval of those profiles names its provider.
Full charter: `plans/archive/feedback_round_provenance_plan/closed-slices-2026-12-04.md`.
Decisions: the 2026-12-04 Slice 3 charter review, internal-round and Codex-round entries of the Decision Log.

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

Status: planned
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
  `src/thesis_review_workflow/review_manifest.py`
- `.agents/skills/thesis-supervisor-feedback-review/SKILL.md`,
  `.agents/skills/thesis-supervisor-feedback/SKILL.md`,
  `.agents/skills/thesis-supervisor-report-review/SKILL.md`,
  `.agents/skills/thesis-opponent-report-review/SKILL.md`,
  `.agents/skills/thesis-github-code-intake/SKILL.md`, `docs/agent-profile-matrix.md`
- `tests/test_review_approvals.py`, `tests/test_reviewer_signoff_hook.py`,
  `tests/test_review_manifest_helpers.py`, `tests/test_github_intake.py`,
  `tests/test_agent_coverage.py`
- `plans/feedback_round_provenance_plan.md`, `plans/review_manifest_closeout_repair_plan.md`,
  `plans/archive/`, `plans/opponent_methodology_pipeline_plan.md`, `TODO.md`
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
   sign-off's `agent_type` when `--reviewer-agent` is absent and refuses a differing one (the
   sign-off is read before `write_review_approval.py::reviewer_identity`). The Claude commands of
   step 28 and of the supervisor-report and opponent-report review skills name every `--check`
   their profile requires, observed-only ones included; the smokes' Claude paths use exactly
   those commands, and callers passing a differing reviewer agent are updated.
3. Intake: the intake skill's registration names `--agent import-github-code --provider
   deterministic-helper`. If task 1 shows an early manifest is accepted, `scripts/import-github-code`
   also registers its output as generator (no feeds, no selection; the parent adds `--feeds` and
   `--used-findings` per profile); otherwise the skill text alone carries the fix. No new refusal
   rule for parent labels (it would be a label heuristic, AGENTS.md).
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
- `scripts/smoke-feedback-golden-path` (both variants), `scripts/smoke-github-code-intake`,
  `scripts/smoke-review-round-closeout`, `scripts/smoke-review-approval`,
  `scripts/smoke-register-review-artifact`, `scripts/smoke-agent-coverage`,
  `scripts/smoke-opponent-report`, `scripts/smoke-supervisor-report`, run sequentially
- `pants test tests/test_review_approvals.py tests/test_reviewer_signoff_hook.py tests/test_review_manifest_helpers.py tests/test_github_intake.py tests/test_agent_coverage.py`
- `python3 tests/test_plan_contract.py`, `scripts/check-private`, `scripts/check-scripts`,
  `git diff --check`
- `pants run scripts:omen -- complexity --focus <each touched Python module>` (advisory)

### Slice 6 - Registration integrity

Charter form: compacted
Landed: 570e73a, 5cc9833 and the closure commit
A `used_findings` selection is owned by the `register-review-artifact --used-findings` call and bound
to the bytes at that call; a sidecar carrying one fails the rebuild, metadata-only replays keep it,
and complete validation fails a stale selection for `outputs/` and `work/` records.
Full charter: `plans/archive/feedback_round_provenance_plan/closed-slices-2026-12-04.md`.
Decisions: the 2026-12-04 Slice 6 charter review and internal-round entries of the Decision Log.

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
- 2026-12-04: Slice 2 measurement (`output_spec` and `registration_defaults` for the six role
  outputs; `agent_coverage.py` final-wave checks read): skill ids come from the output spec, the role
  key matches, and the documented registration without `--agent` records generator `not_recorded`;
  the charter review found a seventh such skill (typography/formal).
- 2026-12-04: Slice 2 implemented (skills by the parent, tests by a Codex write run read by the
  parent); both instruments pass on the current skills and docs.
- 2026-12-04: Slice 6 premises read: sidecar replay calls `register_artifact`, which sets
  `evidence_hash` to the current hash whenever `used_findings` is set; `init-review-manifest` promotes
  internal evidence when the previous scope is empty or `internal_only`.
- 2026-12-04: Slice 6 implemented (Codex write run read by the parent; skills and the closeout
  smoke's re-select step by the parent). The closeout smoke showed the operator impact: an evidence
  edit after its selection now needs a CLI re-select before closeout.
- 2026-12-09: Resume reconciliation: 2b41a89, 6513f5d, c0a57c5, 0ad18c8 and 71efbc3 belong to the
  consultation-handoff and feedback-voice work; 2b41a89 touches delivery linking in `delivery.py`,
  next to the Slice 4 delivery decision, without changing it.
- 2026-12-09: Re-measurement over the three 2026-12-08 supervisor-feedback rounds (all
  `review_phase: early`, GitHub code source, no opponent round; three main-session Claude Code
  transcripts, the helper list of `## Audit Base`; counts only): 86 of 374 Bash calls were
  provenance helpers (23 %, baseline 21 %), 53 of them from the first closeout on (62 %, baseline
  50 %). The first closeout passed in one round of three. In all three the Claude approval command
  documented in step 28 was refused twice (no `--reviewer-agent`, then missing observed checks)
  and completed from `--help`. In two the intake was registered with a parent agent, coverage
  refused it, and the generator entry was removed by a hand edit of the private manifest after
  operator approval; the third registered it as `import-github-code` and passed. No
  `used_findings`, promotion, declared-non-use or closed-round staleness failure appeared.

- 2026-12-09: Slice 5 probe on d042f97 (Codex write run, model gpt-6.2-astra at high): the
  documented Claude approval failed with `--reviewer-agent or --human-reviewer is required`, and a
  parent-registered intake left the `github_intake` generator role unsatisfied. A manifest created
  by `register-review-artifact` before the round's other steps was accepted by
  `review-round-start`, `prepare-review-round` and `init-review-manifest`, and the parent confirmed
  that an `init-review-manifest` rebuild keeps the import's generator record.
- 2026-12-09: Slice 5 implemented (Codex write run in a throwaway clone; the four skill edits came
  back as a patch because `.agents/` was read-only in its sandbox, and the parent applied them after
  reading, restoring one dropped sentence about the generic `check-opponent-report` ID).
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
  - Narrow recheck of the fixes: none at medium or above; one docs sentence on the Codex path
    added; residuals: `cases` linked into an ignored in-repo directory is refused, Windows path case.
- 2026-12-04, Slice 2 charter review (`scripts/agent-review --profile plan-critic`, gpt-6.2-astra
  max; maintainer artifact `.ai/local/review-provenance-slice2-charter-codex.json`, citations 5/5);
  diagnosis confirmed by read-only probes; all five (b) accepted, charter rewritten.
  - F1 the typography/formal skill has the same defect: added; the list is a starting set.
  - F2 a ban on `--role` passes when both flags are deleted and blocks valid explicit roles: the docs
    check requires `--agent` for generator evidence paths only.
  - F3 review-kind specs need a reviewer, not a producer: Instrument 1 covers generator specs only.
  - F4 a role table proves attribution, not a code-backed closeout: claim bounded; Slice 5 keeps it.
  - F5 an unnamed new test file would not run: both test modules named in Verification.
  - Narrow re-check (1 Sonnet subagent): F1, F3-F5 closed; three clarifications fixed in place, no
    design change, so no further round: (a) Instrument 1 names its fixture and leaves the silent
    similarity assessment to its tests; (b) `docs/opponent-review-workflow.md` carries the same
    example, so the docs check scans `docs/*.md`; (b) `--role` allowed only as the skill id.
- 2026-12-04, Slice 2 internal round (1 Sonnet subagent, correctness and approach; Codex drafted the
  tests; maintainer artifact `.ai/local/review-provenance-slice2-internal.md`): nothing at medium or
  above; the parser finds all 12 current examples. Residuals (low): fenced examples must start the
  line; only the positional artifact is checked; `docs/*.md` widens the test sandbox. The diff round
  of Slices 2, 6 and 5 is batched into one Codex round before the push.
- 2026-12-04, Slice 6 charter review (`scripts/agent-review --profile plan-critic`, gpt-6.2-astra
  max; maintainer artifact `.ai/local/review-provenance-slice6-charter-codex.json`, citations 5/5,
  each probed in memory); all accepted, charter rewritten.
  - F1 (a) a previous manifest hash may itself come from a replay: no fallback; selections carry
    `selection_source: cli`, a replay-made one fails as ambiguous.
  - F2 (b) promotion is decided before sidecar replay, so a producer-only sidecar undoes it: scope
    decided once after replay.
  - F3 (a) selection staleness was checked for `outputs/` only: `work/` records too.
  - F4 (b) declared non-use could coexist with feeds: refused together; each clears the other.
  - F5 (b) a sidecar summary overwrote a CLI reselection: sidecars may not carry selections.
  Direction check (plans/README.md, slice under review): (i) the gated action needs a selection whose
  bytes are known; (ii) dropping sidecar selections is cheaper than validating two sources; (iii) the
  probes already gave the information. One owner of the selection replaces the fallback layers.
  - Narrow re-check (1 Sonnet subagent): F1-F5 closed, but five (b) findings, so per the stopping rule
    the slice was shrunk instead of reviewed again: promotion and declared non-use (re-check 1-2,
    F2, F4) moved to the Slice 7 stub; a required `selection_source` would have failed every existing
    manifest, so it was dropped (residual: earlier re-bound pairs); the opponent skills (3), work-record
    hash binding (4) and the complete-validation-only home of the check (5) are in the Tasks.
- 2026-12-04, Slice 6 internal round (1 Sonnet subagent, correctness and approach; Codex drafted the
  code; maintainer artifact `.ai/local/review-provenance-slice6-internal.md`): nothing at medium or
  above; no path re-binds an old summary; the moved check is stricter. Residuals (low): a selection
  cannot be dropped deliberately; an approval payload with `used_findings` and no recorded hash
  leaves an unbound summary (no current flow outside covered records).
- 2026-12-04, Slices 2 and 6 batched Codex round (`scripts/agent-review --profile slice-review`,
  gpt-6.2-astra xhigh, on fb55713..4c57d14; Codex authored the code of both slices; maintainer
  artifact `.ai/local/review-provenance-slices26-codex.json`, citations 6/6). All accepted; fixes
  get a narrow subagent recheck, not a second Codex round.
  - F1 high, an approval summary without a hash got the edited file's hash on rebuild: a selection
    travels only as a summary-and-hash pair; a rebuild never fills the hash of a concrete summary.
  - F4 medium, a concrete selection without a hash passed complete validation: now fails it.
  - F2, F3 medium, the printed re-select command reset scope, target and status (quantitative
    coverage, silent similarity assessment): a re-registration changes only the flags passed.
  - F5 medium, the supervisor-report skill still offered a sidecar for synthesis use: CLI step named.
  - F6 low, the generator-role test skipped `--feeds`: passes the synthesis target and asserts it.
  - Narrow recheck (1 Sonnet subagent): F1-F6 closed; one medium regression of the new
    re-registration rule (new `--feeds` on an existing internal work record no longer upgraded its
    scope) fixed with a test; residual (low): a provider-only re-registration of a record without a
    generator appends a `not_recorded` one, which coverage rejects visibly.

- 2026-12-09, Slice 5 charter review (one read-only Sonnet subagent, Plan-Change Review; Codex
  week tight, codex-saver); all verified against the tree, charter rewritten, no (a) finding.
  - (b) Progress entries and Start Here lost to a scripted edit: restored (plan hygiene, fixed).
  - (b) a parent-label refusal is a label heuristic and breaks
    `tests/test_agent_coverage.py::test_cli_registration_records_each_generator_role`: dropped;
    skill names the script, producer registration conditional on the probe.
  - (b) probe bypassed `import_github_code.py::main`: real import with the fake `gh`.
  - (b) reviewer-agent derivation breaks smokes passing other names; report and opponent skills
    carry the same command: callers and skills added; `agent_type` kept over `agent_id`, which the
    approval already records as `--run-id`.
  - (b) `--check` default from passed manifest records accepted; closed rule for the older plan
    and a no-reproduction rule for the probe added.
  - Partly accepted: generator coverage by a helper label is existing behavior, stated in Out of
    scope rather than as a relaxation. The fix batch is (b), so one narrow re-check is owed.
  - Narrow re-check (1 Sonnet subagent): two (b) gaps, so per the stopping rule the charter was
    shrunk, not reviewed again: the `--check` default dropped (observed-only opponent checks are
    never manifest records), the skills name every `--check`; the GitHub-backed golden-path variant
    narrowed to a registration assertion in `scripts/smoke-github-code-intake`, whose fake `gh` is
    inline (no shared smoke library added). Start Here updated.

- 2026-12-09, Slice 5 decisions (tasks 4 and 5 of the charter):
  - Opponent-report approval order: aligned in Slice 3 (charter review F5);
    `.agents/skills/thesis-opponent-report-review/SKILL.md` refreshes the manifest before the
    approval. No opponent round was measured, so this rests on the skill text and
    `scripts/smoke-opponent-report`.
  - Slice 7 dropped from this plan: found by review, absent from the three measured rounds; moved
    to the `TODO.md` item "Decide `covered_by_synthesis` promotion once, after sidecar replay".
  - `plans/review_manifest_closeout_repair_plan.md` stays `planned`, not superseded: by the
    charter's rule no slice of it is wholly covered. Slices 2 (`helper_checks.py` refuses the
    generic id, but its rebuild migration is unverified), 3 and 5 predate it or are unverified,
    Slice 4 landed here for supervisor feedback only, and Slice 6 (opponent re-approval smoke) has
    no equivalent. Its pointers in `plans/opponent_methodology_pipeline_plan.md` and `TODO.md` stay
    valid; this plan's Scope line already excludes its opponent items.

- 2026-12-09, Slice 5 internal round (2 Sonnet subagents, correctness and approach; Codex wrote the
  code; maintainer artifact `.ai/local/review-provenance-slice5-internal.md`) and Codex round
  (`scripts/agent-review --profile slice-review`, gpt-6.2-astra xhigh, on d042f97..99fc46d, run in
  parallel; `.ai/local/review-provenance-slice5-codex.json`). Fixed in one Codex write run:
  - F1 high, a signed run id recorded as the generator passed the label-only independence check:
    `review_approvals.py::reviewer_matches_generator` also compares the signed `run_id`.
  - F2 high, `thesis-supervisor-feedback` still gave the incomplete command: full command there.
  - F3/F4 medium, the import wrote the shared manifest outside the intake role's writes and could
    fail after a `--refresh`: it writes `work/review_artifacts/github_code_intake.json`, which every
    `init-review-manifest` replays, preserving the parent's selection.
  - F5 medium, limitations dropped from the Claude commands: `--limitation` named and asserted.
  - F6 medium (internal M1 too), `--human-reviewer` with a Claude sign-off refused: kept human.
  - Internal: Codex path, intake skill retyping, matrix validators fixed. Rejected: a `--check`
    default (adjudicated in the charter re-check; observed-only checks); forwarding import
    limitations into the registration (they live in the intake and materiality). Residual: the
    parent still lists every `--check`. The fixes get a narrow subagent recheck, not another Codex round.

## Final Audit

Not started. Expected closeout: the Slice 1-4 verification commands, `scripts/smoke-opponent-report`,
`scripts/smoke-refresh-round-hashes`, `scripts/smoke-supervisor-report` and
`scripts/smoke-opponent-closeout`, run sequentially.
