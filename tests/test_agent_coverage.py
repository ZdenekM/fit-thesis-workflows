import json
from pathlib import Path
from typing import cast

from thesis_review_workflow import agent_coverage, review_manifest
from thesis_review_workflow.cli import register_review_artifact
from thesis_review_workflow.theses_similarity import (
    THESES_SIMILARITY_ASSESSMENT_REL,
    THESES_SIMILARITY_EXTRACTED_TEXT_REL,
    THESES_SIMILARITY_INTAKE_REL,
    THESES_SIMILARITY_REPORT_REL,
    THESES_SIMILARITY_REVIEW_APPROVAL_REL,
    THESES_SIMILARITY_REVIEW_REL,
    THESES_SIMILARITY_SILENT_USED_FINDINGS,
)


def write_prepared_code_workspace(round_dir: Path) -> None:
    """Write what a real prepare-code-workspace run leaves behind.

    The report alone is written by a run that prepared nothing, so it is not evidence of
    code on its own; the manifest's recorded sources are what materiality and the
    code-bearing contract read.
    """

    workspace = round_dir / "work" / "code"
    workspace.mkdir(parents=True, exist_ok=True)
    (round_dir / "work" / "code_workspace.md").write_text("Prepared code root.\n", encoding="utf-8")
    (workspace / ".prepare-code-workspace-manifest.json").write_text(
        json.dumps(
            {
                "schema": "prepare-code-workspace-manifest-v1",
                "sources": {"inputs/src.zip": {"target": "work/code/src", "fingerprint": "a"}},
            }
        ),
        encoding="utf-8",
    )


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def make_final_round(tmp_path: Path) -> Path:
    round_dir = tmp_path / "repo" / "cases" / "case-a" / "rounds" / "round-a"
    final_output = round_dir / "outputs" / "feedback_student.md"
    final_output.parent.mkdir(parents=True)
    final_output.write_text("# Feedback\n", encoding="utf-8")
    return round_dir


def make_generator_round(tmp_path: Path) -> Path:
    round_dir = make_final_round(tmp_path)
    for final_output in agent_coverage.FINAL_OUTPUTS:
        (round_dir / final_output).touch()
    for rel_path in (
        "inputs/code/example.py",
        "inputs/github/repository.json",
        "inputs/media/figure.png",
        "notes/literature.md",
        THESES_SIMILARITY_REPORT_REL,
    ):
        path = round_dir / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    write_json(round_dir / agent_coverage.QUANTITATIVE_CLAIMS_REL, {})
    return round_dir


def generator_specs(round_dir: Path) -> list[agent_coverage.RoleSpec]:
    return [
        spec
        for spec in agent_coverage.inferred_role_specs(round_dir, {}).values()
        if spec.coverage_kind == "generator" and spec.evidence_path != THESES_SIMILARITY_ASSESSMENT_REL
    ]


def test_cli_registration_records_each_generator_role(tmp_path: Path, monkeypatch) -> None:
    round_dir = make_generator_round(tmp_path)
    monkeypatch.setattr(register_review_artifact, "repo_root", lambda: tmp_path / "repo")
    specs = generator_specs(round_dir)
    expected_roles = {
        "code_consistency",
        "code_quality",
        "github_intake",
        "quantitative_claims",
        "theses_similarity",
        "figure_media",
        "literature_citation",
        "typography_formal",
    }
    assert expected_roles <= {spec.role for spec in specs}

    failures = []
    for spec in specs:
        path = round_dir / spec.evidence_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
        args = ["case-a", "round-a", spec.evidence_path, "--agent", "producer-a"]
        for target in spec.required_for:
            args.extend(["--feeds", target])
        result = register_review_artifact.main(args)
        if result:
            failures.append(f"{spec.role}: registration returned {result}")
            continue
        manifest = review_manifest.load_manifest(round_dir / review_manifest.MANIFEST_REL)
        artifact = agent_coverage.artifact_by_path(manifest).get(spec.evidence_path, {})
        if spec.skill not in artifact.get("skills", []):
            failures.append(f"{spec.role}: missing skill {spec.skill} in {spec.evidence_path}")
        if artifact.get("feeds") != list(spec.required_for):
            failures.append(f"{spec.role}: unexpected feeds {artifact.get('feeds')!r}")
        covered_by = artifact.get("independent_review", {}).get("covered_by_artifact")
        if spec.required_for and covered_by != spec.required_for[0]:
            failures.append(f"{spec.role}: expected coverage by {spec.required_for[0]}")
        role, agent = agent_coverage.first_recorded_generator(artifact)
        if role == "not_recorded" or not agent_coverage.role_label_matches(role, spec) or agent != "producer-a":
            failures.append(f"{spec.role}: unexpected generator role={role!r}, agent={agent!r}")
    assert not failures, "\n".join(failures)


