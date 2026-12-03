# Working Document And Delivery Plan
Status: in_progress
Created: 2026-12-03

## Start Here

State: Slice 1 is being implemented; Slices 2 and 3 are planned.

Next action: finish Slice 1 (`import-working-doc`, the `working_document` round material), run its
Verification block and an internal review round, then commit.

Do not read: the operator transcripts this plan was derived from; the Audit Base carries what
matters from them.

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

Status: in_progress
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
- `tests/test_working_doc.py`, `tests/test_import_working_doc.py`, tests touching round start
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
- `pants test tests/test_working_doc.py tests/test_import_working_doc.py`
- `pants test` on the round-start test module the change touches
- `scripts/check-scripts`, `scripts/check-private`, `git diff --check`
- `pants run scripts:omen -- complexity --focus src/thesis_review_workflow/working_doc.py`
- one read-only extractor run on a real exported docx into a scratch directory

### Slice 2 - Record what reached the student

Status: planned
Proposed commit message: Record feedback delivery and show it in case-doctor and the feedback index
Why: whether a rendered artifact reached the student lives only in the operator's memory, and a
later round may hold the student to feedback they never received.
Expected paths:
- `src/thesis_review_workflow/cli/mark_sent.py`, `scripts/mark-sent`, BUILD and command registry
- `src/thesis_review_workflow/delivery.py`
- `src/thesis_review_workflow/cli/case_doctor.py`, `src/thesis_review_workflow/cli/import_round.py`
- `.agents/skills/thesis-supervisor-feedback/SKILL.md`, `docs/operator-reference.md`
- `tests/test_delivery.py`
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

### Slice 3 - Optional Google Workspace connectors

Charter form: stub
Objective: document Drive/Docs export and Calendar consultation bookings as an optional source;
the agent recommends enabling them once and falls back to the manual download.
Boundary: no workflow script calls a connector; nothing depends on them.
Serves: `## Goal`, the connector half.

## Progress

- 2026-12-03 — Plan written after the intent review; Slice 1 started.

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

## Final Audit

Pending.
