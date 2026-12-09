import json
from pathlib import Path
from typing import Any

import pytest
from thesis_review_workflow.cli import write_review_approval
from thesis_review_workflow.cli.init_review_manifest import (
    helper_dependency_hashes,
    repo_root_from_round,
    workflow_checker_version,
)
from thesis_review_workflow.review_approvals import (
    APPROVAL_PROFILES,
    REVIEW_APPROVAL_SCHEMA,
    build_review_approval_payload,
    required_checks_for_review_approval,
    reviewer_matches_generator,
    sha256_file,
    validate_required_checks,
    validate_review_approval_payload,
    validate_review_approval_with_manifest,
)
from thesis_review_workflow.review_delta import review_delta_snapshot_rel


def make_case(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    case_dir = root / "cases" / "case-a"
    round_dir = case_dir / "rounds" / "round-a"
    round_dir.mkdir(parents=True)
    case_dir.joinpath("case.md").write_text("Reviewer profile: default\n", encoding="utf-8")
    case_dir.joinpath("current-round.txt").write_text("round-a\n", encoding="utf-8")
    return round_dir


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def helper_check(name: str, output: Path, rel_output: str) -> dict[str, object]:
    return {
        "check": name,
        "status": "passed",
        "exit_code": 0,
        "checked_at": "2026-05-11T12:00:00Z",
        "target_artifacts": [rel_output],
        "target_sha256": {rel_output: sha256_file(output)},
    }


def helper_check_record(name: str, round_dir: Path, targets: list[str]) -> dict[str, object]:
    return {
        "check": name,
        "status": "passed",
        "exit_code": 0,
        "checked_at": "2026-05-11T12:00:00Z",
        "target_artifacts": targets,
        "target_sha256": {target: sha256_file(round_dir / target) for target in targets},
    }


@pytest.fixture
def feedback_round(tmp_path: Path, monkeypatch) -> Path:
    round_dir = make_case(tmp_path)
    root = round_dir.parents[3]
    monkeypatch.setattr(write_review_approval, "repo_root", lambda: root)
    output = round_dir / "outputs" / "feedback_student.md"
    draft = round_dir / "work" / "feedback_student_draft.md"
    output.parent.mkdir()
    draft.parent.mkdir()
    output.write_text("# Reviewed feedback\n", encoding="utf-8")
    draft.write_text("# Draft feedback\n", encoding="utf-8")
    write_json(
        round_dir / "work" / "review_manifest.json",
        {
            "schema_version": "review-manifest-v1",
            "case_id": "case-a",
            "round_id": "round-a",
            "artifacts": [
                {
                    "path": "outputs/feedback_student.md",
                    "review_scope": "sendable_final",
                    "generated_by": [
                        {
                            "role": "thesis-supervisor-feedback",
                            "agent": "generator-agent",
                            "contribution": "generation",
                        }
                    ],
                }
            ],
            "helper_checks": [
                helper_check("check-supervisor-ready", output, "outputs/feedback_student.md"),
                helper_check("check-feedback-language", output, "outputs/feedback_student.md"),
                helper_check("check-feedback-output", output, "outputs/feedback_student.md"),
            ],
        },
    )

    return round_dir


def approve_feedback(*args: str) -> int:
    return write_review_approval.main(
        [
            "--profile",
            "supervisor-feedback",
            "--check",
            "check-supervisor-ready",
            "--check",
            "check-feedback-language",
            "--check",
            "check-feedback-output",
            "--timestamp",
            "2026-05-11T12:00:00Z",
            *args,
            "case-a",
            "round-a",
        ]
    )


@pytest.mark.parametrize("provider", ["codex", "human", "other"])
def test_write_review_approval_creates_hash_bound_supervisor_record(feedback_round: Path, provider: str) -> None:
    round_dir = feedback_round
    output = round_dir / "outputs/feedback_student.md"
    draft = round_dir / "work/feedback_student_draft.md"
    assert approve_feedback("--provider", provider, "--reviewer-agent", "review-agent") == 0
    payload = json.loads((round_dir / "work" / "reviews" / "supervisor_feedback_review.json").read_text())
    assert payload["schema_version"] == REVIEW_APPROVAL_SCHEMA
    assert payload["reviewed_artifact_sha256"] == sha256_file(output)
    assert payload["review_basis_sha256"] == sha256_file(draft)
    assert payload["checks_observed"] == [
        "check-feedback-language",
        "check-feedback-output",
        "check-supervisor-ready",
    ]


FEEDBACK_PROFILE = APPROVAL_PROFILES["supervisor-feedback"]
SIGNOFF_REL = "work/reviews/signoffs/agent-1.json"
SIGNED_AT = "2026-05-11T12:00:00Z"


@pytest.mark.parametrize("name", ["supervisor-feedback", "supervisor-report", "opponent-report-review"])
def test_missing_provider_refuses_and_preserves_prior_approval(tmp_path: Path, monkeypatch, capsys, name: str) -> None:
    round_dir = make_case(tmp_path)
    monkeypatch.setattr(write_review_approval, "repo_root", lambda: round_dir.parents[3])
    profile = APPROVAL_PROFILES[name]
    basis = round_dir / profile.review_basis_candidates[0]
    basis.parent.mkdir(parents=True)
    basis.write_text("Reviewed draft", encoding="utf-8")
    approval = round_dir / profile.approval_path
    write_json(approval, {"verdict": "approved", "reviewer_agent": "previous-reviewer"})
    prior = approval.read_bytes()

    assert write_review_approval.main(["--profile", name, "--reviewer-agent", "review-agent", "case-a", "round-a"]) == 1
    message = capsys.readouterr().out
    assert name in message and "--provider codex" in message and "--provider claude" in message
    assert approval.read_bytes() == prior


def test_human_reviewer_can_approve_without_provider(feedback_round: Path) -> None:
    assert approve_feedback("--human-reviewer", "supervisor") == 0
    approval = json.loads((feedback_round / FEEDBACK_PROFILE.approval_path).read_text(encoding="utf-8"))
    assert approval["human_reviewer"] == "supervisor"


def test_opponent_materials_can_be_approved_without_provider(tmp_path: Path, monkeypatch) -> None:
    round_dir = make_case(tmp_path)
    monkeypatch.setattr(write_review_approval, "repo_root", lambda: round_dir.parents[3])
    profile = APPROVAL_PROFILES["opponent-materials"]
    output = profile.reviewed_artifact_path
    trace = "work/opponent_report_trace.json"
    for rel in (output, profile.review_basis_candidates[0], trace):
        path = round_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}\n", encoding="utf-8")
    write_json(
        round_dir / "work/review_manifest.json",
        {
            "helper_checks": [
                helper_check_record("check-round-ready", round_dir, [output]),
                helper_check_record("check-opponent-materials", round_dir, [output]),
                helper_check_record("check-opponent-report:canonical", round_dir, [output, trace]),
            ]
        },
    )
    args = ["--profile", profile.profile, "--reviewer-agent", "review-agent", "case-a", "round-a"]
    for name in profile.required_checks:
        args.extend(["--check", name])
    assert write_review_approval.main(args) == 0
    assert (round_dir / profile.approval_path).is_file()