def test_cli_reselects_quantitative_claims_without_changing_registration(tmp_path: Path, monkeypatch) -> None:
    round_dir = make_final_round(tmp_path)
    monkeypatch.setattr(register_review_artifact, "repo_root", lambda: tmp_path / "repo")
    evidence = agent_coverage.QUANTITATIVE_CLAIMS_REL
    target = "outputs/feedback_student.md"
    args = ["case-a", "round-a", evidence]
    manifest_path = round_dir / review_manifest.MANIFEST_REL
    write_json(round_dir / evidence, {"claims": ["Q1"]})
    registration = [*args, "--feeds", target, "--agent", "quant-agent", "--used-findings", "Q1"]
    assert register_review_artifact.main(registration) == 0
    record = review_manifest.load_manifest(manifest_path)["supporting_work_artifacts"][0]
    assert record["role"] == "thesis-quantitative-claims-review"
    assert record["agent"] == "quant-agent"
    assert record["review_scope"] == "covered_by_synthesis"
    assert record["feeds"] == [target]
    assert record["independent_review"]["covered_by_artifact"] == target
    assert record["independent_review"]["status"] == "not_required"

    write_json(round_dir / evidence, {"claims": ["Q2"]})
    assert register_review_artifact.main([*args, "--used-findings", "Q2"]) == 0
    current_hash = agent_coverage.sha256_file(round_dir / evidence)
    record["artifact_sha256"] = current_hash
    record["independent_review"].update(used_findings="Q2", evidence_hash=current_hash)
    assert review_manifest.load_manifest(manifest_path)["supporting_work_artifacts"] == [record]

    assert register_review_artifact.main([*args, "--review-status", "draft"]) == 0
    record["independent_review"]["status"] = "draft"
    assert review_manifest.load_manifest(manifest_path)["supporting_work_artifacts"] == [record]


def test_cli_feeds_on_existing_internal_record_upgrades_coverage(tmp_path: Path, monkeypatch) -> None:
    round_dir = make_final_round(tmp_path)
    monkeypatch.setattr(register_review_artifact, "repo_root", lambda: tmp_path / "repo")
    evidence = agent_coverage.QUANTITATIVE_CLAIMS_REL
    target = "outputs/feedback_student.md"
    args = ["case-a", "round-a", evidence]
    manifest_path = round_dir / review_manifest.MANIFEST_REL
    write_json(round_dir / evidence, {"claims": ["Q1"]})
    assert register_review_artifact.main([*args, "--agent", "quant-agent"]) == 0
    record = review_manifest.load_manifest(manifest_path)["supporting_work_artifacts"][0]
    assert record["review_scope"] == "internal_only"

    assert register_review_artifact.main([*args, "--feeds", target, "--used-findings", "Q1"]) == 0
    record = review_manifest.load_manifest(manifest_path)["supporting_work_artifacts"][0]
    assert record["review_scope"] == "covered_by_synthesis"
    assert record["feeds"] == [target]
    assert record["independent_review"]["covered_by_artifact"] == target
    assert record["independent_review"]["status"] == "not_required"
    assert record["agent"] == "quant-agent"


def make_opponent_final_round(tmp_path: Path) -> Path:
    round_dir = tmp_path / "repo" / "cases" / "case-a" / "rounds" / "round-a"
    final_output = round_dir / "outputs" / "oponent_podklady_revidovane.md"
    final_output.parent.mkdir(parents=True)
    final_output.write_text("# Opponent Materials\n", encoding="utf-8")
    return round_dir


