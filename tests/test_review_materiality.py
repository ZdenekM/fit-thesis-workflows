import json
import shutil
from pathlib import Path

from thesis_review_workflow.cli import check_review_materiality
from thesis_review_workflow.review_materiality import (
    EARLY_DEFERRED_ROLES,
    EARLY_DEFERRED_SCOPE,
    MATERIALITY_ROLES,
    QUANTITATIVE_CLAIMS_REL,
    VISUAL_INVENTORY_REL,
    WORKFLOW_PROFILES,
    MaterialityDecision,
    build_materiality_decisions,
    closed_round_context_from_trace,
    impact_for,
    load_review_materiality_index,
    sha256_file,
    unresolved_required_next_actions,
    validate_materiality_workflow_limitations,
    validate_review_materiality_artifact,
    write_materiality_decisions,
)
from thesis_review_workflow.structured_evidence import (
    CURRENT_EVIDENCE_SNAPSHOT_REL,
    build_current_evidence_snapshot_payload,
)
from thesis_review_workflow.theses_similarity import (
    THESES_SIMILARITY_ASSESSMENT_REL,
    THESES_SIMILARITY_EXTRACTED_TEXT_REL,
    THESES_SIMILARITY_INTAKE_REL,
    THESES_SIMILARITY_REPORT_REL,
    THESES_SIMILARITY_REVIEW_APPROVAL_REL,
    THESES_SIMILARITY_REVIEW_REL,
    THESES_SIMILARITY_SILENT_USED_FINDINGS,
)


def make_round(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    round_dir = root / "cases" / "case-a" / "rounds" / "round-a"
    (round_dir / "notes").mkdir(parents=True)
    (round_dir.parents[1] / "case.md").write_text("Reviewer profile: default\n", encoding="utf-8")
    (round_dir.parents[1] / "current-round.txt").write_text("round-a\n", encoding="utf-8")
    return round_dir


def material_roles(round_dir: Path, *, workflow_profile: str = "supervisor_feedback", phase: str = "auto") -> set[str]:
    decisions, errors, _ = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile=workflow_profile,
        phase=phase,
    )
    assert errors == []
    return {decision.role for decision in decisions if decision.material}


def write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_code_workspace(round_dir: Path, *, sources: dict[str, object], code_file: bool) -> None:
    workspace = round_dir / "work" / "code"
    workspace.mkdir(parents=True, exist_ok=True)
    write_json(workspace / ".prepare-code-workspace-manifest.json", {"schema": "x", "sources": sources})
    (round_dir / "work" / "code_workspace.md").write_text("# Code Workspace\n", encoding="utf-8")
    if code_file:
        (workspace / "project").mkdir(exist_ok=True)
        (workspace / "project" / "main.py").write_text("x = 1\n", encoding="utf-8")


def write_github_checkout(round_dir: Path, filename: str = "main.py", *, recorded: bool = True) -> Path:
    """The shape `import-github-code` leaves: a checkout plus its snapshot fingerprint record."""
    checkout = round_dir / "work" / "code" / "owner-repo__standalone"
    checkout.mkdir(parents=True, exist_ok=True)
    (checkout / filename).write_text("x = 1\n", encoding="utf-8")
    write_json(
        round_dir / "work" / "github-intake" / "snapshot-manifest.json",
        {
            "schema_version": "github-snapshot-manifest-v1",
            "repositories": [],
            "pull_requests": [],
            "checkout_paths": (
                [
                    {
                        "path": "work/code/owner-repo__standalone",
                        "available": True,
                        "kind": "git_index",
                        "sha256": "0" * 64,
                    }
                ]
                if recorded
                else []
            ),
        },
    )
    (round_dir / "work" / "github-intake" / "changed-files.tsv").write_text(
        "source\tpath\tcategory\n", encoding="utf-8"
    )
    return checkout


def quantitative_claims_payload() -> dict[str, object]:
    return {
        "schema_version": "quantitative-claims-v1",
        "case_id": "case-a",
        "round_id": "round-a",
        "generated_at": "2026-05-11T00:00:00Z",
        "producer_type": "human",
        "producer_role": "quantitative-claims-reviewer",
        "producer_agent": None,
        "human_reviewer_note": "Synthetic structured quantitative claims for materiality tests.",
        "claims": [
            {
                "claim_id": "Q1",
                "summary": "Synthetic metric claim.",
                "kind": "metric",
                "status": "needs_context",
                "baseline_status": "missing",
                "practical_context": "weak",
                "unit": "ms",
                "scale_context": "Latency scale is a single synthetic value.",
                "sample_context": "Synthetic result file is the sample context.",
                "practical_magnitude": "Magnitude is not interpreted against a baseline.",
                "overclaim_risk": "moderate",
                "reproducibility_refs": ["inputs/results.csv"],
                "evidence_refs": ["inputs/results.csv"],
                "requires_reviewer_verification": True,
            }
        ],
        "source_refs": ["inputs/results.csv"],
        "limitations": [],
    }


def write_reviewed_supervisor_report_manifest(
    round_dir: Path,
    *,
    supporting_path: str,
    supporting_hash: str,
    used_findings: str,
    supporting_source_sha256: dict[str, str] | None = None,
) -> None:
    final = round_dir / "outputs" / "vedouci_posudek_revidovany.md"
    final.parent.mkdir(parents=True, exist_ok=True)
    final.write_text("# Reviewed Supervisor Report\n", encoding="utf-8")
    final_hash = sha256_file(final)
    write_json(
        round_dir / "work" / "review_manifest.json",
        {
            "schema_version": "review-manifest-v1",
            "case_id": "case-a",
            "round_id": "round-a",
            "inputs": [],
            "supporting_work_artifacts": [
                {
                    "path": supporting_path,
                    "kind": "structured_data",
                    "artifact_sha256": supporting_hash,
                    "skills": ["thesis-theses-similarity-review", "thesis-quantitative-claims-review"],
                    "producer_role": "thesis-theses-similarity-review",
                    "producer_agent": "agent-a",
                    "review_scope": "covered_by_synthesis",
                    "independent_review": {
                        "status": "not_required",
                        "covered_by_artifact": "outputs/vedouci_posudek_revidovany.md",
                        "used_findings": used_findings,
                        "evidence_hash": supporting_hash,
                    },
                    **({"source_sha256": supporting_source_sha256} if supporting_source_sha256 else {}),
                }
            ],
            "artifacts": [
                {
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
            ],
        },
    )


def write_reviewed_opponent_materials_manifest(
    round_dir: Path,
    *,
    supporting_path: str,
    supporting_hash: str,
    used_findings: str,
) -> None:
    final = round_dir / "outputs" / "oponent_podklady_revidovane.md"
    final.parent.mkdir(parents=True, exist_ok=True)
    final.write_text("# Reviewed Opponent Materials\n", encoding="utf-8")
    final_hash = sha256_file(final)
    write_json(
        round_dir / "work" / "review_manifest.json",
        {
            "schema_version": "review-manifest-v1",
            "case_id": "case-a",
            "round_id": "round-a",
            "inputs": [],
            "supporting_work_artifacts": [
                {
                    "path": supporting_path,
                    "kind": "structured_data",
                    "artifact_sha256": supporting_hash,
                    "skills": ["thesis-theses-similarity-review"],
                    "producer_role": "thesis-theses-similarity-review",
                    "producer_agent": "agent-a",
                    "review_scope": "covered_by_synthesis",
                    "independent_review": {
                        "status": "not_required",
                        "covered_by_artifact": "outputs/oponent_podklady_revidovane.md",
                        "used_findings": used_findings,
                        "evidence_hash": supporting_hash,
                    },
                }
            ],
            "artifacts": [
                {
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
            ],
        },
    )


def write_silent_theses_similarity_assessment(round_dir: Path) -> None:
    for rel_path, content in (
        (THESES_SIMILARITY_REPORT_REL, b"%PDF synthetic\n"),
        (THESES_SIMILARITY_EXTRACTED_TEXT_REL, b"Synthetic extracted similarity text.\n"),
        (
            THESES_SIMILARITY_INTAKE_REL,
            json.dumps({"matched_passages": [{"passage_id": "passage-1"}]}).encode("utf-8"),
        ),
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
            "source_sha256": {ref: sha256_file(round_dir / ref) for ref in refs},
            "current_submission_match": "matched",
            "judgments": [
                {
                    "judgment_id": "S1",
                    "source_ids": [1],
                    "passage_refs": [f"{THESES_SIMILARITY_INTAKE_REL}#passage-1"],
                    "basis_refs": [THESES_SIMILARITY_INTAKE_REL],
                    "category": "no_material_concern",
                    "rationale": "Synthetic no-concern structured judgment.",
                    "confidence": "high",
                    "evidence_refs": [THESES_SIMILARITY_EXTRACTED_TEXT_REL],
                    "synthesis_action": "silent",
                    "requires_reviewer_verification": False,
                    "limitations": [],
                }
            ],
            "limitations": [],
        },
    )


def test_text_only_supervisor_non_final_writes_only_index(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )

    assert errors == []
    assert phase == "non_final"
    assert {decision.role for decision in decisions if decision.material} == set()

    written = write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:00:00Z",
    )

    assert [path.relative_to(round_dir).as_posix() for path in written] == [
        "work/review_materiality/supervisor_feedback/index.json"
    ]
    index = json.loads(
        (round_dir / "work" / "review_materiality" / "supervisor_feedback" / "index.json").read_text(encoding="utf-8")
    )
    assert all(item["coverage_required"] is False for item in index["decisions"])
    assert all(item["fresh_review_required"] is False for item in index["decisions"])
    assert {item["coverage_satisfied_by"] for item in index["decisions"]} == {"typed_no_material_issue"}
    assert not (round_dir / "work" / "review_materiality" / "supervisor_feedback" / "figure_media.json").exists()


