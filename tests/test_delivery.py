"""Delivery records: mark-sent, the delivery view in case-doctor, and the feedback indexes."""

from __future__ import annotations

import hashlib
from pathlib import Path

from thesis_review_workflow.cli import case_doctor, mark_sent
from thesis_review_workflow.delivery import (
    current_feedback_decided,
    delivery_records,
    round_delivery_lines,
    round_delivery_summary,
    undelivered_renders,
)
from thesis_review_workflow.operation_log import append_operation, validate_operation_log
from thesis_review_workflow.review_packets import previous_feedback_index


def make_round(tmp_path: Path, monkeypatch, name: str = "20261103-090000-konzultace") -> tuple[Path, Path]:
    root = tmp_path / "repo"
    round_dir = root / "cases" / "case-a" / "rounds" / name
    for sub in ("outputs", "work", "notes"):
        (round_dir / sub).mkdir(parents=True, exist_ok=True)
    (round_dir.parents[1] / "current-round.txt").write_text(name + "\n", encoding="utf-8")
    monkeypatch.setattr(mark_sent, "repo_root", lambda: root)
    return root, round_dir


def render(round_dir: Path, content: bytes, *, draft: bool = False) -> str:
    # A draft render goes to work/, as render-feedback --draft does; only final renders touch outputs/.
    pdf = round_dir / ("work/feedback_student_preview.pdf" if draft else "outputs/feedback_student.pdf")
    dated = round_dir / (
        "work/feedback_student_preview.pdf" if draft else "outputs/2026-11-03_Novak_BP_zpetna-vazba.pdf"
    )
    pdf.write_bytes(content)
    dated.write_bytes(content)
    digest = hashlib.sha256(content).hexdigest()
    append_operation(
        round_dir,
        case_id="case-a",
        round_id=round_dir.name,
        operation="render-feedback",
        status="passed",
        actor="test",
        summary="Rendered.",
        artifacts=[
            "outputs/feedback_student.md",
            "outputs/feedback_student.pdf",
            dated.relative_to(round_dir).as_posix(),
        ],
        details={
            "source_sha256": source_digest(round_dir),
            "pdf_sha256": digest,
            "draft": "true" if draft else "false",
        },
    )
    return digest


def source_digest(round_dir: Path) -> str:
    feedback = round_dir / "outputs" / "feedback_student.md"
    return hashlib.sha256(feedback.read_bytes()).hexdigest() if feedback.is_file() else "0" * 64


def run(*argv: str) -> int:
    return mark_sent.main(["mark-sent", *argv])


def test_the_one_undelivered_final_render_is_the_default(tmp_path: Path, monkeypatch) -> None:
    _root, round_dir = make_round(tmp_path, monkeypatch)
    digest = render(round_dir, b"A")
    render(round_dir, b"draft", draft=True)

    assert run("case-a", "--date", "2026-11-03", "--channel", "email") == 0

    [record] = delivery_records(round_dir)
    assert (record.status, record.on, record.sha256, record.channel) == ("sent", "2026-11-03", digest, "email")
    assert record.artifacts == ("outputs/2026-11-03_Novak_BP_zpetna-vazba.pdf",)
    assert undelivered_renders(round_dir) == []
    assert validate_operation_log(round_dir, case_id="case-a", round_id=round_dir.name) == []
    assert round_delivery_summary(round_dir) == "sent 2026-11-03 (email)"


def test_sending_a_then_rerendering_b_records_a_by_its_digest(tmp_path: Path, monkeypatch, capsys) -> None:
    _root, round_dir = make_round(tmp_path, monkeypatch)
    first = render(round_dir, b"A")
    second = render(round_dir, b"B")

    assert run("case-a") == 1
    assert "several final renders" in capsys.readouterr().err
    assert run("case-a", "--pdf-sha256", first[:12], "--date", "2026-11-02") == 0

    [record] = delivery_records(round_dir)
    assert record.sha256 == first
    # File A was overwritten by the rerender, so the record keeps the digest, not today's file.
    assert [render.pdf_sha256 for render in undelivered_renders(round_dir)] == [second]
    lines = round_delivery_lines(round_dir)
    assert any(first[:12] in line and "sent 2026-11-02" in line for line in lines)
    assert any(second[:12] in line and "NOT RECORDED" in line for line in lines)


def test_withholding_needs_no_artifact_and_does_not_cover_a_later_render(tmp_path: Path, monkeypatch) -> None:
    _root, round_dir = make_round(tmp_path, monkeypatch)

    assert run("case-a", "--withheld", "nothing new to say", "--date", "2026-11-24") == 0
    assert round_delivery_summary(round_dir) == "withheld 2026-11-24: nothing new to say"
    render(round_dir, b"later")

    assert len(undelivered_renders(round_dir)) == 1


