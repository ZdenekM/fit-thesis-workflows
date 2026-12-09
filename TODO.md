# TODO

## P0 - Workflow Reliability

- [ ] Add native Windows runtime proof for packaged workflow launchers.
   - Keep Python as the primary command surface for workflow helpers; POSIX `scripts/*` wrappers may remain convenience entrypoints only.
   - `scripts/smoke-package-workflow-tools` proves structural generation and POSIX launcher runtime in this Linux checkout; add a real Windows cmd, PowerShell, or CI run before claiming native Windows runtime proof.
   - New or changed operator workflow commands must keep the command-surface contract in `docs/workflow-command-surface.md`: Python CLI, Pants/PEX target, generated `.cmd`/`.ps1` launchers, and targeted test or smoke coverage.
   - Include `render-feedback` and `render-brief`, the launchers that drive an external renderer: on a Windows checkout with Quarto 1.10.18+ and a round that has `outputs/feedback_student.md`, run `dist\workflow-tools\bin\render-feedback.cmd <case-id> <round-id> --draft` and open `work\feedback_student_preview.pdf`; on a topic case run `dist\workflow-tools\bin\render-brief.cmd <topic-case-id> <variant> --draft` and open `work\student_brief_<variant>_preview.pdf`. A reproducible renderer defect goes back to the shared engine (`src/thesis_review_workflow/pdf_render.py`) or the kind's module (`feedback_render.py`, `brief_render.py`); missing Quarto or a missing round is setup.
- [ ] Continue deterministic tests as workflow validators and helper contracts grow.
   - The highest-risk reliability helpers now have focused pytest coverage; keep adding pure tests for new validators, manifest/coverage rules, case-format helpers, and shared review-round closeout helpers.
   - Reuse the existing packet, wave-gate, materiality, and `work/reviews/*_review.json` approval-record tests as the pattern for future context-efficiency helpers.
   - Keep large end-to-end smoke scripts available for operator confidence, but do not make every heavy smoke part of the default fast gate.
   - Every new helper must land with focused anonymized fixtures under tracked fixture paths; never copy real `cases/` artifacts into test data.
- [ ] Implement the read-only case-data contract and migration dry-run from `plans/case_format_migration_contract_plan.md`.
   - Treat `cases/<case-id>/` layout, `case.md` metadata fields, round layout, manifests, coverage files, and reusable JSONL evidence as operator data contracts used by more than one person.
   - Start with `layout_current`, `review_ready`, and `provenance_ready` diagnostics before any write or bulk migration mode.
   - Prefer explicit migrations over long-lived compatibility branches in workflow code: normal scripts should target the current case format, while old formats are handled by migration tools and clear "needs migration" diagnostics.
   - Add a case format/version marker, or a deterministic format detector if explicit versioning is not yet present, and make `scripts/case-doctor` report current format, target format, and required migrations.
   - Add read-only diagnostics first: `scripts/check-case-format` and `scripts/migrate-case --dry-run`; defer write or bulk migration until dry-run behavior is reviewed.
   - Before landing a breaking structure change, add or update an anonymized fixture case for the old format, a smoke test proving migration to the new format, and closeout checks proving existing current-format cases still pass.
   - Document the migration in `README.md` or a focused workflow doc when it affects operators; do not silently change required case structure in a way that breaks existing local cases.
- [ ] Add reviewed write and bulk case migration controls after dry-run behavior is stable.
   - Add write-mode `scripts/migrate-case` and bulk `scripts/migrate-cases` only after the dry-run contract is reviewed against real operator needs.
   - Include `--backup`, `--case`, `--all`, and `--from/--to` style controls with explicit idempotence tests.
   - Preserve private inputs by default, avoid rewriting large binary/source artifacts unless explicitly required, and write an operator log under the ignored case workspace.