def test_materiality_writer_keeps_hash_stable_for_timestamp_only_change(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase="final",
    )
    assert errors == []

    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:00:00Z",
    )
    index_path = round_dir / "work" / "review_materiality" / "supervisor_feedback" / "index.json"
    typography_path = round_dir / "work" / "review_materiality" / "supervisor_feedback" / "typography_formal.json"
    before = {path: sha256_file(path) for path in (index_path, typography_path)}

    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:05:00Z",
    )

    assert {path: sha256_file(path) for path in (index_path, typography_path)} == before


def test_materiality_writer_repairs_invalid_generated_at_metadata(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase="final",
    )
    assert errors == []
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:00:00Z",
    )
    index_path = round_dir / "work" / "review_materiality" / "supervisor_feedback" / "index.json"
    typography_rel = "work/review_materiality/supervisor_feedback/typography_formal.json"
    typography_path = round_dir / typography_rel
    index_payload = json.loads(index_path.read_text(encoding="utf-8"))
    index_payload["generated_at"] = ""
    index_payload["decisions"][0]["generated_at"] = ""
    write_json(index_path, index_payload)
    typography_payload = json.loads(typography_path.read_text(encoding="utf-8"))
    typography_payload["generated_at"] = ""
    write_json(typography_path, typography_payload)

    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:05:00Z",
    )

    repaired_index = json.loads(index_path.read_text(encoding="utf-8"))
    repaired_typography = json.loads(typography_path.read_text(encoding="utf-8"))
    assert repaired_index["generated_at"] == "2026-05-11T00:05:00Z"
    assert repaired_index["decisions"][0]["generated_at"] == "2026-05-11T00:05:00Z"
    assert repaired_typography["generated_at"] == "2026-05-11T00:05:00Z"
    _, index_errors = load_review_materiality_index(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )
    assert index_errors == []
    assert (
        validate_review_materiality_artifact(
            round_dir,
            typography_rel,
            case_id="case-a",
            round_id="round-a",
        )
        == []
    )


def test_final_supervisor_phase_marks_typography_material(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)

    roles = material_roles(round_dir, phase="final")

    assert "typography_formal" in roles
    assert "literature_citation" not in roles


def test_impact_for_covers_every_role_in_every_workflow_profile() -> None:
    """`not_material_decision` calls `impact_for` for every role in every profile.

    A role added to `MATERIALITY_ROLES` without an impact string raises KeyError on the
    first decision build, which is how `revision_diff` would have shipped broken.
    """
    for workflow_profile in sorted(WORKFLOW_PROFILES):
        for role in MATERIALITY_ROLES:
            assert impact_for(workflow_profile, role).strip()


def _trigger_all_deferrable_roles(round_dir: Path) -> None:
    """Give every early-deferrable role a trigger a non-final round would act on."""
    write_json(round_dir / VISUAL_INVENTORY_REL.parent / VISUAL_INVENTORY_REL.name, {"schema_version": "x"})
    (round_dir / "outputs").mkdir(exist_ok=True)
    (round_dir / "outputs" / "typography_formal_review.md").write_text("# t\n", encoding="utf-8")
    (round_dir / "outputs" / "literature_citation_review.md").write_text("# l\n", encoding="utf-8")


def test_early_phase_defers_every_deferrable_role_that_has_only_an_evidence_trigger(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    write_json(round_dir / VISUAL_INVENTORY_REL.parent / VISUAL_INVENTORY_REL.name, {"schema_version": "x"})

    assert "figure_media" in material_roles(round_dir, phase="non_final")

    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase="early",
    )

    assert errors == []
    assert phase == "early"
    deferred = {decision.role: decision for decision in decisions if decision.scope == EARLY_DEFERRED_SCOPE}
    assert set(deferred) == {"figure_media"}
    assert not deferred["figure_media"].material
    assert "deferred in the operator-declared early phase" in deferred["figure_media"].reason
    # the deferral keeps the evidence that made the role material, so a later pass can see why
    assert deferred["figure_media"].source_refs


def test_every_deferrable_role_is_deferred_when_its_trigger_is_not_an_existing_output(tmp_path: Path) -> None:
    """Guards the list itself: reducing EARLY_DEFERRED_ROLES must fail a test.

    Typography and literature have no evidence trigger in the supervisor profile today, so this
    asserts the mechanism over the whole list rather than only the role that currently fires.
    """
    for role in EARLY_DEFERRED_ROLES:
        round_dir = make_round(tmp_path / role)
        decisions, errors, _ = build_materiality_decisions(
            round_dir,
            case_id="case-a",
            round_id="round-a",
            workflow_profile="supervisor_feedback",
            phase="early",
            requested_roles=(role,),
        )
        assert errors == []
        requested = next(d for d in decisions if d.role == role)
        assert requested.material, f"{role}: an explicit request must survive the deferral"
        assert requested.scope != EARLY_DEFERRED_SCOPE


def test_early_deferral_does_not_apply_to_the_opponent_profile(tmp_path: Path) -> None:
    """Those two roles are opponent IS items made material by the profile, not by evidence."""
    round_dir = make_round(tmp_path)

    roles = material_roles(round_dir, workflow_profile="opponent_review", phase="early")

    assert {"typography_formal", "literature_citation"} <= roles