def test_an_explicit_artifact_must_be_a_file_under_outputs(tmp_path: Path, monkeypatch) -> None:
    _root, round_dir = make_round(tmp_path, monkeypatch)
    (round_dir / "outputs" / "student_brief.pdf").write_bytes(b"brief")
    (round_dir / "work" / "secret.pdf").write_bytes(b"x")

    assert run("case-a", "--artifact", "work/secret.pdf") == 1
    assert run("case-a", "--artifact", "outputs/../work/secret.pdf") == 1
    assert run("case-a", "--artifact", "outputs/student_brief.pdf") == 0
    [record] = delivery_records(round_dir)
    assert record.sha256 == hashlib.sha256(b"brief").hexdigest()


def test_nothing_to_mark_is_an_error_not_a_guess(tmp_path: Path, monkeypatch, capsys) -> None:
    _root, round_dir = make_round(tmp_path, monkeypatch)

    assert run("case-a") == 1
    assert "--artifact" in capsys.readouterr().err
    assert delivery_records(round_dir) == []


def test_case_doctor_and_the_reviewer_briefing_show_delivery_per_round(tmp_path: Path, monkeypatch) -> None:
    _root, first = make_round(tmp_path, monkeypatch, "20261020-090000-first")
    _root, second = make_round(tmp_path, monkeypatch, "20261103-090000-second")
    (first / "outputs" / "feedback_student.md").write_text("# Zpětná vazba\n", encoding="utf-8")
    render(first, b"A")
    assert run("case-a", "20261020-090000-first", "--withheld", "student stopped responding") == 0

    lines = case_doctor.delivery_lines(first.parent, [first.name, second.name])
    assert any("20261020-090000-first" in line and "NOT RECORDED" in line for line in lines)
    assert any("withheld" in line and "student stopped responding" in line for line in lines)
    refs = previous_feedback_index(second)
    assert refs == [
        "round `20261020-090000-first`: `outputs/feedback_student.md` "
        "(delivery: withheld " + delivery_records(first)[0].on + ": student stopped responding)"
    ]


def test_a_new_round_indexes_earlier_feedback_with_its_delivery_state(tmp_path: Path, monkeypatch) -> None:
    from thesis_review_workflow.cli import import_round

    root, first = make_round(tmp_path, monkeypatch, "20261020-090000-first")
    (first / "outputs" / "feedback_student.md").write_text("# Zpětná vazba\n", encoding="utf-8")
    render(first, b"A")
    assert run("case-a", "20261020-090000-first", "--date", "2026-10-21") == 0
    (root / "templates").mkdir()
    for template in (
        "round-notes.md",
        "assignment.md",
        "supervisor-intake.md",
        "opponent-intake.md",
        "opponent-report-review-intake.md",
        "supervisor-report-intake.md",
        "supervisor-report-operator-input.md",
    ):
        (root / "templates" / template).write_text(f"# {template}\nRound:\nDate:\n", encoding="utf-8")
    monkeypatch.setattr(import_round, "repo_root", lambda: root)

    assert import_round.main(["import-round", "case-a", "next"]) == 0

    current = (root / "cases/case-a/current-round.txt").read_text(encoding="utf-8").strip()
    index = (root / "cases/case-a/rounds" / current / "notes/previous-feedback-index.md").read_text(encoding="utf-8")
    assert "rounds/20261020-090000-first/outputs/feedback_student.md (delivery: sent 2026-10-21)" in index


def test_a_send_outweighs_a_later_withheld_and_names_an_older_source(tmp_path: Path, monkeypatch) -> None:
    _root, round_dir = make_round(tmp_path, monkeypatch)
    feedback = round_dir / "outputs" / "feedback_student.md"
    feedback.write_text("# v1\n", encoding="utf-8")
    render(round_dir, b"A")
    assert run("case-a", "--date", "2026-11-03") == 0
    assert run("case-a", "--withheld", "corrected version not sent", "--date", "2026-11-05") == 0
    assert round_delivery_summary(round_dir) == "sent 2026-11-03"

    feedback.write_text("# v2\n", encoding="utf-8")
    assert round_delivery_summary(round_dir).startswith("an earlier version sent 2026-11-03")


def test_prior_feedback_summary_tracks_direct_markdown_alongside_pdf_delivery(tmp_path: Path, monkeypatch) -> None:
    _root, round_dir = make_round(tmp_path, monkeypatch)
    feedback = round_dir / "outputs" / "feedback_student.md"
    feedback.write_text("version A", encoding="utf-8")
    (round_dir / "outputs" / "other.md").write_bytes(feedback.read_bytes())
    assert run("case-a", "--artifact", "outputs/other.md", "--date", "2026-11-01") == 0
    assert "the sent file is not tied to" in round_delivery_summary(round_dir)

    assert run("case-a", "--artifact", "outputs/feedback_student.md", "--date", "2026-11-02") == 0
    assert round_delivery_summary(round_dir) == "sent 2026-11-02"

    feedback.write_text("version B", encoding="utf-8")
    assert round_delivery_summary(round_dir).startswith("an earlier version sent 2026-11-02")
    render(round_dir, b"PDF of B")
    assert run("case-a", "--date", "2026-11-03") == 0
    assert round_delivery_summary(round_dir) == "sent 2026-11-03"

    feedback.write_text("version A", encoding="utf-8")
    assert round_delivery_summary(round_dir) == "sent 2026-11-02"


