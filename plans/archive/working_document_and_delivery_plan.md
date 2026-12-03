# Working Document And Delivery Plan
Status: done
Created: 2026-12-03

## Start Here

State: done; all three slices landed (37dd9c5, a97792e, 0a72b6a, 615ef11 and the closing commit)
and the plan is archived. Open follow-ups live in `TODO.md`.

## Goal

A supervisor's per-consultation loop gets two deterministic primitives it lacks: importing the
student's working document (a Google Doc downloaded or exported as `.docx`) with its comments,
images and a structural comparison with the previous version, and recording whether a rendered
feedback/brief was sent to the student, or deliberately withheld. Optional Google Workspace
connectors become a recommended, never required, source for both.

## Audit Base

- Measured over 56 maintainer-side agent sessions (2026-07-20 to 2026-12-03): in 26 sessions the
  parent converted the working-document `.docx` ad hoc with five different methods; only 9 of
  them read `word/comments.xml`. The operator had to state about 8 times whether a feedback or
  brief had been sent; once a brief turned out unsent two weeks later.
- `import-round` extracts PDFs only and writes `work/input_provenance.json` only at round creation
  (`src/thesis_review_workflow/cli/import_round.py`).
- Round materials are typed in `review_pipeline_orchestration.py::MATERIAL_KINDS`; no kind exists
  for a working document, so a round whose only fresh material is that document cannot pass
  `review-round-start --fresh-materials-expected`.
- `rag_case_mirror.py::selected_files` mirrors top-level `work/*.md` into `cases/_rag/`; `extracted/`
  and `inputs/` are not mirrored.
- `evidence_presence.py::iter_round_files` inventories media under `extracted/` as round media
  evidence.
- `render-feedback` appends a `render-feedback` operation-log record with `source_sha256` and
  `pdf_sha256` (`src/thesis_review_workflow/cli/render_feedback.py::record_render`); nothing records
  delivery. `promote-assignment --issued` records the topic-assignment handover only.
- The Google Drive connector's `download_file_content` with the docx export MIME type saves a file
  that the extractor reads identically to the operator's manual download (verified 2026-12-03).
- Intent brief and its adversarial review: kept locally by the maintainer (not tracked); the
  adjudication is summarized in `## Decision Log`.

## Scope

In scope: a working-document importer and extractor (stdlib only, Windows-safe), the
`working_document` round material, a delivery-record command, a read-only delivery view in
`case-doctor` and in the previous-feedback index, workflow text for both, and documentation of the
optional Google connectors with the rule that the agent recommends them.

Not in scope: any code that calls Google APIs (connectors are used by the agent, not by workflow
scripts); semantic reading of the document; changes to review manifests, approvals or closeout;
backfilling past rounds; forcing a fresh role review on a comment-only revision (deferred, see
`## Decision Log`).

## Slices

### Slice 1 - Import the working document as round material

Status: done
Proposed commit message: Import a student's working-document docx with comments and changes
Why: the working document is the main per-round input and has no command; its comments were most
often never read.
Expected paths:
- `src/thesis_review_workflow/working_doc.py`
- `src/thesis_review_workflow/cli/import_working_doc.py`
- `src/thesis_review_workflow/cli/BUILD`, `src/thesis_review_workflow/commands.py`
- `scripts/import-working-doc`, `scripts/BUILD`
- `src/thesis_review_workflow/review_pipeline_orchestration.py`,
  `src/thesis_review_workflow/cli/review_round_start.py`
- `src/thesis_review_workflow/review_packets.py` (the newest extract in `extracted_text_refs`)
- `tests/test_working_doc.py` (extractor, importer and round-start tests in one module)
- `docs/operator-reference.md`, `docs/workflow-command-surface.md` if it lists commands
Tasks:
- Extractor: headings, lists, tables, links, tracked changes, comments with anchors and reply
  threads, images; DOCTYPE/ENTITY and size bounds refused.
- Importer: one version identity `working-doc-<date>[-N]` for the stored docx, extract, media and
  changes report; the report lives under `extracted/`; provenance role `working_document`,
  published last; staged writes and a lock refusing a concurrent import; private-root destination
  checks; only the newest import of a round keeps extracted media; `--previous` names a docx
  stored before this command existed.
