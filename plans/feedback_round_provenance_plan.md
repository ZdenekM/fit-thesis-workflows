# Feedback Round Provenance Plan
Status: in_progress
Created: 2026-12-03

## Start Here

State: Slices 1, 2, 3 and 4 done. Slice 6 chartered (Codex charter review, re-check, shrunk): a
`used_findings` selection is owned by the CLI call and stays bound to the bytes it was written for.

Next action: implement Slice 6 and its internal round; then Slice 5 (which decides Slice 7 and the
older repair plan); then one batched Codex diff round over Slices 2, 6 and 5 and a narrow recheck.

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

Charter form: stub
Objective: re-run the transcript measurement over the consultation rounds after Slices 1-4, add a
GitHub-backed variant to the golden-path smoke, compare the existing declared early phase before
proposing any lighter path, fix the same approval-before-manifest order in
`.agents/skills/thesis-opponent-report-review/SKILL.md` if its approval writer refuses the same way,
and decide the fate of `plans/review_manifest_closeout_repair_plan.md` from test evidence.
Boundary: a lighter profile is a proposal for the operator, not part of this slice.
Serves: the Goal's measurement and Decision Log next step 3.

### Slice 6 - Registration integrity

Status: in_progress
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
- `tests/test_review_manifest_helpers.py`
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

### Slice 7 - Scope promotion after replay

Charter form: stub
Objective: `init-review-manifest` decides `covered_by_synthesis` promotion once, after sidecar
replay, so a producer-only sidecar cannot undo it; a declared non-use is a persisted field, refused
with feeds or a selection, and never lets a required role's evidence or a standalone-review file
escape (charter review F2, F4; re-check findings 1-2).
Boundary: needs its own design of declared non-use against required-role coverage.
Serves: Decision Log F1 of the intent round (promotion half).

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

## Final Audit

Not started. Expected closeout: the Slice 1-4 verification commands, `scripts/smoke-opponent-report`,
`scripts/smoke-refresh-round-hashes`, `scripts/smoke-supervisor-report` and
`scripts/smoke-opponent-closeout`, run sequentially.