@pytest.fixture
def signed_feedback(feedback_round: Path) -> Path:
    write_json(
        feedback_round / SIGNOFF_REL,
        {
            "schema_version": "reviewer-signoff-v1",
            "agent_id": "agent-1",
            "agent_type": "thesis-supervisor-feedback-reviewer",
            "profile": "supervisor-feedback",
            "signed_at": SIGNED_AT,
            "handback_sha256": "a" * 64,
            "files": {
                rel: sha256_file(feedback_round / rel)
                for rel in (FEEDBACK_PROFILE.reviewed_artifact_path, *FEEDBACK_PROFILE.review_basis_candidates)
            },
        },
    )
    return feedback_round


def test_claude_approval_uses_the_matching_signoff(signed_feedback: Path) -> None:
    for label, artifact, stamp in [
        ("prior", FEEDBACK_PROFILE.reviewed_artifact_path, "2026-05-11T11:59:59Z"),
        ("prior-naive", FEEDBACK_PROFILE.reviewed_artifact_path, "2026-05-11T11:59:59"),
        ("other", "outputs/other.md", SIGNED_AT),
        ("other-malformed", "outputs/other.md", "unknown"),
    ]:
        write_json(
            signed_feedback / f"work/review_deltas/{label}.json",
            {"current_artifact_path": artifact, "generated_at": stamp},
        )
    assert approve_feedback("--provider", "claude", "--run-id", "agent-1") == 0
    approval = json.loads((signed_feedback / FEEDBACK_PROFILE.approval_path).read_text(encoding="utf-8"))
    assert approval["reviewer_agent"] == FEEDBACK_PROFILE.claude_agent_type
    assert approval["run_id"] == "agent-1"
    final = signed_feedback / FEEDBACK_PROFILE.reviewed_artifact_path
    assert approval["reviewed_artifact_sha256"] == sha256_file(final)


def test_claude_approval_refuses_different_reviewer_agent(signed_feedback: Path, capsys) -> None:
    result = approve_feedback("--provider", "claude", "--run-id", "agent-1", "--reviewer-agent", "other-agent")
    assert result == 1
    expected = f"'other-agent' differs from sign-off agent_type '{FEEDBACK_PROFILE.claude_agent_type}'"
    assert expected in capsys.readouterr().out
    assert not (signed_feedback / FEEDBACK_PROFILE.approval_path).exists()


def test_human_reviewer_with_claude_signoff(signed_feedback: Path, capsys) -> None:
    args = ("--provider", "claude", "--run-id", "agent-1", "--human-reviewer", "supervisor")
    assert approve_feedback(*args) == 0
    approval = json.loads((signed_feedback / FEEDBACK_PROFILE.approval_path).read_text(encoding="utf-8"))
    assert approval["reviewer_agent"] == "human:supervisor"
    assert approval["human_reviewer"] == "supervisor"
    assert approval["run_id"] == "agent-1"
    assert approve_feedback(*args, "--reviewer-agent", FEEDBACK_PROFILE.claude_agent_type) == 1
    assert "use only one of --reviewer-agent or --human-reviewer" in capsys.readouterr().out


def test_signed_run_cannot_approve_its_generation(signed_feedback: Path, capsys) -> None:
    args = ("--provider", "claude", "--run-id", "agent-1")
    assert approve_feedback(*args) == 0
    approval_path = signed_feedback / FEEDBACK_PROFILE.approval_path
    approval = json.loads(approval_path.read_text(encoding="utf-8"))
    manifest_path = signed_feedback / "work/review_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["artifacts"][0]["generated_by"][0]["agent"] = "agent-1"
    write_json(manifest_path, manifest)

    error = "reviewer identity matches the recorded generator"
    errors = validate_review_approval_with_manifest(
        approval, FEEDBACK_PROFILE.approval_path, signed_feedback, manifest=manifest
    )
    assert f"{FEEDBACK_PROFILE.approval_path}: {error}" in errors
    approval_path.unlink()
    assert approve_feedback(*args) == 1
    assert error in capsys.readouterr().out
    assert not approval_path.exists()


def test_json_before_snapshot_allows_claude_approval(signed_feedback: Path) -> None:
    snapshot = review_delta_snapshot_rel(SIGNED_AT, "evidence_challenge", suffix=".json")
    write_json(signed_feedback / snapshot, {"previous": "artifact contents"})
    assert approve_feedback("--provider", "claude", "--run-id", "agent-1") == 0


def test_approval_cannot_rebind_an_edit_during_payload_construction(signed_feedback: Path, monkeypatch) -> None:
    assert approve_feedback("--provider", "codex", "--reviewer-agent", "review-agent") == 0
    approval = signed_feedback / FEEDBACK_PROFILE.approval_path
    prior = approval.read_bytes()
    check = write_review_approval.require_reviewer_signoff

    def edit_after_check(round_dir, profile, run_id, basis):
        signoff = check(round_dir, profile, run_id, basis)
        (round_dir / basis).write_text("Concurrent draft edit", encoding="utf-8")
        return signoff

    monkeypatch.setattr(write_review_approval, "require_reviewer_signoff", edit_after_check)
    assert approve_feedback("--provider", "claude", "--run-id", "agent-1") == 1
    assert approval.read_bytes() == prior