def test_non_final_and_final_decision_sets_are_unchanged_for_the_pre_existing_roles(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    _trigger_all_deferrable_roles(round_dir)
    pre_existing = tuple(role for role in MATERIALITY_ROLES if role != "revision_diff")

    for phase in ("non_final", "final"):
        decisions, errors, resolved = build_materiality_decisions(
            round_dir,
            case_id="case-a",
            round_id="round-a",
            workflow_profile="supervisor_feedback",
            phase=phase,
        )
        assert errors == []
        assert resolved == phase
        assert not any(d.scope == EARLY_DEFERRED_SCOPE for d in decisions)
        material = {d.role for d in decisions if d.material}
        assert {"figure_media", "typography_formal", "literature_citation"} <= material
        assert set(pre_existing) == {d.role for d in decisions} - {"revision_diff"}


def test_early_phase_keeps_both_mandatory_code_roles(tmp_path: Path) -> None:
    """Deferral must never touch a code role: `code_bearing_contract` blocks without them."""
    round_dir = make_round(tmp_path)
    write_code_workspace(
        round_dir,
        sources={"inputs/src.zip": {"target": "work/code/src", "fingerprint": "a"}},
        code_file=False,
    )

    roles = material_roles(round_dir, phase="early")

    assert {"code_consistency", "code_quality"} <= roles


def test_early_deferral_yields_to_an_explicit_request_and_to_an_existing_output(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    write_json(round_dir / VISUAL_INVENTORY_REL.parent / VISUAL_INVENTORY_REL.name, {"schema_version": "x"})

    requested, errors, _ = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase="early",
        requested_roles=("figure_media",),
    )
    assert errors == []
    assert {d.role for d in requested if d.material and d.role == "figure_media"} == {"figure_media"}

    (round_dir / "outputs").mkdir(exist_ok=True)
    (round_dir / "outputs" / "figure_media_review.md").write_text("# review\n", encoding="utf-8")

    with_output = material_roles(round_dir, phase="early")
    assert "figure_media" in with_output


def test_revision_diff_is_material_only_when_an_earlier_round_carries_the_synthesis(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    rounds_dir = round_dir.parent

    assert "revision_diff" not in material_roles(round_dir)

    earlier = rounds_dir / "round-0"
    (earlier / "outputs").mkdir(parents=True)
    (earlier / "outputs" / "feedback_student.md").write_text("# feedback\n", encoding="utf-8")

    decisions, errors, _ = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase="auto",
    )

    assert errors == []
    decision = next(d for d in decisions if d.role == "revision_diff")
    assert decision.material
    assert decision.scope == "predecessor_round_present"
    assert decision.source_refs == ("previous-round:round-0/outputs/feedback_student.md",)


def test_revision_diff_ignores_a_later_round_and_a_hidden_directory(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    rounds_dir = round_dir.parent
    for name in ("round-z", ".round-hidden"):
        later = rounds_dir / name
        (later / "outputs").mkdir(parents=True)
        (later / "outputs" / "feedback_student.md").write_text("# feedback\n", encoding="utf-8")

    assert "revision_diff" not in material_roles(round_dir)


def test_closed_context_requires_a_readable_valid_trace(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    path = round_dir / "work/review_run_trace.json"
    context = {"checker_version": "0" * 64, "dependency_sha256": {}}
    passed = {
        "phase": "closeout",
        "status": "passed",
        "completed_at": "2026-12-03T08:00:00Z",
        "attested_context": context,
    }
    trace = {
        "schema_version": "review-run-trace-v1",
        "case_id": "case-a",
        "round_id": "round-a",
        "profile_id": "supervisor_feedback",
        "workflow_profile": "supervisor_feedback",
        "materiality_profile": "supervisor_feedback",
        "operator_surface": "supervisor_feedback",
        "generated_at": passed["completed_at"],
        "trace_path": "work/review_run_trace.json",
        "events": [passed],
    }
    write_json(path, trace)
    assert closed_round_context_from_trace(round_dir) == {**context, "completed_at": passed["completed_at"]}

    for overrides in (
        {"events": [{"phase": "start", "status": []}, passed]},
        {"events": [{**passed, "attested_context": {"checker_version": "0" * 64}}]},
        {"events": [{**passed, "completed_at": ""}]},
        {"case_id": "case-b"},
        {"code_source": []},
    ):
        write_json(path, {**trace, **overrides})
        assert closed_round_context_from_trace(round_dir) is None, overrides
    for unreadable in (b"{", b"\xff"):
        path.write_bytes(unreadable)
        assert closed_round_context_from_trace(round_dir) is None


def test_early_phase_is_never_inferred_without_an_operator_declaration(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)

    _, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )

    assert errors == []
    assert phase == "non_final"


def test_unknown_phase_is_still_rejected(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)

    decisions, errors, _ = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase="rana-kostra",
    )

    assert decisions == []
    assert errors == ["unknown phase: rana-kostra"]


def test_supervisor_auto_phase_does_not_route_from_free_text_notes(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    (round_dir / "notes" / "supervisor-intake.md").write_text(
        "Stav prace podle vedouciho: finalni kontrola. Repo: https://github.com/example/project\n",
        encoding="utf-8",
    )

    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )

    assert errors == []
    assert phase == "non_final"
    assert "typography_formal" not in {decision.role for decision in decisions if decision.material}
    assert "github_intake" not in {decision.role for decision in decisions if decision.material}


def test_code_workspace_marks_code_roles_without_optional_packet_files(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    write_code_workspace(
        round_dir,
        sources={"inputs/src.zip": {"target": "work/code/src", "fingerprint": "a"}},
        code_file=False,
    )

    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )
    written = write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:00:00Z",
    )

    assert errors == []
    assert {decision.role for decision in decisions if decision.material} == {"code_consistency", "code_quality"}
    assert [path.relative_to(round_dir).as_posix() for path in written] == [
        "work/review_materiality/supervisor_feedback/index.json"
    ]


def test_video_media_inventory_creates_narrow_figure_materiality(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    path = round_dir / "work" / "media_presence_inventory.jsonl"
    path.parent.mkdir(parents=True)
    path.write_text(
        json.dumps(
            {
                "schema_version": "visual-media-inventory-v1",
                "path": "inputs/demo.mp4",
                "category": "video",
                "state": "present-uninspected",
                "inspection_depth": "metadata-only",
            }
        )
        + "\n",
        encoding="utf-8",
    )

    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )
    written = write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:00:00Z",
    )

    assert errors == []
    figure = next(decision for decision in decisions if decision.role == "figure_media")
    assert figure.material
    assert figure.scope == "presentation_demo_boundary"
    assert (round_dir / "work" / "review_materiality" / "supervisor_feedback" / "figure_media.json") in written
    assert (
        validate_review_materiality_artifact(
            round_dir,
            "work/review_materiality/supervisor_feedback/figure_media.json",
            case_id="case-a",
            round_id="round-a",
        )
        == []
    )


def test_image_media_inventory_creates_visual_review_materiality(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    path = round_dir / "work" / "media_presence_inventory.jsonl"
    path.parent.mkdir(parents=True)
    path.write_text(
        json.dumps(
            {
                "schema_version": "visual-media-inventory-v1",
                "path": "inputs/result.png",
                "category": "image",
                "state": "present-uninspected",
                "inspection_depth": "metadata-only",
            }
        )
        + "\n",
        encoding="utf-8",
    )

    decisions, errors, _ = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )

    assert errors == []
    figure = next(decision for decision in decisions if decision.role == "figure_media")
    assert figure.material
    assert figure.scope == "visual_media_review"


def test_opponent_profile_marks_report_defensibility_roles(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)

    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="opponent_review",
    )

    assert errors == []
    assert phase == "final"
    by_role = {decision.role: decision for decision in decisions}
    assert by_role["typography_formal"].material
    assert by_role["literature_citation"].material
    assert "IS-item impact" in by_role["literature_citation"].impact


def test_supervisor_report_profile_uses_final_phase_and_report_impacts(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)

    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_report",
        requested_roles=("literature_citation",),
    )

    assert errors == []
    assert phase == "final"
    by_role = {decision.role: decision for decision in decisions}
    assert by_role["literature_citation"].material
    assert "supervisor report field" in by_role["literature_citation"].impact
    assert not by_role["typography_formal"].material