- [ ] Give the supervisor report the internal-leak check the opponent report already has.
   - `check_opponent_report.py` carries `INTERNAL_PATTERNS` for its clean export; the supervisor
     report path has no equivalent, so nothing checks official IS prose for internal leakage.
   - Measured trigger: in one confirmed report the drafting path had written its own sentence
     `Body zůstávají návrhem pro potvrzení vedoucím před přepisem do IS.` into the grading rationale,
     and the human supervisor deleted it. The skill already forbids review state in official prose;
     no checker enforced it.
   - The opponent patterns would not have caught this one either: they cover paths, hashes, artifact
     filenames and English workflow vocabulary, not a Czech process sentence our own templates emit.
   - Keep it a bounded structural check over known internal markers our templates produce, not a
     semantic reading of free text: fixed marker phrases, paths, hashes and artifact filenames only.
     Route anything requiring interpretation to the review role instead.
   - Cover both the drafted and the reviewed report artifact, and add a focused test plus a fixture
     line that would have failed before the fix.
- [ ] Make an unclosed review round visibly unclosed.
   - Measured on the completed season: three of five final supervisor-report rounds carry no
     `work/supervisor_report_confirmation.json`, so `supervisor-report-closeout` and its
     `check-supervisor-report --require-confirmation` step never ran, and one of those rounds also
     had its reviewed report edited afterwards with no recorded delta.
   - A round abandoned at the reviewed stage currently looks the same as a closed one in
     `case-doctor` and in the case tree; the operator learns nothing until a later session audits it.
   - Prefer a read-only signal over a new gate: report closeout state per round, and say which
     command would close it. Do not block ordinary work on it.
   - Recovery of a stale manifest after a legitimate late change stays owned by
     `plans/review_manifest_closeout_repair_plan.md`; this item is only about visibility of the
     never-closed case.
- [ ] Keep `config/supervisor-deadlines.tsv` current for each academic year before the thesis season starts.
   - Treat this as recurring prerequisite maintenance for supervisor readiness, not optional workflow automation.
- [ ] Make code-review reports stale when their code evidence changes.
   - The stored-hash staleness check in `review_materiality.py` visits only `NEXT_ACTION_ROLES`, which excludes `code_consistency` and `code_quality`, so a re-import of the GitHub checkout at a new commit (a changed `work/github-intake/snapshot-manifest.json`) or a re-preparation of `work/code` does not by itself require fresh code reviews.
   - Record the code evidence hash each code report was written against and require a fresh review when it differs; test a refresh from commit A to B with both reports from A still present.
- [ ] Tie each code root under `work/code` to the producer that recorded it.
   - Code refs are currently any existing `prepare-code-workspace` marker plus the GitHub snapshot manifest, so markers from an empty preparation, or a recorded checkout, can vouch for a tree copied in by hand next to them.
   - Match every code-bearing root to a prepare-manifest target or a recorded checkout, and name the unmatched ones with the command that records them.

- [ ] Re-close the supervisor-feedback rounds closed before closeouts recorded their context.
   - Rounds closed before `plans/archive/feedback_round_provenance_plan.md` Slice 4 have no attested context, so `check-review-manifest --require-complete` and `case-doctor` still judge them against current files and fail after `mark-sent`, case or profile edits, or workflow-code changes (three such sent rounds were measured on 2026-12-03).
   - A fresh `review-round-closeout` re-attests the current context, which the original review never saw; decide per round whether that is acceptable or whether the old round's errors are accepted as historical.
- [ ] Decide `covered_by_synthesis` promotion once, after sidecar replay.
   - `init-review-manifest` decides the promotion before it replays sidecars, so a producer-only sidecar can undo it; a declared non-use of internal evidence has no persisted field and could let a required role's evidence or a standalone-review file escape coverage.
   - Found by review, not observed in real rounds (none of the three measured 2026-12-08 rounds hit it); it was the Slice 7 stub of `plans/archive/feedback_round_provenance_plan.md`, dropped from that plan on 2026-12-09 (its `## Decision Log`). Needs its own design of declared non-use against required-role coverage.
- [ ] Consider starting a consultation's evidence roles during the meeting (operator decision pending).
   - Measured on the three 2026-12-08 consultation rounds: from the dictation to sendable feedback took 25-30 minutes, and the text and code roles, which read only the thesis import and repository commit the briefing pinned, started only after the dictation (`.agents/skills/thesis-supervisor-feedback/SKILL.md` step 13), finishing 10-15 minutes later.
   - Started right after the briefing they would finish while the meeting runs (estimate: 10-15 minutes less waiting). Cost: a wasted run when the meeting changes the round's scope or no feedback follows, and step 13's rule that the operator's dictation comes before any role agent would need an exception for roles that do not read it.
   - Decide with the operator first; if accepted, the role plan's waves already separate the evidence roles from calibration, synthesis and review.