def make_supervisor_report_final_round(tmp_path: Path) -> Path:
    round_dir = tmp_path / "repo" / "cases" / "case-a" / "rounds" / "round-a"
    final_output = round_dir / "outputs" / "vedouci_posudek_revidovany.md"
    final_output.parent.mkdir(parents=True)
    final_output.write_text("# Supervisor Report\n", encoding="utf-8")
    return round_dir


def reviewed_feedback_artifact(round_dir: Path) -> dict[str, object]:
    final_output = round_dir / "outputs" / "feedback_student.md"
    final_hash = agent_coverage.sha256_file(final_output)
    return {
        "path": "outputs/feedback_student.md",
        "artifact_sha256": final_hash,
        "skills": ["thesis-supervisor-feedback-review"],
        "generated_by": [{"role": "thesis-supervisor-feedback-review", "agent": "reviewer-a"}],
        "independent_review": {
            "reviewer_role": "thesis-supervisor-feedback-review",
            "reviewer_agent": "reviewer-b",
            "reviewed_hash": final_hash,
        },
    }


def reviewed_supervisor_report_artifact(round_dir: Path) -> dict[str, object]:
    final_output = round_dir / "outputs" / "vedouci_posudek_revidovany.md"
    final_hash = agent_coverage.sha256_file(final_output)
    return {
        "path": "outputs/vedouci_posudek_revidovany.md",
        "artifact_sha256": final_hash,
        "skills": ["thesis-supervisor-report-review"],
        "generated_by": [{"role": "thesis-supervisor-report-review", "agent": "reviewer-a"}],
        "independent_review": {
            "status": "reviewed",
            "reviewer_role": "thesis-supervisor-report-review",
            "reviewer_agent": "reviewer-b",
            "reviewed_hash": final_hash,
        },
    }


def reviewed_opponent_materials_artifact(round_dir: Path) -> dict[str, object]:
    final_output = round_dir / "outputs" / "oponent_podklady_revidovane.md"
    final_hash = agent_coverage.sha256_file(final_output)
    return {
        "path": "outputs/oponent_podklady_revidovane.md",
        "artifact_sha256": final_hash,
        "skills": ["thesis-opponent-materials-review"],
        "generated_by": [{"role": "thesis-opponent-materials-review", "agent": "reviewer-a"}],
        "independent_review": {
            "status": "reviewed",
            "reviewer_role": "thesis-opponent-materials-review",
            "reviewer_agent": "reviewer-b",
            "reviewed_hash": final_hash,
        },
    }


def write_silent_theses_similarity_assessment(
    round_dir: Path,
    *,
    category: str = "no_material_concern",
    synthesis_action: str = "silent",
    requires_reviewer_verification: bool = False,
) -> str:
    for rel_path, content in (
        (THESES_SIMILARITY_REPORT_REL, b"%PDF synthetic\n"),
        (THESES_SIMILARITY_EXTRACTED_TEXT_REL, b"Extracted similarity text.\n"),
        (THESES_SIMILARITY_INTAKE_REL, b'{"matched_passages": [{"passage_id": "passage-1"}]}\n'),
    ):
        path = round_dir / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    refs = [THESES_SIMILARITY_REPORT_REL, THESES_SIMILARITY_EXTRACTED_TEXT_REL, THESES_SIMILARITY_INTAKE_REL]
    write_json(
        round_dir / THESES_SIMILARITY_ASSESSMENT_REL,
        {
            "schema_version": "theses-similarity-assessment-v1",
            "case_id": "case-a",
            "round_id": "round-a",
            "generated_at": "2026-05-12T00:00:00Z",
            "producer_type": "agent",
            "producer_role": "thesis-theses-similarity-review",
            "producer_agent": "agent-sim",
            "authorization_note": "Authorized in current request.",
            "source_refs": refs,
            "source_sha256": {ref: agent_coverage.sha256_file(round_dir / ref) for ref in refs},
            "current_submission_match": "matched",
            "judgments": [
                {
                    "judgment_id": "S1",
                    "source_ids": [1],
                    "passage_refs": [f"{THESES_SIMILARITY_INTAKE_REL}#passage-1"],
                    "basis_refs": [THESES_SIMILARITY_INTAKE_REL],
                    "category": category,
                    "rationale": "Synthetic structured similarity judgment.",
                    "confidence": "high",
                    "evidence_refs": [THESES_SIMILARITY_EXTRACTED_TEXT_REL],
                    "synthesis_action": synthesis_action,
                    "requires_reviewer_verification": requires_reviewer_verification,
                    "limitations": [],
                }
            ],
            "limitations": [],
        },
    )
    return agent_coverage.sha256_file(round_dir / THESES_SIMILARITY_ASSESSMENT_REL)