def test_quantitative_claims_and_evaluation_tables_are_material_without_text_matching(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    (round_dir / "inputs").mkdir()
    (round_dir / "inputs" / "results.csv").write_text("metric,value\nlatency,42\n", encoding="utf-8")
    write_json(round_dir / "work" / "quantitative_claims.json", quantitative_claims_payload())

    roles = material_roles(round_dir)

    assert "quantitative_claims" in roles


def test_material_quantitative_claims_create_next_action_when_handoff_missing(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    (round_dir / "inputs").mkdir()
    (round_dir / "inputs" / "results.csv").write_text("metric,value\nlatency,42\n", encoding="utf-8")
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )
    assert errors == []

    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:00:00Z",
    )

    index = json.loads(
        (round_dir / "work" / "review_materiality" / "supervisor_feedback" / "index.json").read_text(encoding="utf-8")
    )
    [action] = index["next_actions"]
    assert action["role"] == "quantitative_claims"
    assert action["required_artifact_path"] == "work/quantitative_claims.json"
    assert action["status"] == "unresolved"
    assert action["source_sha256"]["inputs/results.csv"]
    unresolved, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="supervisor_feedback",
        case_id="case-a",
        round_id="round-a",
    )
    assert errors == []
    assert [item["role"] for item in unresolved] == ["quantitative_claims"]


def test_theses_similarity_report_creates_required_next_action_until_review_exists(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    report = round_dir / THESES_SIMILARITY_REPORT_REL
    report.parent.mkdir(parents=True)
    report.write_bytes(b"%PDF synthetic\n")
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="opponent_review",
    )

    assert errors == []
    by_role = {decision.role: decision for decision in decisions}
    assert by_role["theses_similarity"].material
    assert by_role["theses_similarity"].source_refs == (THESES_SIMILARITY_REPORT_REL,)

    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="opponent_review",
        phase=phase,
        generated_at="2026-05-12T00:00:00Z",
    )
    index = json.loads(
        (round_dir / "work" / "review_materiality" / "opponent_review" / "index.json").read_text(encoding="utf-8")
    )
    theses_actions = [item for item in index["next_actions"] if item["role"] == "theses_similarity"]

    assert len(theses_actions) == 1
    assert theses_actions[0]["required_artifact_path"] == THESES_SIMILARITY_REVIEW_REL
    assert theses_actions[0]["skill"] == "thesis-theses-similarity-review"


def test_theses_similarity_approval_record_alone_does_not_trigger_materiality(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    approval = round_dir / THESES_SIMILARITY_REVIEW_APPROVAL_REL
    approval.parent.mkdir(parents=True)
    approval.write_text("{}\n", encoding="utf-8")

    decisions, errors, _ = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )

    assert errors == []
    assert not next(decision for decision in decisions if decision.role == "theses_similarity").material


def test_theses_similarity_final_review_without_assessment_stays_unresolved(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    for rel_path in (THESES_SIMILARITY_REPORT_REL, THESES_SIMILARITY_EXTRACTED_TEXT_REL, THESES_SIMILARITY_INTAKE_REL):
        path = round_dir / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}\n", encoding="utf-8")
    (round_dir / THESES_SIMILARITY_REVIEW_REL).parent.mkdir(parents=True)
    (round_dir / THESES_SIMILARITY_REVIEW_REL).write_text("# Theses.cz Similarity Review\n", encoding="utf-8")
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_report",
    )
    assert errors == []

    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_report",
        phase=phase,
        generated_at="2026-05-12T00:00:00Z",
    )

    unresolved, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="supervisor_report",
        case_id="case-a",
        round_id="round-a",
    )

    assert errors == []
    assert any(item["role"] == "theses_similarity" for item in unresolved)
    assert any(
        THESES_SIMILARITY_ASSESSMENT_REL in limitation
        for item in unresolved
        if item["role"] == "theses_similarity"
        for limitation in item["limitations"]
    )


def test_final_supervisor_report_silent_similarity_assessment_needs_synthesis_marker(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    write_silent_theses_similarity_assessment(round_dir)
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_report",
    )
    assert errors == []

    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_report",
        phase=phase,
        generated_at="2026-05-12T00:00:00Z",
    )

    index_path = round_dir / "work" / "review_materiality" / "supervisor_report" / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    assert [item["role"] for item in index["next_actions"]] == ["theses_similarity"]
    [theses_action] = index["next_actions"]
    assert theses_action["state"] == "silent_no_concern_waiting_for_reviewed_synthesis"
    assert theses_action["required_artifact_path"] == "outputs/vedouci_posudek_revidovany.md"
    assert theses_action["skill"] == "thesis-supervisor-report-review"
    assert "waiting for reviewed synthesis" in theses_action["reason"]
    assert THESES_SIMILARITY_SILENT_USED_FINDINGS in theses_action["command"]
    theses = next(item for item in index["decisions"] if item["role"] == "theses_similarity")
    assert theses["fresh_review_required"] is False
    assert theses["coverage_satisfied_by"] == "not_satisfied"
    assert theses["coverage_state"] == "silent_no_concern_waiting_for_reviewed_synthesis"

    assessment_path = round_dir / THESES_SIMILARITY_ASSESSMENT_REL
    write_reviewed_supervisor_report_manifest(
        round_dir,
        supporting_path=THESES_SIMILARITY_ASSESSMENT_REL,
        supporting_hash=sha256_file(assessment_path),
        used_findings=THESES_SIMILARITY_SILENT_USED_FINDINGS,
    )
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_report",
        phase=phase,
        generated_at="2026-05-12T00:01:00Z",
    )

    index = json.loads(index_path.read_text(encoding="utf-8"))
    theses = next(item for item in index["decisions"] if item["role"] == "theses_similarity")
    assert theses["coverage_required"] is True
    assert theses["fresh_review_required"] is False
    assert theses["coverage_satisfied_by"] == "silent_internal_evidence"
    assert theses["coverage_state"] == "silent_internal_evidence"
    assert index["next_actions"] == []
    unresolved, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="supervisor_report",
        case_id="case-a",
        round_id="round-a",
    )
    assert errors == []
    assert unresolved == []


def test_final_opponent_review_silent_similarity_assessment_needs_synthesis_marker(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    write_silent_theses_similarity_assessment(round_dir)
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="opponent_review",
    )
    assert errors == []

    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="opponent_review",
        phase=phase,
        generated_at="2026-05-12T00:00:00Z",
    )

    index_path = round_dir / "work" / "review_materiality" / "opponent_review" / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    assert [item["role"] for item in index["next_actions"]] == ["theses_similarity"]
    [theses_action] = index["next_actions"]
    assert theses_action["state"] == "silent_no_concern_waiting_for_reviewed_synthesis"
    assert theses_action["required_artifact_path"] == "outputs/oponent_podklady_revidovane.md"
    assert theses_action["skill"] == "thesis-opponent-materials-review"
    theses = next(item for item in index["decisions"] if item["role"] == "theses_similarity")
    assert theses["fresh_review_required"] is False
    assert theses["coverage_satisfied_by"] == "not_satisfied"
    assert theses["coverage_state"] == "silent_no_concern_waiting_for_reviewed_synthesis"

    assessment_path = round_dir / THESES_SIMILARITY_ASSESSMENT_REL
    write_reviewed_opponent_materials_manifest(
        round_dir,
        supporting_path=THESES_SIMILARITY_ASSESSMENT_REL,
        supporting_hash=sha256_file(assessment_path),
        used_findings=THESES_SIMILARITY_SILENT_USED_FINDINGS,
    )
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="opponent_review",
        phase=phase,
        generated_at="2026-05-12T00:01:00Z",
    )

    index = json.loads(index_path.read_text(encoding="utf-8"))
    theses = next(item for item in index["decisions"] if item["role"] == "theses_similarity")
    assert theses["coverage_satisfied_by"] == "silent_internal_evidence"
    assert theses["coverage_state"] == "silent_internal_evidence"
    assert index["next_actions"] == []
    unresolved, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="opponent_review",
        case_id="case-a",
        round_id="round-a",
    )
    assert errors == []
    assert unresolved == []


