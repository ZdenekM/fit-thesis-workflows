---
name: thesis-literature-citation-review
description: Review BP/DP cited literature for relevance, claim support, accessible source evidence, and defensible use in supervisor or opponent workflows.
---

# Thesis Literature Citation Review

Command routing: treat `scripts/<tool>` examples below as logical workflow
command names. On Windows, use the packaged
`dist\workflow-tools\bin\<tool>.cmd` or `.ps1` launcher from `README.md`; do
not run or click extensionless `scripts/<tool>` files.

Use this skill when a supervisor or opponent workflow needs a deeper look at
whether cited literature is relevant and used defensibly. The output is
internal/operator evidence, not student-facing prose by default.

## Inputs

Use the active round unless the user specifies another:

```text
cases/<case-id>/rounds/<round-id>/
  notes/assignment.md
  notes/supervisor-intake.md or notes/opponent-intake.md
  notes/round-notes.md
  inputs/
  extracted/
  work/
  outputs/
```

Use the submitted thesis PDF text as the authoritative rendered evidence for
what the thesis actually cites and claims. Use LaTeX sources and `.bib` files to
resolve citation keys, metadata, exact snippets, or mismatches against the
rendered PDF. Mark `.bib` entries that do not appear in the submitted PDF as
source-only, not as cited thesis literature. Also use assignment notes, reviewer
profile preferences, and any user-provided source PDFs. Publicly accessible
paper PDFs and metadata may be saved only inside the ignored round workspace,
for example `work/literature/`. Check the shared literature library first
(`cases/README.md` `## Literature Library`). When it already holds a source,
copy its `paper.pdf` into `work/literature/` instead of downloading it again.
Its notes are a starting point, but a `pdf_read` status means this round read
the copy for the claims it checks. Sources this round fetched new are added to
the library by the parent session, not by the reviewer role.

## Process

1. Use the required role agents and independent review for the requested workflow; no separate agent-use confirmation is needed.
2. Resolve the active case and round. Record whether the review is for supervisor/student-facing downstream use, opponent/internal-only use, or a standalone operator check. For supervisor/student-facing use, run `scripts/check-supervisor-ready <case-id> [round-id]` unless fresh output from that command is already in context. For opponent/internal-only use, run `scripts/check-round-ready <case-id> [round-id]`.
3. Start from role packets, current-evidence snapshots, reuse-index decisions, and existing literature/citation evidence when present. Collect bibliography entries and in-text citations from the submitted PDF text first. Use `.bib` files and LaTeX sources to resolve keys, metadata, and exact source locations, or to flag source/PDF mismatches. Keep a source map from citation key or title to thesis locations and claims it appears to support.
4. Triage citations before external lookup. Select only key or suspicious items: sources central to the assignment, thesis method, thesis conclusions, or report-grade claims; citations with metadata/title-claim mismatch; sources used for contested quantitative or state-of-the-art claims; and thin or inaccessible entries that materially affect a finding. Do not attempt to download every bibliography item by default.
5. For the selected items, resolve sources using legal/public metadata and PDFs where available. Use available web/search/download tooling for this step when the environment permits it; if network or tooling is unavailable, record that as a blocked acquisition limitation for the selected citation. Prefer DOI, arXiv, publisher pages, project pages, open repositories, and user-provided PDFs. Do not bypass paywalls or imply access to unavailable sources. A paywall is not a terminal state: the operator is typically a supervisor or opponent with institutional access, so name the unreachable sources and ask for them rather than silently narrowing the review to what is freely downloadable. Ask once, with enough bibliographic detail to fetch each item (title, authors, venue, year, DOI or stable link) and with the blocked items ranked by how much the review needs them. Record operator-supplied items with an `operator_supplied` attempt.
6. Record the triage and source-resolution evidence in `work/literature/source_acquisition.json` using schema version `literature-source-acquisition-v1`. The artifact must include `source_refs` and matching `source_sha256` hashes for the thesis/bibliography inputs used for triage. Do not cite generated role packets or aggregate current-evidence snapshots as source refs; packets are handoff prompts, and snapshots can create hash cycles. Each citation record must state whether it was selected, why, thesis refs, source attempts, acquisition status, cached local refs under `work/literature/` when a PDF/full text was read, and what claim support was checked. If no citation is selected, record `no_selected_sources_rationale`; a blanket "no local PDFs were available" limitation is not enough.
7. For PDFs, use `pdftotext` extracts as the default evidence. Use `pdf-reader-mcp` only for targeted metadata, page ranges, page counts, figures/tables, equations, or layout-sensitive checks; if unavailable, record the limitation.
8. Classify each important citation:
   - relevant and used appropriately,
   - relevant but underused or weakly connected to the thesis claim,
   - only partially relevant,
   - bibliographic/metadata issue,
   - inaccessible or not verifiable from current inputs,
   - potentially missing literature area.
9. For supervisor mode, suggest better use of already cited work and, only when there is a clear gap, candidate new literature areas or sources. Keep suggestions actionable and phase-appropriate.
10. For opponent mode, limit conclusions to relevance, defensibility, citation quality, and support for claims already made. Do not coach the student toward new literature except as a reportable missing-area risk.
11. Keep downloaded PDFs, metadata cache, and working notes inside `work/literature/` or another ignored case path; the shared library under `cases/_literature/` is the one cross-case exception.