- Round material: kind `working_document` and `review-round-start --working-doc ROUND_REL_PATH`.
Out of scope: delivery records; connector documentation; role-level invalidation.
Verification:
- `pants test tests/test_working_doc.py tests/test_review_pipeline_orchestration.py tests/test_supervisor_packets.py`
- `scripts/check-scripts`, `scripts/check-private`, `git diff --check`
- `pants run scripts:omen -- complexity --focus src/thesis_review_workflow/working_doc.py`
- one read-only extractor run on a real exported docx into a scratch directory

### Slice 2 - Record what reached the student

Status: done
Proposed commit message: Record feedback delivery and show it in case-doctor and the feedback index
Why: whether a rendered artifact reached the student lives only in the operator's memory, and a
later round may hold the student to feedback they never received.
Expected paths:
- `src/thesis_review_workflow/cli/mark_sent.py`, `scripts/mark-sent`, BUILD and command registry
- `src/thesis_review_workflow/delivery.py`
- `src/thesis_review_workflow/cli/case_doctor.py`, `src/thesis_review_workflow/cli/import_round.py`
- `.agents/skills/thesis-supervisor-feedback/SKILL.md`, `docs/operator-reference.md`
- `src/thesis_review_workflow/review_packets.py` (delivery state in `previous_feedback_refs`)
- `tests/test_delivery.py`, `tests/test_supervisor_packets.py`
Tasks:
- `mark-sent CASE_ID ROUND_ID [--pdf-sha256 DIGEST | --artifact PATH] [--date] [--channel]` appends
  an operation-log `student-delivery` record bound to a logged render digest; the default applies
  only when exactly one final render is undelivered; `--withheld REASON` records a decision with no
  artifact.
- `case-doctor` lists every final render and delivery decision across the case's rounds, matching
  by digest.
- The previous-feedback index written by `import-round` states each earlier round's delivery state;
  the feedback skill does not attribute an unsent request to the student.
Out of scope: topic-case brief handover (stays with `promote-assignment --issued`).
Verification:
- `pants test tests/test_delivery.py` and the case-doctor and import-round tests
- `scripts/smoke-case-doctor`, `scripts/check-scripts`, `scripts/check-private`, `git diff --check`

### Slice 3 - Optional connectors

Status: done
Proposed commit message: Document optional Google Workspace connectors as a source for the loop
Why: with Drive and Calendar connectors the agent can fetch the working document and the next
consultation date itself; operators without them must not notice any difference.
Expected paths:
- `docs/optional-connectors.md`
- `templates/case-notes.md` (optional `Working document:` field)
- `AGENTS.md`, `README.md`, `.agents/skills/thesis-supervisor-feedback/SKILL.md`
Tasks:
- Document Drive export to `.docx` into `import-working-doc`, the metadata check before import,
  read-only Calendar bookings matched by the student's name, the once-per-session recommendation,
  and the privacy limits (no student e-mail in `case.md`, which the local RAG mirror copies).
- Point the feedback skill's import step and clarification gate at it.
Out of scope: any workflow script calling a Google API; writes to documents or calendars.
Verification:
- `pants test tests/test_assignment_promotion.py tests/test_assignment_draft.py tests/test_plan_contract.py`
- `scripts/smoke-bootstrap-case`, `scripts/check-private`, `git diff --check`

## Progress

- 2026-12-03 — Plan written after the intent review; Slice 1 started.
- 2026-12-03 — Slice 1 committed (37dd9c5); internal round found 16 issues, fixed; Slice 2 implemented.

## Decision Log

- 2026-12-03 — Intent review (Codex adversarial, 11 findings). Accepted: change report kept out of
  the RAG mirror; `working_document` round material; one version identity per import; private-root
  destination checks; staged, retryable import; newest-import-only media; delivery bound to a render
  digest; withheld decision without artifact; delivery state in the previous-feedback context;
  delivery scope limited to round artifacts. Partly accepted: the reviewers get the extract and the
  change report, but forcing a fresh role review on a comment-only revision is deferred to
  `TODO.md` (residual risk: only round-level input hashes notice such a revision).
- 2026-12-03 — Connectors are a source, not a dependency: Drive export to `.docx` feeds the same
  importer, so one code path handles both the manual download and the connector.
- 2026-12-03 — Slice 1 internal round (two read-only Opus subagents; artifacts kept locally as
  review-working-doc-internal-a.md and -b.md). Accepted and fixed, each with a test in
  `tests/test_working_doc.py`: comment ranges outside paragraphs; text in `mc:AlternateContent`,
  moves, `w:dir`, equations and footnotes; previous/newest taken from record order (older
  re-import, import into an earlier round); identical bytes reuse their id across dates; neutral
  image names with a containment check; non-UTF-8 parts and corrupt members refused cleanly; copy
  before hash and parse; PID lock broken when its process is gone (age-based on Windows, where
  `os.kill(pid, 0)` would terminate the process) and stale staging swept; pruning after the record
  and tolerant of a locked file; `review-round-start --working-doc` refuses an unimported path; the
  newest extract and change report are listed in the reviewer briefing.