## P1 - Evidence Coverage

- [ ] Finish external opponent-report supervisor postmortem learning integration.
   - Exercise the new intake/validator/skill contract on the first available supervised-student opponent reports and keep the analysis reviewed under the ignored case workspace.
   - Teach supervisor feedback/report workflows to notice reviewed postmortem learning artifacts from prior rounds without surfacing private report details by default.
   - Add closeout/promotion controls so recurring missed checks are routed to the narrowest durable owner: supervisor feedback/report skills, private reviewer profile, methodology pipeline, specialized evidence workflow, TODO, or no promotion.
   - Keep semantic classification agent/human-authored and independently reviewed; deterministic helpers may validate schemas, paths, hashes, enums, stale refs, placeholders, and review-record shape only.
- [ ] Promote large submitted-bundle inventory limits through `review-round-start`.
   - Keep the inventory contract deterministic and case-neutral: file counts, sizes, path classes, archive depth, and explicitly configured thresholds are valid; semantic conclusions about thesis/code quality still belong to review workflows.
   - Surface oversized, truncated, or hidden submitted-material inventories early enough that packet preparation and closeout do not discover them only through downstream stale-state failures.
   - Store any detailed inventory evidence under the ignored round workspace and expose only bounded manifest refs in tracked docs/tests.
- [ ] Require a fresh role review when a working-document revision changes only its comments.
   - `import-working-doc` hands the extract and change report to the reviewers, and round-level input hashes notice a new `.docx`, but no role is forced fresh when only comments changed (deferred in `plans/archive/working_document_and_delivery_plan.md`).
- [ ] Add late materiality refresh for newly discovered media, demo, quantitative, or evaluation evidence.
   - When parent-side preparation or inventory reveals new evidence classes after the first materiality pass, provide an explicit refresh path rather than silently relying on stale role-plan state.
   - Keep the refresh semantic: deterministic helpers may report new evidence classes and stale materiality support state, but must not infer thesis quality from raw free text or filenames.
   - Route refreshed requirements through existing materiality profiles, review-role plans, validators, and operation logs so closeout remains file-oriented.
- [ ] Add a student-code sandbox workflow before running submitted code.
   - Keep the default code-review mode static/read-only; executing student code must be an explicit sandboxed step with recorded scope.
   - Add a helper such as `scripts/code-sandbox` with modes for environment inspection, case-local Python venv/uv setup, and rootless container runs.
   - Store all dependency installs, caches, run logs, command transcripts, and generated files under the ignored round workspace, for example `work/sandbox/`.
   - For Python-only dependency checks, prefer a case-local venv/uv environment with `UV_CACHE_DIR`/`PIP_CACHE_DIR` inside the round workspace; classify missing or ambiguous setup as reproducibility evidence, not as implementation failure.
   - For executing unknown code, prefer rootless Podman/Docker with submitted sources mounted read-only, a separate writable run directory, non-root user, no host home, no Docker socket, no network by default, and resource/time limits.
   - Split dependency installation from execution: setup may allow network only when explicitly requested, while actual review runs should be network-off unless the assignment makes network access material.
   - Write a reusable `work/code_environment.md` or structured JSON summary that downstream code-quality and code-consistency reviewers can cite.
- [ ] Add an evidence-resolved wording pass for student-facing feedback.
   - Before writing conditional phrases such as "if the thesis/README mentions X", search the rendered PDF, README, code, tests, configs, and available notes for whether X is actually present.
   - Prefer concrete statements such as "the README mentions automated tests, but does not describe the dev/test setup" over instructions that make the student or supervisor re-check the source material.
   - Keep conditional wording only when the available evidence is genuinely missing, contradictory, or outside the provided inputs, and state that limitation explicitly.
   - Add a reviewer check that flags avoidable conditional wording in P0/P1 items and asks the synthesis/review agent to resolve it from evidence before finalizing.
- [ ] Extend visual/media intake beyond the V1 media-presence inventory.
   - Inventory PDF figures/tables, source image assets, screenshots, videos, notebooks, posters, and presentations in operator-only work artifacts.
   - Distinguish rendered-PDF evidence from source-asset evidence and record whether media content was actually inspected.
   - Route unresolved visual interpretation or result-graph quality issues to the figure/media and evaluation-claim review paths.