@pytest.mark.parametrize(
    ("provider", "run_id", "error"),
    [
        ("claude", "", "--run-id is required"),
        ("claude", "absent", "no reviewer sign-off"),
        ("claude", "../agent-1", "invalid reviewer --run-id"),
        (" Claude ", "absent", "no reviewer sign-off"),
    ],
)
def test_claude_approval_requires_a_run_signoff(
    feedback_round: Path, provider: str, run_id: str, error: str, capsys
) -> None:
    assert approve_feedback("--provider", "codex", "--reviewer-agent", "review-agent") == 0
    approval = feedback_round / FEEDBACK_PROFILE.approval_path
    prior = approval.read_bytes()
    assert approve_feedback("--provider", provider, "--run-id", run_id) == 1
    assert error in capsys.readouterr().out
    assert approval.read_bytes() == prior


def assert_signoff_refusal(round_dir: Path, expected: str, capsys) -> None:
    approval = round_dir / FEEDBACK_PROFILE.approval_path
    prior = approval.read_bytes()
    assert approve_feedback("--provider", "claude", "--run-id", "agent-1") == 1
    assert capsys.readouterr().out.rstrip().endswith(f"ERROR: {expected}. Re-run the review.")
    assert approval.read_bytes() == prior


@pytest.mark.parametrize("rel", [FEEDBACK_PROFILE.reviewed_artifact_path, *FEEDBACK_PROFILE.review_basis_candidates])
def test_edit_after_signoff_refuses_approval(signed_feedback: Path, rel: str, capsys) -> None:
    assert approve_feedback("--provider", "codex", "--reviewer-agent", "review-agent") == 0
    (signed_feedback / rel).write_text("Edited", encoding="utf-8")
    assert_signoff_refusal(signed_feedback, f"{rel}: hash differs from reviewer sign-off {SIGNOFF_REL}", capsys)


def test_basis_absent_from_signoff_refuses(signed_feedback: Path, capsys) -> None:
    assert approve_feedback("--provider", "codex", "--reviewer-agent", "review-agent") == 0
    path = signed_feedback / SIGNOFF_REL
    record = json.loads(path.read_text(encoding="utf-8"))
    basis = FEEDBACK_PROFILE.review_basis_candidates[0]
    del record["files"][basis]
    write_json(path, record)
    assert_signoff_refusal(signed_feedback, f"{basis}: path missing from reviewer sign-off {SIGNOFF_REL}", capsys)


def test_wrong_reviewer_type_refuses(signed_feedback: Path, capsys) -> None:
    assert approve_feedback("--provider", "codex", "--reviewer-agent", "review-agent") == 0
    path = signed_feedback / SIGNOFF_REL
    record = json.loads(path.read_text(encoding="utf-8"))
    record["agent_type"] = "thesis-opponent-report-reviewer"
    write_json(path, record)
    error = f"{SIGNOFF_REL}: wrong agent type, expected {FEEDBACK_PROFILE.claude_agent_type}"
    assert_signoff_refusal(signed_feedback, error, capsys)


@pytest.mark.parametrize(
    ("rel", "error"),
    [(SIGNOFF_REL, "unreadable reviewer sign-off"), ("work/review_deltas/broken.json", "unreadable review delta")],
)
def test_unreadable_record_refuses_approval(signed_feedback: Path, rel: str, error: str, capsys) -> None:
    assert approve_feedback("--provider", "codex", "--reviewer-agent", "review-agent") == 0
    path = signed_feedback / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\xff")
    assert_signoff_refusal(signed_feedback, f"{error} {rel}", capsys)


@pytest.mark.parametrize("timestamp", [{}, {"generated_at": "unknown"}])
def test_unreadable_timestamp_on_reviewed_artifact_refuses(signed_feedback: Path, timestamp: dict, capsys) -> None:
    assert approve_feedback("--provider", "codex", "--reviewer-agent", "review-agent") == 0
    rel = "work/review_deltas/change.json"
    write_json(signed_feedback / rel, {"current_artifact_path": FEEDBACK_PROFILE.reviewed_artifact_path, **timestamp})
    assert_signoff_refusal(signed_feedback, f"unreadable review delta {rel}", capsys)


@pytest.mark.parametrize("stamp", [SIGNED_AT, "2026-05-11T12:00:01Z", "2026-05-11T12:00:00", "2026-05-11T12:00:01"])
def test_same_second_or_later_delta_invalidates_signoff(signed_feedback: Path, stamp: str, capsys) -> None:
    assert approve_feedback("--provider", "codex", "--reviewer-agent", "review-agent") == 0
    rel = "work/review_deltas/change.json"
    final = FEEDBACK_PROFILE.reviewed_artifact_path
    write_json(signed_feedback / rel, {"current_artifact_path": final, "generated_at": stamp})
    error = f"{rel}: delta at or after reviewer sign-off {SIGNOFF_REL} for {final}"
    assert_signoff_refusal(signed_feedback, error, capsys)


def test_write_review_approval_creates_theses_similarity_record(tmp_path: Path, monkeypatch) -> None:
    round_dir = make_case(tmp_path)
    root = round_dir.parents[3]
    monkeypatch.setattr(write_review_approval, "repo_root", lambda: root)
    output = round_dir / "outputs" / "theses_similarity_review.md"
    draft = round_dir / "work" / "theses_similarity" / "review_draft.md"
    output.parent.mkdir()
    draft.parent.mkdir(parents=True)
    output.write_text("# Theses.cz Similarity Review\n", encoding="utf-8")
    draft.write_text("# Draft Theses.cz Similarity Review\n", encoding="utf-8")
    write_json(
        round_dir / "work" / "review_manifest.json",
        {
            "schema_version": "review-manifest-v1",
            "case_id": "case-a",
            "round_id": "round-a",
            "artifacts": [
                {
                    "path": "outputs/theses_similarity_review.md",
                    "review_scope": "internal_only",
                    "generated_by": [
                        {
                            "role": "thesis-theses-similarity-review",
                            "agent": "generator-agent",
                            "contribution": "generation",
                        }
                    ],
                }
            ],
            "helper_checks": [
                helper_check("check-theses-similarity-report", output, "outputs/theses_similarity_review.md"),
            ],
        },
    )

    result = write_review_approval.main(
        [
            "--profile",
            "theses-similarity-review",
            "--provider",
            "claude",
            "--reviewer-agent",
            "review-agent",
            "--check",
            "check-theses-similarity-report",
            "--timestamp",
            "2026-05-12T12:00:00Z",
            "case-a",
            "round-a",
        ]
    )

    assert result == 0
    payload = json.loads((round_dir / "work" / "reviews" / "theses_similarity_review.json").read_text())
    assert payload["schema_version"] == REVIEW_APPROVAL_SCHEMA
    assert payload["reviewed_artifact_path"] == "outputs/theses_similarity_review.md"
    assert payload["reviewed_artifact_sha256"] == sha256_file(output)
    assert payload["review_basis_path"] == "work/theses_similarity/review_draft.md"
    assert payload["review_basis_sha256"] == sha256_file(draft)
    assert payload["reviewer_role"] == "evidence-calibration-reviewer"