def test_agent_coverage_uses_supporting_quantitative_claims_artifact(tmp_path: Path) -> None:
    round_dir = make_final_round(tmp_path)
    thesis_text = round_dir / "extracted" / "thesis.txt"
    quantitative = round_dir / "work" / "quantitative_claims.json"
    thesis_text.parent.mkdir(parents=True)
    quantitative.parent.mkdir(parents=True)
    thesis_text.write_text("Metric claim.\n", encoding="utf-8")
    quantitative.write_text(
        json.dumps(
            {
                "schema_version": "quantitative-claims-v1",
                "case_id": "case-a",
                "round_id": "round-a",
                "generated_at": "2026-05-11T00:00:00Z",
                "producer_type": "agent",
                "producer_role": "quantitative-claims-reviewer",
                "producer_agent": "agent-q",
                "authorization_note": "Authorized in current request.",
                "source_refs": ["extracted/thesis.txt"],
                "claims": [
                    {
                        "claim_id": "Q1",
                        "summary": "Reported metric needs context.",
                        "kind": "metric",
                        "status": "needs_context",
                        "unit": "not_verifiable",
                        "baseline_status": "missing",
                        "practical_context": "weak",
                        "scale_context": "Metric scale is not verifiable from the available evidence.",
                        "sample_context": "Sample size is not verifiable from the available evidence.",
                        "practical_magnitude": "Practical magnitude is not verifiable from the available evidence.",
                        "overclaim_risk": "moderate",
                        "reproducibility_refs": [],
                        "evidence_refs": ["extracted/thesis.txt"],
                        "requires_reviewer_verification": True,
                    }
                ],
                "limitations": [],
            }
        )
        + "\n",
        encoding="utf-8",
    )
    quantitative_hash = agent_coverage.sha256_file(quantitative)
    manifest = {
        "inputs": [],
        "supporting_work_artifacts": [
            {
                "path": "work/quantitative_claims.json",
                "kind": "structured_data",
                "artifact_sha256": quantitative_hash,
                "schema_version": "quantitative-claims-v1",
                "producer_role": "quantitative-claims-reviewer",
                "producer_agent": "agent-q",
            }
        ],
        "artifacts": [reviewed_feedback_artifact(round_dir)],
    }

    specs = agent_coverage.inferred_role_specs(round_dir, manifest)
    coverage = agent_coverage.build_coverage("case-a", "round-a", round_dir, manifest)
    assert coverage is not None
    coverage["roles"].append(
        {
            "role": "not_material_side_role",
            "status": "not_applicable",
            "coverage_required": False,
            "fresh_review_required": False,
            "coverage_satisfied_by": "current_handoff",
            "trigger": "synthetic trailing not-applicable role",
            "required_for": [],
            "output_evidence": [],
        }
    )
    errors, warnings = agent_coverage.validate_coverage(coverage, manifest, "case-a", "round-a", round_dir)

    assert specs["quantitative_claims"].skill == "thesis-quantitative-claims-review"
    assert coverage is not None
    role = next(item for item in coverage["roles"] if item["role"] == "quantitative_claims")
    assert role["output_evidence"] == ["work/quantitative_claims.json"]
    assert role["generator_role"] == "quantitative-claims-reviewer"
    assert role["generator_agent"] == "agent-q"
    assert errors == []
    assert warnings == []

    supporting_records = cast(list[dict[str, object]], manifest["supporting_work_artifacts"])
    human_supporting = [dict(supporting_records[0])]
    human_supporting[0]["producer_type"] = "human"
    human_supporting[0]["producer_agent"] = None
    human_manifest = {**manifest, "supporting_work_artifacts": human_supporting}
    human_coverage = agent_coverage.build_coverage("case-a", "round-a", round_dir, human_manifest)
    assert human_coverage is not None
    human_errors, human_warnings = agent_coverage.validate_coverage(
        human_coverage,
        human_manifest,
        "case-a",
        "round-a",
        round_dir,
    )
    human_role = next(item for item in human_coverage["roles"] if item["role"] == "quantitative_claims")

    assert human_role["generator_agent"] == "human_reviewer"
    assert human_errors == []
    assert human_warnings == []