- [ ] Add video/demo artifact intake and lightweight review workflow for supervisor and opponent cases.
   - Include an evidence-mode matrix that separates real hardware, real data, simulation/virtual twins, static code inspection, logs, videos, and unverified claims so synthesis does not have to reconstruct this distinction repeatedly.
   - Detect assignment-required video/demo artifacts from `notes/assignment.md`, assignment PDFs, and submitted inputs; classify each artifact as required, optional, missing, present-uninspected, metadata-checked, sampled, fully watched, or not playable.
   - Add a cheap first pass for video files: file hash, duration, codec, audio presence, resolution/aspect ratio, sampled thumbnails, black-bar/crop/aspect anomalies, and obvious unreadable/silent/corrupt media signals.
   - Store reusable operator evidence in a structured artifact such as `work/media/video_inventory.jsonl` plus sampled frames under `work/media/`, and summarize reviewable conclusions in `outputs/demo_artifacts_review.md` when the demo is material.
   - Review content only as deeply as needed: sample representative timestamps by default, watch the full video only when it is short, assignment-critical, or samples reveal ambiguity; record the inspection depth explicitly.
   - Record whether the artifact shows the developed solution, only slides/general principles, setup/build/run evidence, user-test/results evidence, or cannot be assessed from available inputs.
   - Route findings into student-facing feedback or opponent materials only when actionable: missing/difficult-to-find artifact, poor export/aspect/readability/audio, mismatch with thesis claims, or missing evidence for assignment point "video".
   - Keep heavyweight media inspection optional and scoped; do not unpack large archives blindly, and do not make visual/audio content claims from mere file existence or metadata.
- [ ] Add figure/media graph and table quality checks.
   - Add figure/table quality checks for axes, units, legends, captions, source/data provenance, readability, scale, time range, and whether the text interpretation is stronger than the visual evidence.
   - For result graphs and metric tables, route unresolved quality or interpretation issues to evaluation-claim review instead of treating visual inspection as proof of metric validity.
   - Surface only actionable synthesis into supervisor/opponent feedback, such as missing axis labels, unsupported graph interpretation, or placeholder table values.

## P2 - Later Automation

- [ ] Let a private reviewer profile restyle the student-facing PDFs.
   - `render-feedback` and `render-brief` share a neutral tracked Typst template (`src/thesis_review_workflow/render/shared/typst-template.typ`); a small labelled section in `profiles/local/<profile-id>.md` could override the accent colour and the font family.
   - Content, the heading-to-block mapping and the approval gate stay non-overridable.
   - Start only when a second supervisor or the operator asks for a different look (deferred 2026-10-06 from `plans/archive/student_feedback_rendering_plan.md`).
- [ ] Close the same first-match hole in `notes/topic_intake.md`.
   - `citable_artifacts` and `supplement_line` read the first `## Citable Artifacts`, exactly as the brief and assignment readers did before `repeated_headings_in` landed. A duplicated intake body would therefore still pass `scripts/check-assignment-draft`.
   - The intake has no declared required-heading set, so this is a new contract rather than an extension of the existing rule — decide the heading set first, in `templates/topic-intake.md` and `docs/assignment-authoring.md`.
- [ ] Give a topic-proposal case real tooling.
   - `scripts/new-case` always writes `Case kind: thesis-review` and creates a round; both topic cases in this tree were hand-authored, so the case skeleton, `Variants:`, and the `work/reviews/` directory are conventions nothing enforces.
   - `scripts/extract-pdf-text` refuses to write outside `cases/<case>/rounds/<round>/extracted/`, so importing a published assignment PDF into a topic case loses the hash-bound sidecar; the first real run fell back to a bare `pdftotext` call.
   - Decide whether this is `scripts/new-case --kind topic-proposal` or a separate entrypoint, and whether the extract sidecar should follow the case rather than the round.
- [ ] Report a `##` heading inside a brief's shared body instead of silently cutting it.
   - `section_text(..., SHARED_BRIEF_HEADING, stop_pattern=r"^##\s+")` in `assignment_draft.py::brief_findings` ends the shared body at any H2, so `## Further Reading` after the last content section drops its text from every projection and no rule reports it (found by the Slice B review of `plans/archive/adopted_assignment_brief_plan.md`).
   - Decide whether the brief contract lists its allowed H1/H2 headings and reports any other, extending `stray_section_headings_in` beyond `###`.