def test_supervisor_feedback_silent_similarity_assessment_still_requires_role_review(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    write_silent_theses_similarity_assessment(round_dir)
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )
    assert errors == []

    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-12T00:00:00Z",
    )

    index_path = round_dir / "work" / "review_materiality" / "supervisor_feedback" / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    [theses_action] = [item for item in index["next_actions"] if item["role"] == "theses_similarity"]
    theses = next(item for item in index["decisions"] if item["role"] == "theses_similarity")
    assert theses_action["state"] == "present_not_synthesis_covered"
    assert theses_action["required_artifact_path"] == THESES_SIMILARITY_REVIEW_REL
    assert theses_action["skill"] == "thesis-theses-similarity-review"
    assert theses["fresh_review_required"] is True
    assert theses["coverage_satisfied_by"] == "not_satisfied"
    assert theses["coverage_state"] == "not_satisfied"


def test_material_quantitative_next_action_resolves_after_current_handoff_exists(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    (round_dir / "inputs").mkdir()
    (round_dir / "inputs" / "results.csv").write_text("metric,value\nlatency,42\n", encoding="utf-8")
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )
    assert errors == []
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:00:00Z",
    )
    write_json(round_dir / "work" / "quantitative_claims.json", quantitative_claims_payload())

    unresolved, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="supervisor_feedback",
        case_id="case-a",
        round_id="round-a",
    )

    assert errors == []
    assert unresolved == []


def test_material_quantitative_current_handoff_splits_coverage_from_fresh_review(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    (round_dir / "inputs").mkdir()
    (round_dir / "inputs" / "results.csv").write_text("metric,value\nlatency,42\n", encoding="utf-8")
    write_json(round_dir / "work" / "quantitative_claims.json", quantitative_claims_payload())
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )
    assert errors == []

    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:00:00Z",
    )

    index = json.loads(
        (round_dir / "work" / "review_materiality" / "supervisor_feedback" / "index.json").read_text(encoding="utf-8")
    )
    quantitative = next(item for item in index["decisions"] if item["role"] == "quantitative_claims")
    assert quantitative["coverage_required"] is True
    assert quantitative["fresh_review_required"] is False
    assert quantitative["coverage_satisfied_by"] == "current_handoff"
    assert quantitative["coverage_state"] == "current_handoff"
    assert index["next_actions"] == []


def test_final_supervisor_report_quantitative_handoff_requires_review_or_synthesis(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    (round_dir / "inputs").mkdir()
    (round_dir / "inputs" / "results.csv").write_text("metric,value\nlatency,42\n", encoding="utf-8")
    write_json(round_dir / "work" / "quantitative_claims.json", quantitative_claims_payload())
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_report",
    )
    assert errors == []

    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_report",
        phase=phase,
        generated_at="2026-05-11T00:00:00Z",
    )

    index_path = round_dir / "work" / "review_materiality" / "supervisor_report" / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    quantitative = next(item for item in index["decisions"] if item["role"] == "quantitative_claims")
    assert quantitative["coverage_required"] is True
    assert quantitative["fresh_review_required"] is True
    assert quantitative["coverage_satisfied_by"] == "not_satisfied"
    assert [item["role"] for item in index["next_actions"]] == ["quantitative_claims"]

    quantitative_path = round_dir / "work" / "quantitative_claims.json"
    write_reviewed_supervisor_report_manifest(
        round_dir,
        supporting_path="work/quantitative_claims.json",
        supporting_hash=sha256_file(quantitative_path),
        used_findings="quantitative_claims:covered_by_reviewed_supervisor_report",
    )
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_report",
        phase=phase,
        generated_at="2026-05-11T00:01:00Z",
    )

    index = json.loads(index_path.read_text(encoding="utf-8"))
    quantitative = next(item for item in index["decisions"] if item["role"] == "quantitative_claims")
    assert quantitative["fresh_review_required"] is False
    assert quantitative["coverage_satisfied_by"] == "current_synthesis_covered_artifact"
    assert index["next_actions"] == []
    unresolved, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="supervisor_report",
        case_id="case-a",
        round_id="round-a",
    )
    assert errors == []
    assert unresolved == []


def test_final_supervisor_report_quantitative_synthesis_coverage_tracks_supporting_source_hashes(
    tmp_path: Path,
) -> None:
    round_dir = make_round(tmp_path)
    (round_dir / "inputs").mkdir()
    source = round_dir / "inputs" / "results.csv"
    source.write_text("metric,value\nlatency,42\n", encoding="utf-8")
    write_json(round_dir / "work" / "quantitative_claims.json", quantitative_claims_payload())
    quantitative_path = round_dir / "work" / "quantitative_claims.json"
    write_reviewed_supervisor_report_manifest(
        round_dir,
        supporting_path="work/quantitative_claims.json",
        supporting_hash=sha256_file(quantitative_path),
        used_findings="quantitative_claims:covered_by_reviewed_supervisor_report",
        supporting_source_sha256={"inputs/results.csv": sha256_file(source)},
    )
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_report",
    )
    assert errors == []

    source.write_text("metric,value\nlatency,99\n", encoding="utf-8")
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_report",
        phase=phase,
        generated_at="2026-05-11T00:01:00Z",
    )

    index = json.loads(
        (round_dir / "work" / "review_materiality" / "supervisor_report" / "index.json").read_text(encoding="utf-8")
    )
    quantitative = next(item for item in index["decisions"] if item["role"] == "quantitative_claims")
    assert quantitative["fresh_review_required"] is True
    assert quantitative["coverage_satisfied_by"] == "not_satisfied"
    assert [item["role"] for item in index["next_actions"]] == ["quantitative_claims"]
    assert any(
        "manifest source hash is stale for inputs/results.csv" in item
        for item in index["next_actions"][0]["limitations"]
    )


def test_materiality_index_rejects_missing_source_hash_for_material_decision(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    (round_dir / "inputs").mkdir()
    (round_dir / "inputs" / "results.csv").write_text("metric,value\nlatency,42\n", encoding="utf-8")
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )
    assert errors == []
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:00:00Z",
    )
    index_path = round_dir / "work" / "review_materiality" / "supervisor_feedback" / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    quantitative = next(item for item in index["decisions"] if item["role"] == "quantitative_claims")
    quantitative["source_sha256"] = {}
    index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")

    unresolved, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="supervisor_feedback",
        case_id="case-a",
        round_id="round-a",
    )

    assert unresolved == []
    assert any("source_sha256 missing hash for source_ref inputs/results.csv" in error for error in errors)


def test_materiality_index_rejects_inconsistent_coverage_state(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    (round_dir / "inputs").mkdir()
    (round_dir / "inputs" / "results.csv").write_text("metric,value\nlatency,42\n", encoding="utf-8")
    write_json(round_dir / "work" / "quantitative_claims.json", quantitative_claims_payload())
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )
    assert errors == []
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:00:00Z",
    )
    index_path = round_dir / "work" / "review_materiality" / "supervisor_feedback" / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    quantitative = next(item for item in index["decisions"] if item["role"] == "quantitative_claims")
    quantitative["coverage_state"] = "current_reviewed_artifact"
    index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")

    unresolved, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="supervisor_feedback",
        case_id="case-a",
        round_id="round-a",
    )

    assert unresolved == []
    assert any("coverage_state must match coverage_satisfied_by=current_handoff" in error for error in errors)