def test_agent_coverage_rejects_omen_unavailable_as_code_quality_role_block(tmp_path: Path) -> None:
    round_dir = make_final_round(tmp_path)
    write_prepared_code_workspace(round_dir)
    manifest = {"inputs": [], "supporting_work_artifacts": [], "artifacts": [reviewed_feedback_artifact(round_dir)]}
    coverage = agent_coverage.build_coverage("case-a", "round-a", round_dir, manifest)
    assert coverage is not None
    roles = cast(list[dict[str, object]], coverage["roles"])
    code_quality = next(item for item in roles if item["role"] == "code_quality")
    code_quality["status"] = "blocked"
    code_quality["typed_limitation"] = {
        "role": "code_quality",
        "type": "unavailable_tool",
        "tool": "omen",
        "trigger": code_quality["trigger"],
        "required_for": code_quality["required_for"],
        "description": "Omen was unavailable in the operator environment.",
    }

    errors, _warnings = agent_coverage.validate_coverage(coverage, manifest, "case-a", "round-a", round_dir)

    assert any("Omen is optional advisory evidence" in error for error in errors)


def test_agent_coverage_requires_explicit_omen_tool_for_optional_tool_block(tmp_path: Path) -> None:
    round_dir = make_final_round(tmp_path)
    write_prepared_code_workspace(round_dir)
    manifest = {"inputs": [], "supporting_work_artifacts": [], "artifacts": [reviewed_feedback_artifact(round_dir)]}
    coverage = agent_coverage.build_coverage("case-a", "round-a", round_dir, manifest)
    assert coverage is not None
    roles = cast(list[dict[str, object]], coverage["roles"])
    code_quality = next(item for item in roles if item["role"] == "code_quality")
    code_quality["status"] = "blocked"
    code_quality["typed_limitation"] = {
        "role": "code_quality",
        "type": "unavailable_tool",
        "trigger": code_quality["trigger"],
        "required_for": code_quality["required_for"],
        "description": "Omen was mentioned in notes, but the blocking evidence is a missing submitted source zip.",
    }

    errors, _warnings = agent_coverage.validate_coverage(coverage, manifest, "case-a", "round-a", round_dir)

    assert all("Omen is optional advisory evidence" not in error for error in errors)


def test_declared_early_phase_drops_the_deferred_role_specs(tmp_path: Path) -> None:
    """A declared early round must not be required to produce what materiality deferred.

    Without this, declaring the phase makes a round that would have closed fail
    `check-agent-coverage`: materiality plans no figure/media role while coverage still
    demands its output.
    """
    round_dir = make_final_round(tmp_path)
    media = round_dir / "work" / "figure_media"
    media.mkdir(parents=True)
    (media / "figure-01.png").write_bytes(b"\x89PNG synthetic")
    manifest = {"inputs": [], "supporting_work_artifacts": [], "artifacts": [reviewed_feedback_artifact(round_dir)]}

    assert "figure_media" in agent_coverage.inferred_role_specs(round_dir, manifest)

    trace = round_dir / "work" / "review_run_trace.json"
    trace.write_text(json.dumps({"review_phase": "early"}), encoding="utf-8")

    assert "figure_media" not in agent_coverage.inferred_role_specs(round_dir, manifest)