- [ ] Give a review round its own artifact, instead of one fixed path per variant.
   - `work/reviews/assignment_review_<variant>.md` is a single path, so a second review overwrites the first and the record of what was found and fixed is lost. The first real run needed three rounds and kept them only by hand-copying to `.round1.md` / `.round2.md`.
   - Decide whether the skill should name a per-round path or an append-only artifact, then apply the same answer to the other review skills, which have the same shape.

- [ ] Make the FIT IS "komentář k zadání" part of assignment preparation.
   - FIT IS carries a free-text comment alongside a published assignment, where the supervisor puts motivation and context for students browsing topics. No workflow models it: `templates/topic-intake.md` and the bundle have no field for it, and the comments drafted so far live as ad hoc `outputs/assignment_comment.md` files in three thesis cases, outside any check or approval.
   - It is now also where the head of department's approval check sends every explanation: the points must stay a bare numbered task list (`profiles/default.md` `## Assignment Authoring Style`), so material cut from an over-long point needs this field as its home.
   - The one-page rule from the same check sends there the full version of whatever was shortened to fit the printed page, the literature included, so the field can hold more than the intake's motivation.
   - Cause worth recording: IS does not print the field into the exported assignment PDF. `cases/topic-2026-ar-object-labels/notes/published_assignment_174543.txt` is a real published export and contains no such section, so the artifact this pipeline reads cannot reveal that the field exists or is empty. It was never missed because it was never visible.
   - Measured trigger: assignment 174529 (`cases/nosal-bp-2027`) reached an assigned student with an empty comment and an empty `Literatura:`. The supervisor noticed only when starting the case.
   - The intake already authors the substance: `## Motivation` and `## Context And Starting Point` are written per topic and currently reach only the brief and the operator. Decide whether the comment is a third projection of the intake next to the assignment and the brief, or a field on the assignment output.
   - Keep the audience distinction explicit. The comment is read by students who have not taken the topic yet, the brief by the one who has; the comment must not carry supervision conventions or anything naming a particular student.
   - Whatever the shape, it needs a place in the intake, a projection rule, and a line in the authoring skill's process, so a published topic cannot silently ship without it.

- [ ] Give `templates/topic-intake.md` a home for a recorded supervision consequence.
   - A decision that deliberately moves an obligation out of the assignment fits none of the existing sections: `Rationale Only` is why the topic is worth doing, `Interpretation For The Student` goes to the brief, `Open Questions` is for unresolved items. Filed under `### Assessable As An Assignment Point` it is owed a point it must never receive, and a future re-render could pull the obligation back in.
   - Two reviews of the first real topic asked for this independently.
- [ ] Re-derive the worked example in `docs/assignment-authoring.md` `## Where A Success Criterion Lands`.
   - It uses the out-of-seam enumeration criterion as its example of one that "fit no assignment point's style at all". The first real run split that criterion cleanly: the obligation half became an assignment point and the "zero is not required" half stayed in the brief. The example is now weaker than the case it was drawn from.

- [ ] Give the Codex reviewer a Serena it can actually start under `scripts/agent-review`.
   - Four reviews in one session ended `needs_human` because Serena was unreachable in the reviewer sandbox, so the verification step never ran and the review reported only what it could read.
   - Cause: `~/.codex/config.toml` configures Serena as a **stdio** server launched with `uvx --from git+...`, which cannot start under `codex exec --ephemeral --sandbox read-only`; the workstation already runs Serena as HTTP bridges on 127.0.0.1:8766-8770.
   - Point the Codex entry at the repo's HTTP bridge instead of stdio, which also matches the workstation rule against per-client stdio Serena, then re-run one review to confirm the verification step completes.

- [ ] Audit reviewer-profile and operator-calibration application contracts for the rest of the pipeline after opponent-report V1 lands.
   - Start with supervisor reports, then decide whether supervisor feedback, opponent materials, and final artifact review outputs need similar explicit applied-preference artifacts or only clearer packet/review instructions.
   - Do not assume `work/report_calibration_basis.json` should become a generic artifact automatically; compare workflow-specific traces, confirmation gates, review loops, and privacy boundaries first.
   - Keep semantic preference selection in authorized human/agent review and keep deterministic helpers limited to structured values, hashes, paths, allowed enums, and stale-input checks.