def test_materiality_index_reports_contradictory_stored_next_action(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    (round_dir / "inputs").mkdir()
    (round_dir / "inputs" / "results.csv").write_text("metric,value\nlatency,42\n", encoding="utf-8")
    write_json(round_dir / QUANTITATIVE_CLAIMS_REL, quantitative_claims_payload())
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )
    assert errors == []
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-12T00:00:00Z",
    )
    index_path = round_dir / "work" / "review_materiality" / "supervisor_feedback" / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    assert index["next_actions"] == []
    index["next_actions"].append(
        {
            "role": "quantitative_claims",
            "workflow_profile": "supervisor_feedback",
            "status": "unresolved",
            "severity": "required",
            "required_artifact_path": QUANTITATIVE_CLAIMS_REL.as_posix(),
            "reason": "Synthetic stale action.",
            "command": "Run an authorized thesis-quantitative-claims-review, then check-evaluation-claims.",
            "skill": "thesis-quantitative-claims-review",
            "source_refs": ["inputs/results.csv"],
            "source_sha256": {"inputs/results.csv": sha256_file(round_dir / "inputs" / "results.csv")},
            "typed_limitation_scope": "quantitative_claims",
            "limitations": [],
            "state": "missing_artifact",
        }
    )
    index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")

    unresolved, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="supervisor_feedback",
        case_id="case-a",
        round_id="round-a",
    )

    assert unresolved == []
    assert any(
        "next_actions item 1 for quantitative_claims contradicts decision coverage_state=current_handoff" in error
        for error in errors
    )


def test_materiality_index_ignores_resolved_stored_next_action(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    (round_dir / "inputs").mkdir()
    (round_dir / "inputs" / "results.csv").write_text("metric,value\nlatency,42\n", encoding="utf-8")
    write_json(round_dir / QUANTITATIVE_CLAIMS_REL, quantitative_claims_payload())
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )
    assert errors == []
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-12T00:00:00Z",
    )
    index_path = round_dir / "work" / "review_materiality" / "supervisor_feedback" / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    index["next_actions"].append(
        {
            "role": "quantitative_claims",
            "workflow_profile": "supervisor_feedback",
            "status": "resolved_by_artifact",
            "severity": "required",
            "required_artifact_path": QUANTITATIVE_CLAIMS_REL.as_posix(),
            "reason": "Synthetic historical action.",
            "command": "Run an authorized thesis-quantitative-claims-review, then check-evaluation-claims.",
            "skill": "thesis-quantitative-claims-review",
            "source_refs": ["inputs/results.csv"],
            "source_sha256": {"inputs/results.csv": sha256_file(round_dir / "inputs" / "results.csv")},
            "typed_limitation_scope": "quantitative_claims",
            "limitations": [],
            "state": "missing_artifact",
        }
    )
    index_path.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")

    unresolved, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="supervisor_feedback",
        case_id="case-a",
        round_id="round-a",
    )

    assert unresolved == []
    assert errors == []


def test_materiality_index_reports_same_role_next_action_state_drift(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    report = round_dir / THESES_SIMILARITY_REPORT_REL
    report.parent.mkdir(parents=True)
    report.write_bytes(b"%PDF synthetic\n")
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="opponent_review",
    )
    assert errors == []
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="opponent_review",
        phase=phase,
        generated_at="2026-05-12T00:00:00Z",
    )
    write_silent_theses_similarity_assessment(round_dir)

    unresolved, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="opponent_review",
        case_id="case-a",
        round_id="round-a",
    )

    assert [item["role"] for item in unresolved] == ["theses_similarity"]
    assert unresolved[0]["state"] == "silent_no_concern_waiting_for_reviewed_synthesis"
    assert any(
        "next_actions item 1 for theses_similarity is stale: stored state=missing_artifact "
        "current state=silent_no_concern_waiting_for_reviewed_synthesis" in error
        for error in errors
    )


def test_material_quantitative_next_action_stays_unresolved_when_source_hash_changes(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    (round_dir / "inputs").mkdir()
    source = round_dir / "inputs" / "results.csv"
    source.write_text("metric,value\nlatency,42\n", encoding="utf-8")
    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )
    assert errors == []
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:00:00Z",
    )
    write_json(round_dir / "work" / "quantitative_claims.json", quantitative_claims_payload())
    source.write_text("metric,value\nlatency,99\n", encoding="utf-8")

    unresolved, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="supervisor_feedback",
        case_id="case-a",
        round_id="round-a",
    )

    assert errors == []
    assert unresolved[0]["role"] == "quantitative_claims"
    assert "stored materiality source hash is stale" in unresolved[0]["reason"]


def test_materiality_stale_support_source_points_to_refresh_command(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    snapshot = round_dir / CURRENT_EVIDENCE_SNAPSHOT_REL
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    snapshot.write_text('{"schema_version":"current-evidence-snapshot-v1","items":[]}\n', encoding="utf-8")
    decision = MaterialityDecision(
        role="quantitative_claims",
        recommendation="material",
        scope="synthetic",
        impact="Synthetic quantitative evidence is material.",
        reason="Synthetic materiality decision.",
        source_refs=(CURRENT_EVIDENCE_SNAPSHOT_REL,),
    )
    write_materiality_decisions(
        round_dir,
        [decision],
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase="final",
        generated_at="2026-05-11T00:00:00Z",
    )
    snapshot.write_text('{"schema_version":"current-evidence-snapshot-v1","items":[{}]}\n', encoding="utf-8")

    unresolved, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="supervisor_feedback",
        case_id="case-a",
        round_id="round-a",
    )

    assert errors == []
    assert unresolved[0]["role"] == "quantitative_claims"
    assert unresolved[0]["state"] == "stale_support_state"
    assert unresolved[0]["required_artifact_path"] == "work/review_materiality/supervisor_feedback/index.json"
    assert "stale support artifact hash for work/current_evidence_snapshot.json" in unresolved[0]["reason"]
    assert unresolved[0]["skill"] == "refresh-round-hashes"
    assert "refresh-round-hashes <case-id> [round-id]" in unresolved[0]["command"]


def test_materiality_routes_invalid_current_evidence_snapshot_to_support_refresh(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    source = round_dir / "inputs" / "results.csv"
    source.parent.mkdir()
    source.write_text("metric,value\nlatency,42\n", encoding="utf-8")
    quantitative_path = round_dir / "work" / "quantitative_claims.json"
    write_json(quantitative_path, quantitative_claims_payload())
    snapshot = build_current_evidence_snapshot_payload(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        generated_at="2026-05-11T00:00:00Z",
        source_refs=["work/quantitative_claims.json"],
    )
    snapshot["items"][0]["sha256"] = "0" * 64  # type: ignore[index]
    write_json(round_dir / CURRENT_EVIDENCE_SNAPSHOT_REL, snapshot)
    decision = MaterialityDecision(
        role="quantitative_claims",
        recommendation="material",
        scope="synthetic",
        impact="Synthetic quantitative evidence is material.",
        reason="Synthetic materiality decision.",
        source_refs=(CURRENT_EVIDENCE_SNAPSHOT_REL,),
    )
    write_materiality_decisions(
        round_dir,
        [decision],
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_report",
        phase="final",
        generated_at="2026-05-11T00:00:00Z",
    )

    unresolved, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="supervisor_report",
        case_id="case-a",
        round_id="round-a",
    )

    assert errors == []
    assert unresolved[0]["role"] == "quantitative_claims"
    assert unresolved[0]["state"] == "stale_support_state"
    assert "current evidence snapshot invalid" in unresolved[0]["reason"]
    assert unresolved[0]["skill"] == "refresh-round-hashes"