def test_declared_early_phase_still_requires_a_literature_review_that_already_exists(tmp_path: Path) -> None:
    round_dir = make_final_round(tmp_path)
    (round_dir / "outputs" / "literature_citation_review.md").write_text("# lit\n", encoding="utf-8")
    (round_dir / "work").mkdir(exist_ok=True)
    (round_dir / "work" / "review_run_trace.json").write_text(json.dumps({"review_phase": "early"}), encoding="utf-8")
    manifest = {"inputs": [], "supporting_work_artifacts": [], "artifacts": [reviewed_feedback_artifact(round_dir)]}

    specs = agent_coverage.inferred_role_specs(round_dir, manifest)

    assert "literature_citation" in specs


def test_agent_coverage_requires_theses_similarity_review_for_final_outputs(tmp_path: Path) -> None:
    round_dir = make_final_round(tmp_path)
    theses_review = round_dir / THESES_SIMILARITY_REVIEW_REL
    report = round_dir / THESES_SIMILARITY_REPORT_REL
    theses_review.parent.mkdir(parents=True, exist_ok=True)
    report.parent.mkdir(parents=True)
    theses_review.write_text("# Theses.cz Similarity Review\n", encoding="utf-8")
    report.write_bytes(b"%PDF synthetic\n")
    theses_hash = agent_coverage.sha256_file(theses_review)
    manifest = {
        "inputs": [{"path": THESES_SIMILARITY_REPORT_REL, "kind": "pdf"}],
        "supporting_work_artifacts": [],
        "artifacts": [
            reviewed_feedback_artifact(round_dir),
            {
                "path": THESES_SIMILARITY_REVIEW_REL,
                "artifact_sha256": theses_hash,
                "skills": ["thesis-theses-similarity-review"],
                "generated_by": [{"role": "thesis-theses-similarity-review", "agent": "agent-sim"}],
                "independent_review": {"status": "not_recorded"},
            },
        ],
    }

    specs = agent_coverage.inferred_role_specs(round_dir, manifest)
    coverage = agent_coverage.build_coverage("case-a", "round-a", round_dir, manifest)
    assert coverage is not None
    coverage["roles"].append(
        {
            "role": "not_material_side_role",
            "status": "not_applicable",
            "coverage_required": False,
            "fresh_review_required": False,
            "coverage_satisfied_by": "current_handoff",
            "trigger": "synthetic trailing not-applicable role",
            "required_for": [],
            "output_evidence": [],
        }
    )
    errors, warnings = agent_coverage.validate_coverage(coverage, manifest, "case-a", "round-a", round_dir)

    assert specs["theses_similarity"].skill == "thesis-theses-similarity-review"
    assert coverage is not None
    role = next(item for item in coverage["roles"] if item["role"] == "theses_similarity")
    assert role["output_evidence"] == [THESES_SIMILARITY_REVIEW_REL]
    assert role["generator_role"] == "thesis-theses-similarity-review"
    assert role["generator_agent"] == "agent-sim"
    assert errors == []
    assert warnings == []


def test_agent_coverage_keeps_silent_similarity_evidence_after_cli_reselection(tmp_path: Path, monkeypatch) -> None:
    round_dir = make_supervisor_report_final_round(tmp_path)
    assessment_hash = write_silent_theses_similarity_assessment(round_dir)
    manifest_path = round_dir / review_manifest.MANIFEST_REL
    write_json(
        manifest_path,
        {
            "inputs": [{"path": THESES_SIMILARITY_REPORT_REL, "kind": "pdf"}],
            "artifacts": [reviewed_supervisor_report_artifact(round_dir)],
        },
    )
    monkeypatch.setattr(register_review_artifact, "repo_root", lambda: tmp_path / "repo")
    args = ["case-a", "round-a", THESES_SIMILARITY_ASSESSMENT_REL]
    select = ["--used-findings", THESES_SIMILARITY_SILENT_USED_FINDINGS]
    registration = [
        *args,
        "--role",
        "thesis-theses-similarity-review",
        "--agent",
        "agent-sim",
        "--review-scope",
        "covered_by_synthesis",
        "--review-status",
        "not_required",
        "--feeds",
        "outputs/vedouci_posudek_revidovany.md",
        *select,
    ]
    assert register_review_artifact.main(registration) == 0
    assert register_review_artifact.main([*args, *select]) == 0
    manifest = review_manifest.load_manifest(manifest_path)
    record = manifest["supporting_work_artifacts"][0]
    assert record["role"] == "thesis-theses-similarity-review"
    assert record["agent"] == "agent-sim"
    assert record["independent_review"]["status"] == "not_required"
    assert record["independent_review"]["evidence_hash"] == assessment_hash

    specs = agent_coverage.inferred_role_specs(round_dir, manifest)
    coverage = agent_coverage.build_coverage("case-a", "round-a", round_dir, manifest)
    assert coverage is not None
    errors, warnings = agent_coverage.validate_coverage(coverage, manifest, "case-a", "round-a", round_dir)

    assert specs["theses_similarity"].evidence_path == THESES_SIMILARITY_ASSESSMENT_REL
    role = next(item for item in coverage["roles"] if item["role"] == "theses_similarity")
    assert role["output_evidence"] == [THESES_SIMILARITY_ASSESSMENT_REL]
    assert role["generator_role"] == "thesis-theses-similarity-review"
    assert role["generator_agent"] == "agent-sim"
    assert role["coverage_satisfied_by"] == "silent_internal_evidence"
    assert errors == []
    assert warnings == []