- [ ] Revisit supervisor/opponent calibration convergence after both V1 workflows are exercised.
   - Keep the current supervisor-report calibration private, optional, hash-bound, and supervisor-specific until there is evidence that a generic reviewer-report calibration subsystem would simplify rather than blur the workflows.
   - Compare artifact names, schemas, anti-overfit review, and applicability/advisory behavior before merging the concepts.
- [ ] Add IS export and feedback-history extraction helpers after supervisor-report Markdown and review semantics stay stable.
   - Start from the reviewed Markdown/report trace boundary, not from raw free-text scraping.
   - Use explicit structured feedback-history summaries first; avoid routing, readiness, or wording decisions based on brittle raw-text heuristics.
- [ ] Add advanced typography/formal review automation after V1 proves useful.
   - Use precise PDF layout evidence such as `pdftotext -bbox` or `pdf-reader-mcp` for exact rendered line positions instead of relying only on `pdftotext -layout`.
   - Offer LaTeX patch suggestions only when explicitly requested; keep the default workflow read-only and student-owned.
   - Consider local LanguageTool/Vale-style grammar and prose linting for Czech and English after the narrow typography workflow stays stable.
   - Add deeper style checks for units, percentages, abbreviations, quote consistency, and anglicisms only where they can be calibrated by thesis language and phase.
- [ ] Expand GitHub code intake beyond the light V1.
   - Add manifest-driven import from `inputs/github/code-manifest.yml` with multiple repositories, multiple PRs, and explicit PR relations such as independent, depends-on, follow-up, split-from, and supersedes.
   - Add a dedicated `outputs/pr_contribution_review.md` workflow for deeper upstream PR contribution analysis after `outputs/github_code_intake.md` proves useful.
   - Prefer GitHub MCP/App structured reads for resolved review-thread state, linked issues, and richer CI/action metadata when available; keep `gh` as deterministic export fallback.
   - Add base/head/merge workspace views for each PR and compare submitted archives against GitHub snapshots when both are available.
   - Auto-slice large PRs by commits, directories, APIs, tests, docs, generated files, and runtime subsystems, but keep upstream baseline separate from student-owned changes.
   - Add a focused validator for `outputs/github_code_intake.md` once the evidence shape stabilizes.
- [ ] Add optional literature-source collection automation.
   - Add a helper such as `scripts/collect-literature-sources` for DOI/arXiv/open metadata resolution.
   - Evaluate GROBID-style PDF reference extraction for bibliography/source maps, but keep extraction confidence explicit.
   - Query public metadata APIs such as Crossref and OpenAlex for DOI/source metadata, citation availability, retraction/open-access signals, and source disambiguation.
   - Consider Zotero-compatible import/export formats such as BibTeX/RIS/CSL JSON for operator handoff.
   - Keep downloaded papers, metadata cache, and derived evidence inside the ignored case workspace.
   - Preserve the manual `thesis-literature-citation-review` workflow as the source of judgment.
- [ ] Stop `prepare-code-workspace --refresh` from silently deleting an imported GitHub checkout.
   - `--refresh` replaces the whole `work/code` workspace, and `import-github-code` checks repositories out into that same directory without a prepare manifest, so a refresh run removes a checkout it never prepared and leaves the round with no code evidence.
   - Either skip workspace roots that no prepare manifest claims, or refuse the refresh with a message naming the checkout, rather than reporting success after removing evidence.
- [ ] Decide whether `case-doctor` should report a supervisor-deadline failure on an opponent round.
   - `scripts/smoke-bootstrap-case` bootstraps an opponent case with `--work-type unknown`, and the diagnostic then prints FAIL lines for `supervisor-deadline` and `check-supervisor-ready` plus two matching warnings, although `AGENTS.md` states supervisor deadline calibration does not apply to opponent reports.
   - Either scope those gates to the feedback track in the diagnostic output, or state in the output why a gate that does not apply is still reported, so an operator reading an opponent snapshot is not told something is broken when nothing is.