def test_material_github_intake_next_action_resolves_with_typed_limitation(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    github_source = round_dir / "inputs" / "github" / "prs" / "owner__project__pr-1" / "pr.meta.json"
    github_source.parent.mkdir(parents=True)
    github_source.write_text("{}\n", encoding="utf-8")
    write_json(
        round_dir / "work" / "review_manifest.json",
        {
            "schema_version": "review-manifest-v1",
            "case_id": "case-a",
            "round_id": "round-a",
            "workflow_limitations": [
                {
                    "type": "out_of_scope_for_round",
                    "scope": "github_intake",
                    "trigger": "materiality_next_action",
                    "required_for": ["supervisor_feedback"],
                    "description": "GitHub evidence is out of scope for this round.",
                    "impact": "Use submitted archive only.",
                    "status": "closed",
                    "accepted_by": "test-reviewer",
                }
            ],
        },
    )

    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )
    assert errors == []
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:00:00Z",
    )

    index = json.loads(
        (round_dir / "work" / "review_materiality" / "supervisor_feedback" / "index.json").read_text(encoding="utf-8")
    )
    assert index["next_actions"] == []
    github = next(item for item in index["decisions"] if item["role"] == "github_intake")
    assert github["coverage_required"] is True
    assert github["fresh_review_required"] is False
    assert github["coverage_satisfied_by"] == "typed_limitation"
    assert github["coverage_state"] == "typed_limitation"


def test_materiality_limitation_requires_typed_contract() -> None:
    errors = validate_materiality_workflow_limitations(
        [
            {
                "scope": "github_intake",
                "description": "Too weak.",
                "impact": "Ambiguous.",
                "status": "closed",
            }
        ],
        workflow_profile="supervisor_feedback",
    )

    assert any("trigger must be materiality_next_action" in error for error in errors)
    assert any("required_for must be a non-empty list" in error for error in errors)
    assert any("accepted_by or reviewer_role" in error for error in errors)


def test_material_github_intake_marks_stale_source_hash(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    source = round_dir / "inputs" / "github" / "prs" / "owner__project__pr-1" / "pr.meta.json"
    source.parent.mkdir(parents=True)
    source.write_text("{}\n", encoding="utf-8")
    output = round_dir / "outputs" / "github_code_intake.md"
    output.parent.mkdir()
    output.write_text("# GitHub intake\n", encoding="utf-8")
    write_json(
        round_dir / "work" / "review_manifest.json",
        {
            "schema_version": "review-manifest-v1",
            "case_id": "case-a",
            "round_id": "round-a",
            "workflow_limitations": [],
            "artifacts": [
                {
                    "path": "outputs/github_code_intake.md",
                    "source_sha256": {"inputs/github/prs/owner__project__pr-1/pr.meta.json": "0" * 64},
                }
            ],
        },
    )

    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )
    assert errors == []
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:00:00Z",
    )

    unresolved, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="supervisor_feedback",
        case_id="case-a",
        round_id="round-a",
    )
    assert errors == []
    assert unresolved[0]["role"] == "github_intake"
    assert "source hash is stale" in unresolved[0]["reason"]


def test_cli_writes_and_prunes_role_files(tmp_path: Path, monkeypatch, capsys) -> None:
    round_dir = make_round(tmp_path)
    root = round_dir.parents[3]
    monkeypatch.setattr(check_review_materiality, "repo_root", lambda: root)

    assert (
        check_review_materiality.main(
            [
                "scripts/check-review-materiality",
                "--workflow",
                "supervisor_feedback",
                "--phase",
                "final",
                "case-a",
                "round-a",
            ]
        )
        == 0
    )
    assert (round_dir / "work" / "review_materiality" / "supervisor_feedback" / "typography_formal.json").is_file()

    assert (
        check_review_materiality.main(
            [
                "scripts/check-review-materiality",
                "--workflow",
                "supervisor_feedback",
                "--phase",
                "non_final",
                "case-a",
                "round-a",
            ]
        )
        == 0
    )

    output = capsys.readouterr().out
    assert "Review materiality check passed" in output
    assert not (round_dir / "work" / "review_materiality" / "supervisor_feedback" / "typography_formal.json").exists()


def write_trace_with_code_source(round_dir: Path, code_source: str | None) -> None:
    payload: dict[str, object] = {
        "schema_version": "review-run-trace-v1",
        "case_id": "case-a",
        "round_id": "round-a",
        "profile_id": "supervisor_feedback",
        "trace_path": "work/review_run_trace.json",
        "events": [],
    }
    if code_source is not None:
        payload["code_source"] = code_source
    write_json(round_dir / "work" / "review_run_trace.json", payload)


def test_declared_github_code_source_makes_the_intake_material_without_evidence(tmp_path: Path) -> None:
    """An early round's only code signal is the declaration; no evidence trigger can fire."""
    round_dir = make_round(tmp_path)

    assert "github_intake" not in material_roles(round_dir)

    write_trace_with_code_source(round_dir, "github")
    decisions, errors, _ = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase="early",
    )

    assert errors == []
    intake = next(decision for decision in decisions if decision.role == "github_intake")
    assert intake.material
    assert intake.scope == "declared_github_code_source"
    assert intake.source_refs == ("code-source:github",)


def test_declared_github_code_source_yields_a_required_next_action(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    write_trace_with_code_source(round_dir, "github")
    decisions, errors, _ = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase="early",
    )
    assert errors == []
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase="early",
        generated_at="2026-09-07T00:00:00Z",
    )

    actions, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="supervisor_feedback",
        case_id="case-a",
        round_id="round-a",
    )

    assert errors == []
    assert [action["role"] for action in actions] == ["github_intake"]
    assert actions[0]["required_artifact_path"] == "outputs/github_code_intake.md"
    assert actions[0]["severity"] == "required"


def test_real_github_evidence_keeps_its_own_scope(tmp_path: Path) -> None:
    """The declaration is a fallback for a round with nothing; evidence still wins."""
    round_dir = make_round(tmp_path)
    write_trace_with_code_source(round_dir, "github")
    (round_dir / "work" / "github-intake").mkdir(parents=True, exist_ok=True)
    (round_dir / "work" / "github-intake" / "snapshot-manifest.json").write_text("{}", encoding="utf-8")

    decisions, errors, _ = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase="early",
    )

    assert errors == []
    intake = next(decision for decision in decisions if decision.role == "github_intake")
    assert intake.scope == "github_or_pr_evidence"


def test_declared_code_source_applies_to_every_workflow_profile(tmp_path: Path) -> None:
    for profile in sorted(WORKFLOW_PROFILES):
        round_dir = make_round(tmp_path / profile)
        write_trace_with_code_source(round_dir, "github")
        assert "github_intake" in material_roles(round_dir, workflow_profile=profile), profile


def test_an_unknown_declared_code_source_is_ignored_rather_than_failing(tmp_path: Path) -> None:
    """An undeclared or unreadable value is the documented default, like the review phase."""
    round_dir = make_round(tmp_path)
    write_trace_with_code_source(round_dir, "gitlab")

    assert "github_intake" not in material_roles(round_dir)


def test_an_empty_code_workspace_preparation_does_not_make_the_code_roles_material(tmp_path: Path) -> None:
    """prepare-code-workspace writes its markers even when it prepares nothing.

    Before this, running it on a round whose code had not been fetched activated both code
    reviews on no code at all, and the code-bearing contract then blocked the round.
    """
    round_dir = make_round(tmp_path)
    write_code_workspace(round_dir, sources={}, code_file=False)

    roles = material_roles(round_dir)

    assert "code_consistency" not in roles
    assert "code_quality" not in roles