def test_agent_coverage_requires_reviewed_synthesis_marker_for_silent_assessment(tmp_path: Path) -> None:
    round_dir = make_supervisor_report_final_round(tmp_path)
    assessment_hash = write_silent_theses_similarity_assessment(round_dir)
    manifest = {
        "inputs": [{"path": THESES_SIMILARITY_REPORT_REL, "kind": "pdf"}],
        "supporting_work_artifacts": [
            {
                "path": THESES_SIMILARITY_ASSESSMENT_REL,
                "artifact_sha256": assessment_hash,
                "review_scope": "covered_by_synthesis",
                "skills": ["thesis-theses-similarity-review"],
                "generated_by": [{"role": "thesis-theses-similarity-review", "agent": "agent-sim"}],
                "independent_review": {
                    "status": "not_required",
                    "covered_by_artifact": "outputs/vedouci_posudek_revidovany.md",
                    "used_findings": "not_recorded",
                    "evidence_hash": assessment_hash,
                },
            }
        ],
        "artifacts": [reviewed_supervisor_report_artifact(round_dir)],
    }

    specs = agent_coverage.inferred_role_specs(round_dir, manifest)

    assert specs["theses_similarity"].evidence_path == THESES_SIMILARITY_REVIEW_REL


def test_agent_coverage_requires_silent_no_concern_assessment(tmp_path: Path) -> None:
    round_dir = make_supervisor_report_final_round(tmp_path)
    assessment_hash = write_silent_theses_similarity_assessment(
        round_dir,
        category="external_match_needs_review",
        synthesis_action="manual_check",
        requires_reviewer_verification=True,
    )
    manifest = {
        "inputs": [{"path": THESES_SIMILARITY_REPORT_REL, "kind": "pdf"}],
        "supporting_work_artifacts": [
            {
                "path": THESES_SIMILARITY_ASSESSMENT_REL,
                "artifact_sha256": assessment_hash,
                "review_scope": "covered_by_synthesis",
                "skills": ["thesis-theses-similarity-review"],
                "generated_by": [{"role": "thesis-theses-similarity-review", "agent": "agent-sim"}],
                "independent_review": {
                    "status": "not_required",
                    "covered_by_artifact": "outputs/vedouci_posudek_revidovany.md",
                    "used_findings": THESES_SIMILARITY_SILENT_USED_FINDINGS,
                    "evidence_hash": assessment_hash,
                },
            }
        ],
        "artifacts": [reviewed_supervisor_report_artifact(round_dir)],
    }

    specs = agent_coverage.inferred_role_specs(round_dir, manifest)

    assert specs["theses_similarity"].evidence_path == THESES_SIMILARITY_REVIEW_REL