def test_write_review_approval_prefers_clean_opponent_report_basis(tmp_path: Path, monkeypatch) -> None:
    round_dir = make_case(tmp_path)
    root = round_dir.parents[3]
    monkeypatch.setattr(write_review_approval, "repo_root", lambda: root)
    review_output = round_dir / "outputs" / "feedback_k_posudku.md"
    clean_basis = round_dir / "outputs" / "oponent_posudek_navrh.md"
    canonical_draft = round_dir / "work" / "oponent_posudek_draft.md"
    materials = round_dir / "outputs" / "oponent_podklady_revidovane.md"
    trace = round_dir / "work" / "opponent_report_trace.json"
    review_output.parent.mkdir(parents=True)
    canonical_draft.parent.mkdir(parents=True)
    review_output.write_text("# Report review\n", encoding="utf-8")
    clean_basis.write_text("# Clean report proposal\n", encoding="utf-8")
    canonical_draft.write_text("# Canonical draft\n", encoding="utf-8")
    materials.write_text("# Reviewed materials\n", encoding="utf-8")
    trace.write_text("{}\n", encoding="utf-8")
    write_json(
        round_dir / "work" / "review_manifest.json",
        {
            "schema_version": "review-manifest-v1",
            "case_id": "case-a",
            "round_id": "round-a",
            "artifacts": [
                {
                    "path": "outputs/feedback_k_posudku.md",
                    "review_scope": "standalone_final",
                    "generated_by": [{"role": "thesis-opponent-report-review", "agent": "generator-agent"}],
                }
            ],
            "helper_checks": [
                helper_check_record(
                    "check-opponent-report:canonical",
                    round_dir,
                    [
                        "work/opponent_report_trace.json",
                        "outputs/oponent_podklady_revidovane.md",
                        "work/oponent_posudek_draft.md",
                    ],
                ),
                helper_check_record(
                    "check-opponent-report:clean",
                    round_dir,
                    [
                        "work/opponent_report_trace.json",
                        "outputs/oponent_podklady_revidovane.md",
                        "outputs/oponent_posudek_navrh.md",
                    ],
                ),
            ],
        },
    )

    result = write_review_approval.main(
        [
            "--profile",
            "opponent-report-review",
            "--provider",
            "codex",
            "--reviewer-agent",
            "review-agent",
            "--check",
            "check-opponent-report:canonical",
            "--check",
            "check-opponent-report:clean",
            "--check",
            "check-review-wave.opponent-report.draft",
            "--timestamp",
            "2026-05-11T12:00:00Z",
            "case-a",
            "round-a",
        ]
    )

    assert result == 0
    payload = json.loads((round_dir / "work" / "reviews" / "opponent_report_review.json").read_text())
    assert payload["reviewed_artifact_path"] == "outputs/feedback_k_posudku.md"
    assert payload["review_basis_path"] == "outputs/oponent_posudek_navrh.md"
    assert payload["checks_observed"] == [
        "check-opponent-report:canonical",
        "check-opponent-report:clean",
        "check-review-wave.opponent-report.draft",
    ]