def test_malformed_records_and_an_unreadable_log_are_not_sends(tmp_path: Path, monkeypatch) -> None:
    _root, round_dir = make_round(tmp_path, monkeypatch)
    append_operation(
        round_dir,
        case_id="case-a",
        round_id=round_dir.name,
        operation="student-delivery",
        status="passed",
        actor="hand",
        summary="hand-written",
        details={"on": "yesterday"},
    )
    assert delivery_records(round_dir) == []
    (round_dir / "work" / "operation_log.jsonl").write_bytes(b"\xff\xfe garbage")
    assert round_delivery_summary(round_dir) == "delivery not recorded"


def test_an_outputs_symlink_to_work_is_not_a_sendable_artifact(tmp_path: Path, monkeypatch) -> None:
    _root, round_dir = make_round(tmp_path, monkeypatch)
    (round_dir / "work" / "secret.pdf").write_bytes(b"x")
    (round_dir / "outputs" / "link.pdf").symlink_to(round_dir / "work" / "secret.pdf")

    assert run("case-a", "--artifact", "outputs/link.pdf") == 1


def test_the_reviewer_briefing_lists_only_earlier_rounds(tmp_path: Path, monkeypatch) -> None:
    _root, first = make_round(tmp_path, monkeypatch, "20261020-090000-first")
    _root, later = make_round(tmp_path, monkeypatch, "20261117-090000-later")
    for round_dir in (first, later):
        (round_dir / "outputs" / "feedback_student.md").write_text("# x\n", encoding="utf-8")

    assert previous_feedback_index(first) == []
    assert [ref.split("`")[1] for ref in previous_feedback_index(later)] == ["20261020-090000-first"]


def test_codex_round_delivery_cases(tmp_path: Path, monkeypatch, capsys) -> None:
    _root, round_dir = make_round(tmp_path, monkeypatch)
    feedback = round_dir / "outputs" / "feedback_student.md"
    feedback.write_text("# A\n", encoding="utf-8")
    first = render(round_dir, b"A")
    assert run("case-a", "--pdf-sha256", first[:12], "--withheld", "draft for myself", "--date", "2026-11-03") == 0
    feedback.write_text("# B\n", encoding="utf-8")
    render(round_dir, b"B")
    # Withholding A says nothing about B.
    assert round_delivery_summary(round_dir) == "rendered, delivery not recorded"
    assert run("case-a", "--date", "2026-11-03") == 0
    assert round_delivery_summary(round_dir) == "sent 2026-11-03"
    assert any("withheld 2026-11-03: draft for myself" in line for line in round_delivery_lines(round_dir))

    (round_dir / "work" / "operation_log.jsonl").write_bytes(b"\xff\xfe")
    assert run("case-a", "--withheld", "x") == 1
    assert "repair work/operation_log.jsonl first" in capsys.readouterr().err


def test_only_a_decision_of_this_round_on_the_current_feedback_counts(tmp_path: Path, monkeypatch) -> None:
    # check-review-manifest judges a closed round's whole attested context only after this.
    _root, round_dir = make_round(tmp_path, monkeypatch)
    feedback = round_dir / "outputs" / "feedback_student.md"
    feedback.write_text("version A\n", encoding="utf-8")
    assert not current_feedback_decided(round_dir)

    append_operation(
        round_dir,
        case_id="case-b",
        round_id=round_dir.name,
        operation="student-delivery",
        status="skipped",
        actor="test",
        summary="Copied from another case.",
        details={"on": "2026-11-24", "reason": "copied"},
    )
    assert not current_feedback_decided(round_dir), "a foreign record must not count"

    render(round_dir, b"A")
    assert run("case-a", "--date", "2026-11-25") == 0
    assert current_feedback_decided(round_dir), "a send of a final render of the current bytes counts"

    feedback.write_text("version B\n", encoding="utf-8")
    assert not current_feedback_decided(round_dir), "a send of an earlier version must not count"

    assert run("case-a", "--artifact", "outputs/feedback_student.md", "--date", "2026-11-26") == 0
    assert current_feedback_decided(round_dir), "a send of the current Markdown counts"

    feedback.write_text("version C\n", encoding="utf-8")
    assert run("case-a", "--withheld", "not this round", "--date", "2026-11-27") == 0
    assert current_feedback_decided(round_dir), "a withheld decision for the round counts"
