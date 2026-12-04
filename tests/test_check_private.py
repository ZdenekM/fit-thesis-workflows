import os
import subprocess
from pathlib import Path

from thesis_review_workflow.cli import check_private
from thesis_review_workflow.cli.check_private import (
    PRIVATE_MARKDOWN_RE,
    allowed_sensitive_tracked,
    is_sensitive_artifact,
)


def test_check_private_reports_tracked_signoff_under_unicode_path(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)
    for key in list(os.environ):
        if key.startswith("GIT_"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "empty.gitconfig"))
    subprocess.run(["git", "init", "-q", "--template="], check=True)
    rel = "docs/příloha/work/reviews/signoffs/agent-1.json"
    path = tmp_path / rel
    path.parent.mkdir(parents=True)
    path.write_text("{}\n", encoding="utf-8")
    subprocess.run(["git", "add", "-f", "--", rel], check=True)

    assert check_private.main() == 1
    assert capsys.readouterr().err.splitlines() == [
        "Potential private thesis artifacts are tracked outside ignored cases/:",
        rel,
    ]


def test_reviewer_signoffs_are_private_in_any_tracked_tree() -> None:
    for prefix in ("", "docs/", "templates/"):
        path = f"{prefix}work/reviews/signoffs/agent-1.json"
        assert is_sensitive_artifact(path)
        assert not allowed_sensitive_tracked(path)
    assert not is_sensitive_artifact("docs/signoffs/agent-1.json")


def test_theses_similarity_artifacts_are_private() -> None:
    assert is_sensitive_artifact("work/theses_similarity/intake.json")
    assert is_sensitive_artifact("work/theses_similarity/assessment.json")
    assert is_sensitive_artifact("work/theses_similarity/source_matches.json")
    assert is_sensitive_artifact("work/reviews/theses_similarity_review.json")
    assert PRIVATE_MARKDOWN_RE.search("work/theses_similarity/review_draft.md")
    assert PRIVATE_MARKDOWN_RE.search("outputs/theses_similarity_review.md")
    assert is_sensitive_artifact("inputs/theses_similarity/report.pdf")
    assert is_sensitive_artifact("extracted/theses_similarity/report.txt")


def test_external_opponent_feedback_artifacts_are_private() -> None:
    assert is_sensitive_artifact("work/external_opponent_report_intake.json")
    assert is_sensitive_artifact("work/external_opponent_feedback_findings.json")
    assert is_sensitive_artifact("work/supervisor_learning_candidates.json")
    assert is_sensitive_artifact("work/reviews/external_opponent_feedback_review.json")
    assert PRIVATE_MARKDOWN_RE.search("outputs/external_opponent_feedback_analysis.md")
    assert is_sensitive_artifact("inputs/external_opponent_report/opponent-report.txt")
    assert is_sensitive_artifact("inputs/external_opponent_report/opponent-report.md")
    assert is_sensitive_artifact("inputs/external_opponent_report/opponent-report.html")


def test_report_calibration_basis_is_private() -> None:
    assert is_sensitive_artifact("work/report_calibration_basis.json")
    assert is_sensitive_artifact("cases/case-a/rounds/round-a/work/report_calibration_basis.json")


def test_assignment_authoring_artifacts_are_private() -> None:
    assert PRIVATE_MARKDOWN_RE.search("notes/topic_intake.md")
    assert PRIVATE_MARKDOWN_RE.search("notes/student_brief.md")
    assert PRIVATE_MARKDOWN_RE.search("outputs/assignment_formal_bp.md")
    assert PRIVATE_MARKDOWN_RE.search("outputs/assignment_formal_dp.md")
    assert PRIVATE_MARKDOWN_RE.search("outputs/student_brief_bp.md")
    assert PRIVATE_MARKDOWN_RE.search("work/reviews/assignment_review_bp.md")
    # The bundle-binding approval is not named `_review.json`, so it needed its own pattern.
    assert is_sensitive_artifact("work/reviews/assignment_approval_bp.json")


def test_the_tracked_authoring_templates_are_not_mistaken_for_case_artifacts() -> None:
    """Template basenames are hyphenated; generated case artifacts use underscores."""

    assert not PRIVATE_MARKDOWN_RE.search("templates/topic-intake.md")
    assert not PRIVATE_MARKDOWN_RE.search("templates/student-brief.md")
    assert not PRIVATE_MARKDOWN_RE.search("templates/assignment-formal.md")
    assert not PRIVATE_MARKDOWN_RE.search("docs/assignment-authoring.md")