def test_write_review_approval_rejects_generic_opponent_report_check(
    tmp_path: Path,
    monkeypatch,
    capsys,
) -> None:
    round_dir = make_case(tmp_path)
    root = round_dir.parents[3]
    monkeypatch.setattr(write_review_approval, "repo_root", lambda: root)
    review_output = round_dir / "outputs" / "feedback_k_posudku.md"
    clean_basis = round_dir / "outputs" / "oponent_posudek_navrh.md"
    canonical_draft = round_dir / "work" / "oponent_posudek_draft.md"
    for path, text in (
        (review_output, "# Report review\n"),
        (clean_basis, "# Clean report proposal\n"),
        (canonical_draft, "# Canonical draft\n"),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    result = write_review_approval.main(
        [
            "--profile",
            "opponent-report-review",
            "--provider",
            "codex",
            "--reviewer-agent",
            "review-agent",
            "--check",
            "check-opponent-report",
            "case-a",
            "round-a",
        ]
    )

    assert result == 1
    output = capsys.readouterr().out
    assert "generic check-opponent-report is ambiguous" in output
    assert (
        "required checks: check-opponent-report:canonical, "
        "check-opponent-report:clean, check-review-wave.opponent-report.draft"
    ) in output
    assert not (round_dir / "work" / "reviews" / "opponent_report_review.json").exists()


def test_write_review_approval_requires_report_calibration_check_for_bound_report(tmp_path: Path, monkeypatch) -> None:
    round_dir = make_case(tmp_path)
    root = round_dir.parents[3]
    monkeypatch.setattr(write_review_approval, "repo_root", lambda: root)
    review_output = round_dir / "outputs" / "feedback_k_posudku.md"
    clean_basis = round_dir / "outputs" / "oponent_posudek_navrh.md"
    canonical_draft = round_dir / "work" / "oponent_posudek_draft.md"
    materials = round_dir / "outputs" / "oponent_podklady_revidovane.md"
    trace = round_dir / "work" / "opponent_report_trace.json"
    calibration_basis = round_dir / "work" / "report_calibration_basis.json"
    for path, text in (
        (review_output, "# Report review\n"),
        (clean_basis, "# Clean report proposal\n"),
        (canonical_draft, "# Canonical draft\n"),
        (materials, "# Reviewed materials\n"),
        (calibration_basis, "{}\n"),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    trace.write_text('{"report_calibration_basis_path": "work/report_calibration_basis.json"}\n', encoding="utf-8")
    common_helpers = [
        helper_check_record(
            "check-opponent-report:canonical",
            round_dir,
            [
                "work/opponent_report_trace.json",
                "outputs/oponent_podklady_revidovane.md",
                "work/oponent_posudek_draft.md",
                "work/report_calibration_basis.json",
            ],
        ),
        helper_check_record(
            "check-opponent-report:clean",
            round_dir,
            [
                "work/opponent_report_trace.json",
                "outputs/oponent_podklady_revidovane.md",
                "outputs/oponent_posudek_navrh.md",
                "work/report_calibration_basis.json",
            ],
        ),
        helper_check_record(
            "check-report-calibration",
            round_dir,
            [
                "work/report_calibration_basis.json",
                "work/oponent_posudek_draft.md",
                "outputs/oponent_posudek_navrh.md",
            ],
        ),
    ]
    write_json(
        round_dir / "work" / "review_manifest.json",
        {
            "schema_version": "review-manifest-v1",
            "case_id": "case-a",
            "round_id": "round-a",
            "artifacts": [
                {
                    "path": "outputs/feedback_k_posudku.md",
                    "review_scope": "standalone_final",
                    "generated_by": [{"role": "thesis-opponent-report-review", "agent": "generator-agent"}],
                }
            ],
            "helper_checks": common_helpers,
        },
    )

    missing_result = write_review_approval.main(
        [
            "--profile",
            "opponent-report-review",
            "--provider",
            "codex",
            "--reviewer-agent",
            "review-agent",
            "--check",
            "check-opponent-report:canonical",
            "--check",
            "check-opponent-report:clean",
            "--check",
            "check-review-wave.opponent-report.draft",
            "--timestamp",
            "2026-05-11T12:00:00Z",
            "case-a",
            "round-a",
        ]
    )
    assert missing_result == 1
    assert not (round_dir / "work" / "reviews" / "opponent_report_review.json").exists()

    result = write_review_approval.main(
        [
            "--profile",
            "opponent-report-review",
            "--provider",
            "codex",
            "--reviewer-agent",
            "review-agent",
            "--check",
            "check-opponent-report:canonical",
            "--check",
            "check-opponent-report:clean",
            "--check",
            "check-report-calibration",
            "--check",
            "check-review-wave.opponent-report.draft",
            "--timestamp",
            "2026-05-11T12:00:00Z",
            "case-a",
            "round-a",
        ]
    )

    assert result == 0
    payload = json.loads((round_dir / "work" / "reviews" / "opponent_report_review.json").read_text())
    assert payload["checks_observed"] == [
        "check-opponent-report:canonical",
        "check-opponent-report:clean",
        "check-report-calibration",
        "check-review-wave.opponent-report.draft",
    ]


def test_write_review_approval_requires_report_calibration_check_for_not_applicable_trace(
    tmp_path: Path,
    monkeypatch,
) -> None:
    round_dir = make_case(tmp_path)
    root = round_dir.parents[3]
    monkeypatch.setattr(write_review_approval, "repo_root", lambda: root)
    review_output = round_dir / "outputs" / "feedback_k_posudku.md"
    clean_basis = round_dir / "outputs" / "oponent_posudek_navrh.md"
    canonical_draft = round_dir / "work" / "oponent_posudek_draft.md"
    materials = round_dir / "outputs" / "oponent_podklady_revidovane.md"
    trace = round_dir / "work" / "opponent_report_trace.json"
    operator_note = round_dir / "notes" / "opponent-report-operator-feedback.md"
    for path, text in (
        (review_output, "# Report review\n"),
        (clean_basis, "# Clean report proposal\n"),
        (canonical_draft, "# Canonical draft\n"),
        (materials, "# Reviewed materials\n"),
        (operator_note, "# Operator feedback\n"),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    trace.write_text(
        '{"report_calibration_limitation": {"type": "no_applicable_profile_or_operator_calibration", '
        '"calibration_scope": "opponent_report"}}\n',
        encoding="utf-8",
    )
    common_helpers = [
        helper_check_record(
            "check-opponent-report:canonical",
            round_dir,
            [
                "work/opponent_report_trace.json",
                "outputs/oponent_podklady_revidovane.md",
                "work/oponent_posudek_draft.md",
            ],
        ),
        helper_check_record(
            "check-opponent-report:clean",
            round_dir,
            [
                "work/opponent_report_trace.json",
                "outputs/oponent_podklady_revidovane.md",
                "outputs/oponent_posudek_navrh.md",
            ],
        ),
        helper_check_record(
            "check-report-calibration",
            round_dir,
            [
                "work/opponent_report_trace.json",
                "notes/opponent-report-operator-feedback.md",
            ],
        ),
    ]
    write_json(
        round_dir / "work" / "review_manifest.json",
        {
            "schema_version": "review-manifest-v1",
            "case_id": "case-a",
            "round_id": "round-a",
            "artifacts": [
                {
                    "path": "outputs/feedback_k_posudku.md",
                    "review_scope": "standalone_final",
                    "generated_by": [{"role": "thesis-opponent-report-review", "agent": "generator-agent"}],
                }
            ],
            "helper_checks": common_helpers,
        },
    )

    missing_result = write_review_approval.main(
        [
            "--profile",
            "opponent-report-review",
            "--provider",
            "codex",
            "--reviewer-agent",
            "review-agent",
            "--check",
            "check-opponent-report:canonical",
            "--check",
            "check-opponent-report:clean",
            "--check",
            "check-review-wave.opponent-report.draft",
            "--timestamp",
            "2026-05-11T12:00:00Z",
            "case-a",
            "round-a",
        ]
    )
    assert missing_result == 1

    result = write_review_approval.main(
        [
            "--profile",
            "opponent-report-review",
            "--provider",
            "codex",
            "--reviewer-agent",
            "review-agent",
            "--check",
            "check-opponent-report:canonical",
            "--check",
            "check-opponent-report:clean",
            "--check",
            "check-report-calibration",
            "--check",
            "check-review-wave.opponent-report.draft",
            "--timestamp",
            "2026-05-11T12:00:00Z",
            "case-a",
            "round-a",
        ]
    )

    assert result == 0


def test_review_approval_requires_mode_specific_opponent_report_targets(tmp_path: Path) -> None:
    round_dir = make_case(tmp_path)
    clean_basis = round_dir / "outputs" / "oponent_posudek_navrh.md"
    clean_basis.parent.mkdir(parents=True)
    clean_basis.write_text("# Clean report proposal\n", encoding="utf-8")
    manifest = {
        "helper_checks": [
            helper_check_record("check-opponent-report:clean", round_dir, ["outputs/oponent_posudek_navrh.md"])
        ]
    }

    errors = validate_required_checks(
        required_checks=("check-opponent-report:clean",),
        checks_observed=["check-opponent-report:clean"],
        rel_path="work/reviews/opponent_report_review.json",
        round_dir=round_dir,
        reviewed_artifact_path="outputs/feedback_k_posudku.md",
        manifest=manifest,
    )

    assert (
        "work/reviews/opponent_report_review.json: helper check check-opponent-report:clean "
        "missing required target artifact work/opponent_report_trace.json"
    ) in errors
    assert (
        "work/reviews/opponent_report_review.json: helper check check-opponent-report:clean "
        "missing required target artifact outputs/oponent_podklady_revidovane.md"
    ) in errors


def test_review_approval_rejects_unexpected_known_observed_check(tmp_path: Path) -> None:
    round_dir = make_case(tmp_path)
    clean_basis = round_dir / "outputs" / "oponent_posudek_navrh.md"
    materials = round_dir / "outputs" / "oponent_podklady_revidovane.md"
    trace = round_dir / "work" / "opponent_report_trace.json"
    for path, text in (
        (clean_basis, "# Clean report proposal\n"),
        (materials, "# Reviewed materials\n"),
        (trace, "{}\n"),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    manifest = {
        "helper_checks": [
            helper_check_record(
                "check-opponent-report:clean",
                round_dir,
                [
                    "work/opponent_report_trace.json",
                    "outputs/oponent_podklady_revidovane.md",
                    "outputs/oponent_posudek_navrh.md",
                ],
            )
        ]
    }

    errors = validate_required_checks(
        required_checks=("check-opponent-report:clean",),
        checks_observed=["check-opponent-report:clean", "check-round-ready"],
        rel_path="work/reviews/opponent_report_review.json",
        round_dir=round_dir,
        reviewed_artifact_path="outputs/feedback_k_posudku.md",
        manifest=manifest,
    )

    assert any("unexpected observed check check-round-ready" in error for error in errors)


def test_review_approval_wave_route_checks_are_observed_only(tmp_path: Path) -> None:
    round_dir = make_case(tmp_path)

    errors = validate_required_checks(
        required_checks=("check-review-wave.opponent-report.draft",),
        checks_observed=["check-review-wave.opponent-report.draft"],
        rel_path="work/reviews/opponent_report_review.json",
        round_dir=round_dir,
        reviewed_artifact_path="outputs/feedback_k_posudku.md",
        manifest=None,
    )

    assert errors == []


def test_review_approval_rejects_opponent_wave_check_for_supervisor_profile(tmp_path: Path) -> None:
    round_dir = make_case(tmp_path)

    errors = validate_required_checks(
        required_checks=("check-supervisor-ready",),
        checks_observed=["check-supervisor-ready", "check-review-wave.opponent-report.draft"],
        rel_path="work/reviews/supervisor_feedback_review.json",
        round_dir=round_dir,
        reviewed_artifact_path="outputs/feedback_student.md",
        manifest={"helper_checks": []},
    )

    assert any("unexpected observed check check-review-wave.opponent-report.draft" in error for error in errors)


def test_review_approval_requires_theses_checker_summary_when_trace_bound(tmp_path: Path) -> None:
    round_dir = make_case(tmp_path)
    trace = round_dir / "work" / "opponent_report_trace.json"
    trace.parent.mkdir(parents=True)
    trace.write_text(
        '{"technical_report_scope_basis": {"status": "checker_summary", '
        '"summary_path": "work/theses_checker_summary.json"}}\n',
        encoding="utf-8",
    )

    required = required_checks_for_review_approval(
        APPROVAL_PROFILES["opponent-report-review"],
        round_dir,
        "outputs/oponent_posudek_navrh.md",
    )

    assert "check-theses-checker-summary" in required


def test_review_approval_requires_theses_checker_summary_helper_target(tmp_path: Path) -> None:
    round_dir = make_case(tmp_path)
    summary = round_dir / "work" / "theses_checker_summary.json"
    trace = round_dir / "work" / "opponent_report_trace.json"
    summary.parent.mkdir(parents=True)
    summary.write_text("{}\n", encoding="utf-8")
    trace.write_text(
        '{"technical_report_scope_basis": {"status": "checker_summary", '
        '"summary_path": "work/theses_checker_summary.json"}}\n',
        encoding="utf-8",
    )
    manifest = {
        "helper_checks": [
            helper_check_record(
                "check-theses-checker-summary",
                round_dir,
                [],
            )
        ]
    }

    errors = validate_required_checks(
        required_checks=("check-theses-checker-summary",),
        checks_observed=["check-theses-checker-summary"],
        rel_path="work/reviews/opponent_report_review.json",
        round_dir=round_dir,
        reviewed_artifact_path="outputs/feedback_k_posudku.md",
        manifest=manifest,
    )

    assert (
        "work/reviews/opponent_report_review.json: helper check check-theses-checker-summary "
        "must record target_artifacts"
    ) in errors


def test_review_approval_checks_theses_checker_summary_dependency_freshness(tmp_path: Path) -> None:
    round_dir = make_case(tmp_path)
    source = round_dir / "notes" / "theses-checker-output.txt"
    checked_pdf = round_dir / "inputs" / "thesis.pdf"
    summary = round_dir / "work" / "theses_checker_summary.json"
    trace = round_dir / "work" / "opponent_report_trace.json"
    for path, text in (
        (source, "Normostrany: 42.5\n"),
        (checked_pdf, "Rendered thesis PDF fixture\n"),
        (
            summary,
            json.dumps(
                {
                    "source_refs": ["notes/theses-checker-output.txt", "inputs/thesis.pdf"],
                    "source_artifact": {"path": "notes/theses-checker-output.txt"},
                    "checked_pdf": {"path": "inputs/thesis.pdf"},
                }
            )
            + "\n",
        ),
        (
            trace,
            '{"technical_report_scope_basis": {"status": "checker_summary", '
            '"summary_path": "work/theses_checker_summary.json"}}\n',
        ),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    check = helper_check_record("check-theses-checker-summary", round_dir, ["work/theses_checker_summary.json"])
    check["checker_version"] = workflow_checker_version(repo_root_from_round(round_dir))
    check["dependency_sha256"] = helper_dependency_hashes(round_dir, "check-theses-checker-summary")
    source.write_text("Normostrany: changed\n", encoding="utf-8")
    manifest = {"helper_checks": [check]}

    errors = validate_required_checks(
        required_checks=("check-theses-checker-summary",),
        checks_observed=["check-theses-checker-summary"],
        rel_path="work/reviews/opponent_report_review.json",
        round_dir=round_dir,
        reviewed_artifact_path="outputs/feedback_k_posudku.md",
        manifest=manifest,
    )

    assert (
        "work/reviews/opponent_report_review.json: helper check check-theses-checker-summary "
        "dependency_sha256 is stale"
    ) in errors


def test_build_review_approval_rejects_structured_check_objects(tmp_path: Path) -> None:
    round_dir = make_case(tmp_path)
    output = round_dir / "outputs" / "feedback_k_posudku.md"
    basis = round_dir / "outputs" / "oponent_posudek_navrh.md"
    output.parent.mkdir(parents=True)
    output.write_text("# Report review\n", encoding="utf-8")
    basis.write_text("# Clean report proposal\n", encoding="utf-8")
    checks: Any = [{"check": "check-opponent-report:clean", "status": "passed"}]

    try:
        build_review_approval_payload(
            round_dir,
            case_id="case-a",
            round_id="round-a",
            workflow_profile="opponent_report_review",
            reviewer_role="thesis-opponent-report-review",
            reviewer_agent="review-agent",
            reviewer_provider="codex",
            verdict="approved",
            blocking_findings_count=0,
            reviewed_artifact_path="outputs/feedback_k_posudku.md",
            review_basis_path="outputs/oponent_posudek_navrh.md",
            checks_observed=checks,
            limitations=[],
            timestamp="2026-05-11T00:00:00Z",
            approval_path="work/reviews/opponent_report_review.json",
        )
    except ValueError as exc:
        assert "checks_observed item 1 must be a non-empty string" in str(exc)
    else:
        raise AssertionError("structured check objects must be rejected")


def test_review_approval_reports_stale_review_basis_as_reopened_review(tmp_path: Path) -> None:
    round_dir = make_case(tmp_path)
    output = round_dir / "outputs" / "feedback_k_posudku.md"
    basis = round_dir / "outputs" / "oponent_posudek_navrh.md"
    for path, text in (
        (output, "# Report review\n"),
        (basis, "# Clean report proposal\n"),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    payload = {
        "schema_version": REVIEW_APPROVAL_SCHEMA,
        "case_id": "case-a",
        "round_id": "round-a",
        "workflow_profile": "opponent_report_review",
        "reviewer_role": "thesis-opponent-report-review",
        "reviewer_agent": "review-agent",
        "verdict": "approved",
        "blocking_findings_count": 0,
        "reviewed_artifact_path": "outputs/feedback_k_posudku.md",
        "reviewed_artifact_sha256": sha256_file(output),
        "review_basis_path": "outputs/oponent_posudek_navrh.md",
        "review_basis_sha256": sha256_file(basis),
        "checks_observed": [
            "check-opponent-report:canonical",
            "check-opponent-report:clean",
            "check-review-wave.opponent-report.draft",
        ],
        "limitations": [],
        "timestamp": "2026-05-11T00:00:00Z",
    }
    basis.write_text("# Changed clean report proposal\n", encoding="utf-8")

    errors = validate_review_approval_payload(
        payload,
        "work/reviews/opponent_report_review.json",
        round_dir,
        case_id="case-a",
        round_id="round-a",
        reviewed_artifact_path="outputs/feedback_k_posudku.md",
    )

    assert any("review basis changed after approval; review_basis_sha256 is stale" in error for error in errors)


def test_reviewer_match_ignores_imported_final_review_metadata() -> None:
    manifest = {
        "artifacts": [
            {
                "path": "outputs/feedback_k_posudku.md",
                "review_scope": "standalone_final",
                "generated_by": [
                    {
                        "role": "thesis-opponent-report-review",
                        "agent": "review-agent",
                        "contribution": "final_review",
                    }
                ],
            }
        ]
    }

    assert not reviewer_matches_generator(
        manifest,
        reviewed_artifact_path="outputs/feedback_k_posudku.md",
        reviewer_agent="review-agent",
    )


def test_write_review_approval_rejects_generator_as_reviewer(tmp_path: Path, monkeypatch) -> None:
    round_dir = make_case(tmp_path)
    root = round_dir.parents[3]
    monkeypatch.setattr(write_review_approval, "repo_root", lambda: root)
    output = round_dir / "outputs" / "feedback_student.md"
    draft = round_dir / "work" / "feedback_student_draft.md"
    output.parent.mkdir()
    draft.parent.mkdir()
    output.write_text("# Reviewed feedback\n", encoding="utf-8")
    draft.write_text("# Draft feedback\n", encoding="utf-8")
    write_json(
        round_dir / "work" / "review_manifest.json",
        {
            "schema_version": "review-manifest-v1",
            "case_id": "case-a",
            "round_id": "round-a",
            "artifacts": [
                {
                    "path": "outputs/feedback_student.md",
                    "review_scope": "sendable_final",
                    "generated_by": [{"agent": "same-agent"}],
                }
            ],
            "helper_checks": [
                helper_check("check-supervisor-ready", output, "outputs/feedback_student.md"),
                helper_check("check-feedback-language", output, "outputs/feedback_student.md"),
                helper_check("check-feedback-output", output, "outputs/feedback_student.md"),
            ],
        },
    )

    result = write_review_approval.main(
        [
            "--profile",
            "supervisor-feedback",
            "--provider",
            "codex",
            "--reviewer-agent",
            "same-agent",
            "--check",
            "check-supervisor-ready",
            "--check",
            "check-feedback-language",
            "--check",
            "check-feedback-output",
            "case-a",
            "round-a",
        ]
    )

    assert result == 1
    assert not (round_dir / "work" / "reviews" / "supervisor_feedback_review.json").exists()


def test_write_review_approval_rejects_missing_custom_fields(tmp_path: Path, monkeypatch) -> None:
    round_dir = make_case(tmp_path)
    root = round_dir.parents[3]
    monkeypatch.setattr(write_review_approval, "repo_root", lambda: root)

    result = write_review_approval.main(["--profile", "custom", "case-a", "round-a"])

    assert result == 1


def approve_custom(approval_path: str, artifact: str) -> int:
    return write_review_approval.main(
        [
            "case-a",
            "round-a",
            "--profile",
            "custom",
            "--approval-path",
            approval_path,
            "--reviewed-artifact",
            artifact,
            "--workflow-profile",
            "standalone",
            "--review-basis",
            "work/feedback_student_draft.md",
            "--reviewer-role",
            "evidence-reviewer",
            "--reviewer-agent",
            "review-agent",
            "--provider",
            "claude",
        ]
    )


@pytest.mark.parametrize("name", ["supervisor-feedback", "supervisor-report", "opponent-report-review"])
@pytest.mark.parametrize("protected_field", ["approval", "artifact"])
def test_custom_refuses_signoff_profile_paths(feedback_round: Path, name: str, protected_field: str, capsys) -> None:
    profile = APPROVAL_PROFILES[name]
    approval_path = profile.approval_path if protected_field == "approval" else "work/reviews/standalone_review.json"
    artifact = profile.reviewed_artifact_path if protected_field == "artifact" else "outputs/standalone.md"
    (feedback_round / artifact).write_text("Reviewed text", encoding="utf-8")
    approval = feedback_round / approval_path
    write_json(approval, {"reviewer_agent": "previous-reviewer"})
    prior = approval.read_bytes()

    assert approve_custom(approval_path, artifact) == 1
    assert f"use --profile {name}" in capsys.readouterr().out
    assert approval.read_bytes() == prior


def test_custom_approval_for_unrelated_paths(feedback_round: Path) -> None:
    artifact = "outputs/standalone.md"
    approval = "work/reviews/standalone_review.json"
    (feedback_round / artifact).write_text("Reviewed text", encoding="utf-8")
    assert approve_custom(approval, artifact) == 0
    record = json.loads((feedback_round / approval).read_text(encoding="utf-8"))
    assert record["reviewed_artifact_path"] == artifact


def test_write_review_approval_rejects_self_certified_checks(tmp_path: Path, monkeypatch) -> None:
    round_dir = make_case(tmp_path)
    root = round_dir.parents[3]
    monkeypatch.setattr(write_review_approval, "repo_root", lambda: root)
    output = round_dir / "outputs" / "feedback_student.md"
    draft = round_dir / "work" / "feedback_student_draft.md"
    output.parent.mkdir()
    draft.parent.mkdir()
    output.write_text("# Reviewed feedback\n", encoding="utf-8")
    draft.write_text("# Draft feedback\n", encoding="utf-8")
    write_json(
        round_dir / "work" / "review_manifest.json",
        {
            "schema_version": "review-manifest-v1",
            "case_id": "case-a",
            "round_id": "round-a",
            "artifacts": [],
            "helper_checks": [
                helper_check("check-supervisor-ready", output, "outputs/feedback_student.md"),
                helper_check("check-feedback-output", output, "outputs/feedback_student.md"),
            ],
        },
    )

    result = write_review_approval.main(
        [
            "--profile",
            "supervisor-feedback",
            "--provider",
            "codex",
            "--reviewer-agent",
            "review-agent",
            "--check",
            "check-supervisor-ready",
            "--check",
            "check-feedback-language",
            "--check",
            "check-feedback-output",
            "case-a",
            "round-a",
        ]
    )

    assert result == 1
    assert not (round_dir / "work" / "reviews" / "supervisor_feedback_review.json").exists()


def test_write_review_approval_rejects_canonical_role_override(tmp_path: Path, monkeypatch) -> None:
    round_dir = make_case(tmp_path)
    root = round_dir.parents[3]
    monkeypatch.setattr(write_review_approval, "repo_root", lambda: root)
    output = round_dir / "outputs" / "feedback_student.md"
    draft = round_dir / "work" / "feedback_student_draft.md"
    output.parent.mkdir()
    draft.parent.mkdir()
    output.write_text("# Reviewed feedback\n", encoding="utf-8")
    draft.write_text("# Draft feedback\n", encoding="utf-8")

    result = write_review_approval.main(
        [
            "--profile",
            "supervisor-feedback",
            "--provider",
            "codex",
            "--reviewer-role",
            "custom-reviewer",
            "--reviewer-agent",
            "review-agent",
            "case-a",
            "round-a",
        ]
    )

    assert result == 1


def test_provider_cannot_override_a_matching_reviewer_name() -> None:
    from thesis_review_workflow.review_approvals import reviewer_matches_generator

    def manifest(generator_provider: str) -> dict:
        record = {"role": "r", "agent": "agent-x", "contribution": "generation"}
        if generator_provider:
            record["provider"] = generator_provider
        return {"artifacts": [{"path": "outputs/x.md", "review_scope": "sendable_final", "generated_by": [record]}]}

    # Same agent name is a violation even when providers are labelled differently.
    assert reviewer_matches_generator(
        manifest("codex"), reviewed_artifact_path="outputs/x.md", reviewer_agent="agent-x"
    )
    assert reviewer_matches_generator(manifest(""), reviewed_artifact_path="outputs/x.md", reviewer_agent="agent-x")
    # A different agent name is independent.
    assert not reviewer_matches_generator(
        manifest("codex"), reviewed_artifact_path="outputs/x.md", reviewer_agent="other"
    )


def test_append_unique_generated_keeps_distinct_providers() -> None:
    from thesis_review_workflow.review_manifest import append_unique_generated, generated_record

    codex = generated_record("r", "agent-x", "generation", "", "codex")
    claude = generated_record("r", "agent-x", "generation", "", "claude")
    records = append_unique_generated([], codex)
    records = append_unique_generated(records, claude)
    # Same role/agent/contribution but different provider -> both preserved.
    assert records == [codex, claude]
    # Re-adding an identical record is still deduplicated.
    assert append_unique_generated(records, dict(codex)) == records