- 2026-12-03 — Slice 1 fixes and Slice 2 share one commit: both touch
  `review_packets.py::extracted_text_paths` and `::previous_feedback_index`, and splitting that file
  by hunk is not possible in this environment.
- 2026-12-03 — Second internal round on a97792e (recheck of the Slice 1 fixes; full review of Slice 2;
  artifacts kept locally). Recheck: 14 of 16 fixed; fixed now: BOM-less UTF-16 (NUL bytes refused),
  table-level comment markers, image markers no longer parsed out of student text, deleted text in
  footnotes and text boxes, lock breaking by rename with a fresh-lock check, staging moved to the case
  directory. Slice 2: fixed summary precedence (a send outweighs a later withheld; an older source is
  named), `--artifact` contained by `outputs/`, unreadable logs, malformed records, briefing lists only
  earlier rounds (`cases.py::previous_round_ids`). Deferred to `TODO.md`: closed-round manifests going
  stale after `render-feedback`/`mark-sent`; measured as already failing on three closed rounds for
  `case.md` and profile edits too, so not caused by this plan.
- 2026-12-03 — Slice 3 widened to "optional connectors" (`docs/optional-connectors.md`): the Figma
  connector reads only files the operator may edit (every view-only attempt failed) and is rationed
  by seat; the browser is the read-only fallback. Any standing request to students belongs in a
  supervisor's private reviewer profile, never in tracked briefs.
- 2026-12-03 — Codex diff round on 0a72b6a (`scripts/agent-review --profile final-review`, 21
  findings, 21/21 citations verified). Accepted and fixed with tests: `extracted/`/`inputs/` must be
  the round's own directories; working-doc extract names added to `check-private`; baselines confined
  to this case's `inputs/` after resolving links; round start accepts only the newest unchanged
  import; pruning only recorded media; POSIX locks probed before age, released only by their owner;
  media swapped by two renames; a retry keeps its recorded baseline; equations carry a structural
  digest; merged cells and deleted/inserted rows; resolved/reopened comments; footnotes compared;
  delivery matched to the current Markdown's source digest with per-digest history; `mark-sent`
  refuses an unreadable log and names a file only while it holds the sent bytes; the briefing limit
  counts feedback entries. Corrected rather than accepted: Drive "has no `lastCommentedTime`" (the
  connector returns it); the wording now limits what that metadata proves. Residual: a Windows
  import suspended past the lock age can be overtaken.

## Final Audit

- Review: intent round (Codex adversarial), two internal rounds (four Opus subagents) with a
  recheck, one Codex diff round on 0a72b6a (21 findings), and a recheck of its fixes (Sonnet
  subagent: 15 fixed, 6 partly); all recorded with `review-ledger`.
- Checks run on the final tree: `pants test` on `tests/test_working_doc.py`, `tests/test_delivery.py`,
  `tests/test_supervisor_packets.py`, `tests/test_review_pipeline_orchestration.py`,
  `tests/test_input_provenance.py`, `tests/test_workflow_python_contracts.py`,
  `tests/test_case_doctor_summary.py`, `tests/test_operation_log.py`, `tests/test_plan_contract.py`,
  `tests/test_rag_case_mirror.py`, `tests/test_check_private.py`; smokes `review-round-start`,
  `supervisor-packets`, `case-doctor`, `prepare-review-round`, `bootstrap-case`, `render-feedback`,
  `private`; `pants lint` on the touched modules; `scripts/check-scripts`, `scripts/check-private`,
  `git diff --check`; scoped Omen complexity on the new modules.
- Not run: native Windows execution of the new launchers (covered by the existing `TODO.md` P0
  item); no real round has used the commands yet.
- Residual risks: equations are compared by a structural digest, not rendered; vertically merged
  table cells are not positioned; a send recorded only by digest names no file when no current file
  holds those bytes; an automatic baseline is not re-checked against its recorded digest; a Windows
  import suspended past the lock age can be overtaken; a POSIX lock whose PID was recycled needs a
  manual delete (the message says so).
- Deferred to `TODO.md`: closed-round manifests going stale after later operator actions;
  a fresh role review for comment-only revisions.
- Archived: yes.