def test_agent_coverage_rejects_parent_fallback_for_required_fresh_role(tmp_path: Path) -> None:
    round_dir = make_final_round(tmp_path)
    media_input = round_dir / "inputs" / "demo.mp4"
    figure_review = round_dir / "outputs" / "figure_media_review.md"
    media_input.parent.mkdir(parents=True)
    media_input.write_bytes(b"synthetic media\n")
    figure_review.write_text("# Figure/Media Review\n", encoding="utf-8")
    figure_hash = agent_coverage.sha256_file(figure_review)
    manifest = {
        "inputs": [{"path": "inputs/demo.mp4", "kind": "file"}],
        "supporting_work_artifacts": [],
        "artifacts": [
            reviewed_feedback_artifact(round_dir),
            {
                "path": "outputs/figure_media_review.md",
                "artifact_sha256": figure_hash,
                "skills": ["thesis-figure-media-review"],
                "generated_by": [
                    {
                        "role": "thesis-figure-media-review",
                        "agent": "limited_figure_media_parent_review",
                    }
                ],
                "independent_review": {
                    "status": "not_required",
                    "covered_by_artifact": "outputs/feedback_student.md",
                    "used_findings": "Synthetic cautious downstream use.",
                    "evidence_hash": figure_hash,
                },
            },
        ],
    }

    coverage = agent_coverage.build_coverage("case-a", "round-a", round_dir, manifest)
    errors, warnings = agent_coverage.validate_coverage(coverage, manifest, "case-a", "round-a", round_dir)

    assert warnings == []
    assert any(
        "figure_media: required fresh role coverage cannot be satisfied by a parent/fallback/limited generator" in error
        for error in errors
    )


def test_agent_coverage_tracks_silent_similarity_assessment_as_internal_evidence(tmp_path: Path) -> None:
    round_dir = make_supervisor_report_final_round(tmp_path)
    assessment_hash = write_silent_theses_similarity_assessment(round_dir)
    manifest = {
        "inputs": [{"path": THESES_SIMILARITY_REPORT_REL, "kind": "pdf"}],
        "supporting_work_artifacts": [
            {
                "path": THESES_SIMILARITY_ASSESSMENT_REL,
                "kind": "structured_data",
                "artifact_sha256": assessment_hash,
                "schema_version": "theses-similarity-assessment-v1",
                "skills": ["thesis-theses-similarity-review"],
                "producer_role": "thesis-theses-similarity-review",
                "producer_agent": "agent-sim",
                "review_scope": "covered_by_synthesis",
                "independent_review": {
                    "status": "not_required",
                    "covered_by_artifact": "outputs/vedouci_posudek_revidovany.md",
                    "used_findings": THESES_SIMILARITY_SILENT_USED_FINDINGS,
                    "evidence_hash": assessment_hash,
                },
            }
        ],
        "artifacts": [reviewed_supervisor_report_artifact(round_dir)],
    }

    specs = agent_coverage.inferred_role_specs(round_dir, manifest)
    coverage = agent_coverage.build_coverage("case-a", "round-a", round_dir, manifest)
    errors, warnings = agent_coverage.validate_coverage(coverage, manifest, "case-a", "round-a", round_dir)

    assert specs["theses_similarity"].evidence_path == THESES_SIMILARITY_ASSESSMENT_REL
    assert coverage is not None
    role = next(item for item in coverage["roles"] if item["role"] == "theses_similarity")
    assert role["output_evidence"] == [THESES_SIMILARITY_ASSESSMENT_REL]
    assert role["generator_role"] == "thesis-theses-similarity-review"
    assert role["generator_agent"] == "agent-sim"
    assert role["reviewed_hash"] == assessment_hash
    assert role["fresh_review_required"] is False
    assert role["coverage_satisfied_by"] == "silent_internal_evidence"
    assert errors == []
    assert warnings == []


def test_agent_coverage_ignores_orphan_theses_similarity_approval_record(tmp_path: Path) -> None:
    round_dir = make_final_round(tmp_path)
    approval = round_dir / THESES_SIMILARITY_REVIEW_APPROVAL_REL
    approval.parent.mkdir(parents=True)
    approval.write_text("{}\n", encoding="utf-8")
    manifest: dict[str, object] = {"inputs": [], "supporting_work_artifacts": [], "artifacts": []}

    specs = agent_coverage.inferred_role_specs(round_dir, manifest)

    assert "theses_similarity" not in specs