## Evidence Rules

- Important negative claims must cite thesis location plus source evidence or missing-source evidence.
- Do not claim to have read a source when only metadata or an abstract was available.
- Do not equate inaccessible with irrelevant.
- Do not leave source acquisition as manual work for selected key/suspicious citations unless access is blocked, the operator disables external lookup, or the limitation is explicitly recorded in `work/literature/source_acquisition.json`.
- A negative search result ("no dataset", "no paper measured X") is scoped to the queries that
  produced it. Before it feeds any downstream artifact, reconcile it with every other evidence
  artifact of the round, such as a platform or dataset scan run by another role; a counterexample
  anywhere in the round's evidence overrides it.
- Tell the operator about EVERY source the review would use that could not be read in full,
  whatever the cause (paywall, 403, TLS or certificate failure, script-blocked publisher page) and
  whatever its selection state: discovered candidates and alternatives count as much as selected
  thesis citations. Put the complete list in the operator-facing summary, not only in
  `work/literature/source_acquisition.json`, and do not shorten it to the top few.
- Treat a blocked acquisition as an open question for the operator, not as a closed one. Free
  availability is not a selection criterion: a source selected as key or suspicious stays selected
  after a paywall stops the download, and the review says what it could not read and asks for it.
  Only record a permanent limitation once the operator has been asked and cannot supply it.
- Keep operator-supplied publisher PDFs inside `work/literature/` (and in the shared library) as operator evidence, and pass on
  the citation rather than the file. Students at the operator's institution generally hold the same
  access, so a DOI or a full reference is what a reader needs; redistributing the PDF is neither
  necessary nor what the licence covers.
- Explicitly assess currency for material citations selected for review and for new recommendations, following `docs/assignment-authoring.md` `## Literature Selection And Currency`. Judge a citation against the claim it supports; age alone is not a finding. Compare newer evidence when the field, assignment, or claim makes currency material, preserving targeted acquisition and phase-appropriate recommendations.
- When recommending new literature in supervisor mode, explain the thesis gap it would address.
- When summarizing into student-facing feedback, include only phase-appropriate action items and avoid exposing internal download/cache paths.

## Review Loop

When this artifact is generated as standalone output, it is draft evidence until a different reviewer agent checks it. A downstream synthesis review certifies only the findings it uses, not the whole standalone artifact.

After writing or revising `outputs/literature_citation_review.md`, register the
artifact through the current `work/review_role_plan.json` preset when available,
usually with `scripts/register-review-artifact <case-id> <round-id>
outputs/literature_citation_review.md --agent <producer agent>`, including
source refs, checks, limitations, and downstream synthesis use. Without `--agent` the generator is recorded as `not_recorded` and the final review wave rejects the role; the preset records the skill id, so pass no other `--role`. Then run
`scripts/init-review-manifest --run-checks <case-id> [round-id]` and record
whether the artifact is standalone final evidence or only covered by a
downstream synthesis review. Before relying on it, run
`scripts/check-literature-citation-review <case-id> [round-id]` and
`scripts/check-review-manifest --require-complete <case-id> [round-id]`.

## Agent Final Response Contract

When acting as a workflow agent, write full evidence content to the owned round
file and keep the chat final response compact. Do not paste full Markdown
artifacts that are already on disk.

Use the default handoff shape in `docs/agent-scheduling.md#subagent-handoffs`,
plus any role-specific validation status, owned output paths, and limitations
that affect parent verification.

## Model And Reasoning

Use the strongest available model with high reasoning effort for this semantic
workflow. Use the strongest available tier of whichever provider runs this role, at `xhigh` effort; see `docs/agent-scheduling.md`. Packet prompts generated for this skill must carry the
same requirement. Do not downshift to a low-cost model (a smaller Codex model or a small Claude tier) for the
first or only pass over source relevance, claim support, missing-source risk,
or downstream synthesis recommendations. Mechanical helper summaries may use
cheaper models only when validator-backed and consumed by a high-reasoning
semantic pass.

## Output

Write `outputs/literature_citation_review.md`:

```markdown
# Literature And Citation Review

## Review Scope

Mention `work/literature/source_acquisition.json`, including how many
citations were selected for targeted lookup and whether any selected source was
blocked by paywall, absence, or operator-disabled external lookup.

## Bibliography Source Map

| Citation | Thesis location / claim supported | Source status | Notes |
|---|---|---|---|

## Relevant And Well Used Sources

## Underused Or Weakly Connected Sources

| Priority | Citation | Thesis claim or section | Evidence | Recommendation |
|---|---|---|---|---|

## Missing Or Inaccessible Sources

| Citation / area | Status | What is needed | Impact |
|---|---|---|---|

## Candidate Literature Improvements

Use this section only for supervisor mode or when an opponent needs to record a
missing-area risk. Separate new-source suggestions from already-cited-source
relevance checks.

## Synthesis Handoff

- Workflow/audience:
- Use in synthesis:
- Do not overstate:
- P0/P1 anchors:
- Limitations/manual checks:
- Calibration:
- Supervisor action / opponent impact:

## Review Status

## Manual Checks
```

This artifact is internal/operator evidence. Supervisor feedback may summarize
only actionable, phase-appropriate items. Opponent materials may use it for
fairness, relevance, defensibility, and citation-quality calibration.