def test_a_prepared_code_source_still_makes_the_code_roles_material(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    write_code_workspace(
        round_dir,
        sources={"inputs/src.zip": {"target": "work/code/src", "fingerprint": "a"}},
        code_file=False,
    )

    roles = material_roles(round_dir)

    assert {"code_consistency", "code_quality"} <= roles


def test_code_checked_out_without_a_prepare_manifest_still_counts(tmp_path: Path) -> None:
    """import-github-code checks out under work/code without writing the prepare manifest."""
    round_dir = make_round(tmp_path)
    write_code_workspace(round_dir, sources={}, code_file=True)

    roles = material_roles(round_dir)

    assert {"code_consistency", "code_quality"} <= roles


def test_a_checked_out_repository_is_code_evidence_without_a_prepare_marker(tmp_path: Path) -> None:
    """import-github-code writes no prepare marker; requiring one dead-ended the documented path.

    The ref used to be the `work/code` directory, which `source_sha256` cannot hash, so the
    written decision failed its own validation before `prepare-code-workspace` had run.
    The import's snapshot manifest is the file that fingerprints the checkout.
    """
    round_dir = make_round(tmp_path)
    write_github_checkout(round_dir)

    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )

    assert errors == []
    code = {decision.role: decision for decision in decisions if decision.role.startswith("code_")}
    assert code["code_consistency"].material
    assert code["code_quality"].material
    assert code["code_consistency"].source_refs == ("work/github-intake/snapshot-manifest.json",)

    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-05-11T00:00:00Z",
    )
    index, index_errors = load_review_materiality_index(
        round_dir, case_id="case-a", round_id="round-a", workflow_profile="supervisor_feedback"
    )
    assert index is not None
    assert index_errors == []
    snapshot = round_dir / "work" / "github-intake" / "snapshot-manifest.json"
    stored = next(item for item in index["decisions"] if item["role"] == "code_consistency")
    assert stored["source_sha256"] == {"work/github-intake/snapshot-manifest.json": sha256_file(snapshot)}


def test_code_refs_keep_the_github_snapshot_next_to_earlier_prepare_markers(tmp_path: Path) -> None:
    """Markers from a preparation that ran before the import do not fingerprint the checkout."""
    round_dir = make_round(tmp_path)
    write_github_checkout(round_dir)
    write_code_workspace(round_dir, sources={}, code_file=False)

    decisions, errors, _ = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )

    assert errors == []
    code = next(decision for decision in decisions if decision.role == "code_consistency")
    assert code.source_refs == (
        "work/code/.prepare-code-workspace-manifest.json",
        "work/code_workspace.md",
        "work/github-intake/snapshot-manifest.json",
    )


def test_code_no_producer_recorded_stops_with_the_command_that_records_it(tmp_path: Path) -> None:
    """A directory has no hash; the round must name the fix instead of failing validation later."""
    for recorded_elsewhere in (False, True):
        round_dir = make_round(tmp_path / str(recorded_elsewhere))
        if recorded_elsewhere:
            # A snapshot manifest that records no checkout under work/code does not vouch for it.
            write_github_checkout(round_dir, recorded=False)
        else:
            checkout = round_dir / "work" / "code" / "copied"
            checkout.mkdir(parents=True)
            (checkout / "main.py").write_text("x = 1\n", encoding="utf-8")

        _, errors, _ = build_materiality_decisions(
            round_dir,
            case_id="case-a",
            round_id="round-a",
            workflow_profile="supervisor_feedback",
        )

        assert len(errors) == 1, recorded_elsewhere
        assert "scripts/prepare-code-workspace" in errors[0]


def test_a_snapshot_record_does_not_vouch_for_code_that_replaced_its_checkout(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    checkout = write_github_checkout(round_dir)
    shutil.rmtree(checkout)
    other = round_dir / "work" / "code" / "unpacked"
    other.mkdir()
    (other / "main.py").write_text("x = 1\n", encoding="utf-8")

    _, errors, _ = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )

    assert len(errors) == 1
    assert "no producer recorded" in errors[0]


def test_a_corrupt_github_snapshot_is_reported_as_corrupt(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    write_github_checkout(round_dir)
    (round_dir / "work" / "github-intake" / "snapshot-manifest.json").write_text("{", encoding="utf-8")

    _, errors, _ = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )

    assert len(errors) == 1
    assert "snapshot-manifest.json" in errors[0]
    assert "no producer recorded" not in errors[0]


def test_a_snapshot_that_is_not_utf8_is_reported_rather_than_raised(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    write_github_checkout(round_dir)
    (round_dir / "work" / "github-intake" / "snapshot-manifest.json").write_bytes(b"\xff\xfe{")

    _, errors, _ = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
    )

    assert len(errors) == 1
    assert "snapshot-manifest.json" in errors[0]


def test_github_intake_inventories_are_not_evaluation_tables(tmp_path: Path) -> None:
    """`changed-files.tsv` is an import inventory; any `.tsv` used to summon the quantitative role."""
    round_dir = make_round(tmp_path)
    write_github_checkout(round_dir)
    (round_dir / "inputs" / "github" / "prs").mkdir(parents=True)
    (round_dir / "inputs" / "github" / "prs" / "files.csv").write_text("path\n", encoding="utf-8")

    assert "quantitative_claims" not in material_roles(round_dir)

    (round_dir / "work" / "results.tsv").write_text("run\taccuracy\n", encoding="utf-8")

    assert "quantitative_claims" in material_roles(round_dir)


def test_code_evidence_detection_is_language_blind(tmp_path: Path) -> None:
    """A suffix allowlist would drop both mandatory code roles for an unlisted language.

    `CODE_SUFFIX_LANGUAGES` omits hardware description, Dart, web and shell sources, so a
    thesis in any of them would pass every gate with no code review and no limitation.
    """
    for index, filename in enumerate(("top.vhd", "main.dart", "run.sh", "app.svelte", "solver.py")):
        round_dir = make_round(tmp_path / str(index))
        write_github_checkout(round_dir, filename)

        assert {"code_consistency", "code_quality"} <= material_roles(round_dir), filename


def test_a_workspace_holding_only_skipped_directories_is_not_code_evidence(tmp_path: Path) -> None:
    round_dir = make_round(tmp_path)
    vendored = round_dir / "work" / "code" / "checkout" / "node_modules"
    vendored.mkdir(parents=True)
    (vendored / "index.js").write_text("x\n", encoding="utf-8")

    assert "code_consistency" not in material_roles(round_dir)


def test_a_declared_code_source_next_action_resolves_with_a_typed_limitation(tmp_path: Path) -> None:
    """The declaration blocks, so the documented escape has to be asserted, not assumed."""
    round_dir = make_round(tmp_path)
    write_trace_with_code_source(round_dir, "github")
    write_json(
        round_dir / "work" / "review_manifest.json",
        {
            "schema_version": "review-manifest-v1",
            "case_id": "case-a",
            "round_id": "round-a",
            "workflow_limitations": [
                {
                    "type": "unavailable_evidence",
                    "scope": "github_intake",
                    "trigger": "materiality_next_action",
                    "required_for": ["supervisor_feedback"],
                    "description": "The declared repository was not reachable in this round.",
                    "impact": "No code evidence; code findings are out of scope for this round.",
                    "status": "accepted",
                    "accepted_by": "test-reviewer",
                }
            ],
        },
    )

    decisions, errors, phase = build_materiality_decisions(
        round_dir,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase="early",
    )
    assert errors == []
    write_materiality_decisions(
        round_dir,
        decisions,
        case_id="case-a",
        round_id="round-a",
        workflow_profile="supervisor_feedback",
        phase=phase,
        generated_at="2026-09-07T00:00:00Z",
    )

    actions, action_errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile="supervisor_feedback",
        case_id="case-a",
        round_id="round-a",
    )

    assert action_errors == []
    assert actions == []
