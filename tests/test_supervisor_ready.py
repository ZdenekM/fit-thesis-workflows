import datetime as dt
import re
import zipfile
from pathlib import Path

import pytest

from thesis_review_workflow.cli import check_supervisor_ready, supervisor_deadline
from thesis_review_workflow.commands import Step
from thesis_review_workflow.submission_bundle import (
    build_submission_bundle_inventory,
    write_submission_bundle_inventory,
)


def test_supervisor_ready_prints_bundle_visibility_before_failed_gate(
    capsys,
    monkeypatch,
    tmp_path: Path,
) -> None:
    root = tmp_path / "repo"
    case_dir = root / "cases" / "case-a"
    round_dir = case_dir / "rounds" / "round-a"
    (round_dir / "inputs").mkdir(parents=True)
    with zipfile.ZipFile(round_dir / "inputs" / "submission.zip", "w") as handle:
        handle.writestr("handoff/assignment-zadani.pdf", b"%PDF-1.4\n")
    payload = build_submission_bundle_inventory(
        case_id="case-a",
        round_id="round-a",
        round_dir=round_dir,
        bundle_refs=["inputs/submission.zip"],
        producer="scripts/review-round-start",
        generated_at="2026-05-19T12:00:00Z",
    )
    write_submission_bundle_inventory(round_dir=round_dir, payload=payload)
    monkeypatch.setattr(check_supervisor_ready, "repo_root", lambda: root)

    def fake_run_step(root_arg: Path, label: str, args: list[str]) -> Step:
        assert root_arg == root
        return Step(label=label, command=args, returncode=1, output="missing assignment")

    monkeypatch.setattr(check_supervisor_ready, "run_step", fake_run_step)

    result = check_supervisor_ready.main(["scripts/check-supervisor-ready", "case-a", "round-a"])

    output = capsys.readouterr().out
    assert result == 1
    assert "Submission Bundle Inventory" in output
    assert "expected extract `extracted/submission_bundle/" in output
    assert output.index("Submission Bundle Inventory") < output.index("missing assignment")


def test_deadline_config_rows_are_complete_and_internally_consistent() -> None:
    """Every configured row must be usable for phase calibration.

    A blank `recommended_finish` does not fail any gate: `supervisor_deadline.calibration`
    silently falls back to the later official deadline, which moves supervision guidance
    without telling anyone. So completeness is asserted per row rather than per year.
    """
    config_path = Path(__file__).resolve().parents[1] / "config" / "supervisor-deadlines.tsv"
    rows = supervisor_deadline.read_deadlines(config_path)

    assert rows, f"{config_path} carries no deadline rows; refusing to pass vacuously"
    for row in rows:
        label = f"{row.get('academic_year')} {row.get('work_type')}"
        official = supervisor_deadline.parse_date(row.get("official_deadline", ""))
        recommended = supervisor_deadline.parse_date(row.get("recommended_finish", ""))
        assert supervisor_deadline.normalize_work_type(row.get("work_type", "")), label
        assert supervisor_deadline.normalize_academic_year(row.get("academic_year", "")), label
        assert official is not None, f"{label}: official_deadline must be an ISO date"
        assert recommended is not None, f"{label}: recommended_finish must be an ISO date"
        assert recommended < official, f"{label}: recommended_finish must precede official_deadline"
        assert row.get("notes", "").strip(), f"{label}: notes must say where the dates came from"


def test_deadline_config_covers_both_work_types_of_its_latest_academic_year() -> None:
    config_path = Path(__file__).resolve().parents[1] / "config" / "supervisor-deadlines.tsv"
    rows = supervisor_deadline.read_deadlines(config_path)

    latest = max(supervisor_deadline.normalize_academic_year(row["academic_year"]) for row in rows)
    covered = {
        supervisor_deadline.normalize_work_type(row["work_type"])
        for row in rows
        if supervisor_deadline.normalize_academic_year(row["academic_year"]) == latest
    }

    assert covered == {"BP", "DP"}, f"{latest} must configure both BP and DP, found {sorted(covered)}"


def test_calibration_anchors_on_the_recommended_finish_not_the_official_deadline() -> None:
    today = dt.date(2027, 5, 1)
    recommended = dt.date(2027, 5, 5)
    official = dt.date(2027, 5, 12)

    anchored = supervisor_deadline.calibration(recommended, official, today)
    without_recommended = supervisor_deadline.calibration(None, official, today)

    assert "final week" in anchored
    assert "final week" not in without_recommended


def test_supervisor_deadline_resolves_the_latest_configured_academic_year(
    capsys,
    monkeypatch,
    tmp_path: Path,
) -> None:
    """The gate the season audit found failing must pass for the newest configured year."""
    config_path = Path(__file__).resolve().parents[1] / "config" / "supervisor-deadlines.tsv"
    rows = supervisor_deadline.read_deadlines(config_path)
    latest = max(supervisor_deadline.normalize_academic_year(row["academic_year"]) for row in rows)

    root = tmp_path / "repo"
    (root / "config").mkdir(parents=True)
    (root / "config" / "supervisor-deadlines.tsv").write_text(config_path.read_text(encoding="utf-8"), encoding="utf-8")
    case_dir = root / "cases" / "case-a"
    (case_dir / "rounds" / "round-a" / "notes").mkdir(parents=True)
    (case_dir / "case.md").write_text(
        f"Work type: BP\nAcademic year: {latest}\nDeadline mode: standard\n",
        encoding="utf-8",
    )
    (case_dir / "current-round.txt").write_text("round-a\n", encoding="utf-8")
    monkeypatch.setattr(supervisor_deadline, "repo_root", lambda: root)
    monkeypatch.setenv("THESIS_TODAY", "2026-09-07")

    result = supervisor_deadline.main(["scripts/supervisor-deadline", "case-a", "round-a"])

    output = capsys.readouterr().out
    assert result == 0, output
    assert f"Academic year: {latest}" in output
    assert "Recommended internal finish:" in output


CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "supervisor-deadlines.tsv"
SEMESTRAL_ROW = {
    "academic_year": "2026/2027",
    "semestral_defence_from": "2027-01-11",
    "semestral_credit_deadline": "2027-02-05",
}
# The first academic year whose semestral schedule the config tracks; earlier rows stay empty.
SEMESTRAL_TRACKED_FROM = "2026/2027"


def test_semestral_lines_put_the_dp_text_deadline_a_week_before_the_defence() -> None:
    lines = supervisor_deadline.semestral_lines(
        SEMESTRAL_ROW, "DP", {"semestral defence": "2027-01-20"}, dt.date(2026, 12, 14)
    )

    assert "Semestral text due in IS VUT: 2027-01-13 (30 days left)" in lines
    assert "Semestral defence not before: 2027-01-11 (28 days left)" in lines


def test_semestral_lines_without_a_defence_date_state_the_dp_rule() -> None:
    lines = supervisor_deadline.semestral_lines(SEMESTRAL_ROW, "DP", {}, dt.date(2026, 12, 14))

    assert any(line.startswith("Semestral text due in IS VUT: at least 7 days before") for line in lines)


def test_semestral_lines_for_bp_name_no_text_deadline() -> None:
    lines = supervisor_deadline.semestral_lines(SEMESTRAL_ROW, "BP", {}, dt.date(2026, 12, 14))

    assert lines
    assert not any("text due" in line for line in lines)


def test_semestral_lines_warn_on_a_malformed_defence_date() -> None:
    lines = supervisor_deadline.semestral_lines(
        SEMESTRAL_ROW, "DP", {"semestral defence": "20.1.2027"}, dt.date(2026, 12, 14)
    )

    assert any(line.startswith("Warning: Semestral defence in case.md is not a calendar date") for line in lines)


@pytest.mark.parametrize("value", ["2027-W03", "2027-W03-3", "20270120", "2027-020"])
def test_semestral_lines_reject_a_defence_date_that_is_not_a_calendar_day(value: str) -> None:
    """A week or ordinal date must not become a committee day the supervisor never gave."""
    lines = supervisor_deadline.semestral_lines(
        SEMESTRAL_ROW, "DP", {"semestral defence": value}, dt.date(2026, 12, 14)
    )

    assert any(line.startswith("Warning: Semestral defence in case.md is not a calendar date") for line in lines)
    assert not any(line.startswith("Semestral defence:") for line in lines)
    assert any(line.startswith("Semestral text due in IS VUT: at least 7 days before") for line in lines)


@pytest.mark.parametrize("value", ["2027-01-05", "2027-02-28", "0001-01-01", "2026-08-31"])
def test_semestral_lines_derive_no_text_date_from_a_defence_outside_the_window(value: str) -> None:
    lines = supervisor_deadline.semestral_lines(
        SEMESTRAL_ROW, "DP", {"semestral defence": value}, dt.date(2026, 12, 14)
    )

    assert any(line.startswith("Warning: Semestral defence lies outside the configured window") for line in lines)
    assert any(line.startswith("Semestral text due in IS VUT: at least 7 days before") for line in lines)
    assert not any(re.match(r"Semestral text due in IS VUT: \d{4}-", line) for line in lines)


def test_semestral_lines_bound_a_window_without_earliest_date_by_the_academic_year() -> None:
    row = {"academic_year": "2026/2027", "semestral_credit_deadline": "2027-02-05"}

    lines = supervisor_deadline.semestral_lines(row, "DP", {"semestral defence": "0001-01-01"}, dt.date(2026, 12, 14))

    assert any("academic year start 2026-09-01 to 2027-02-05" in line for line in lines)
    assert not any(re.match(r"Semestral text due in IS VUT: \d{4}-", line) for line in lines)


def test_semestral_lines_accept_a_defence_on_either_edge_of_the_window() -> None:
    first = supervisor_deadline.semestral_lines(
        SEMESTRAL_ROW, "DP", {"semestral defence": "2027-01-11"}, dt.date(2026, 12, 14)
    )
    last = supervisor_deadline.semestral_lines(
        SEMESTRAL_ROW, "DP", {"semestral defence": "2027-02-05"}, dt.date(2026, 12, 14)
    )

    assert "Semestral text due in IS VUT: 2027-01-04 (21 days left)" in first
    assert "Semestral text due in IS VUT: 2027-01-29 (46 days left)" in last
    assert not any(line.startswith("Warning:") for line in first + last)


def test_semestral_lines_call_a_late_text_missed_only_until_the_defence() -> None:
    before_defence = supervisor_deadline.semestral_lines(
        SEMESTRAL_ROW, "DP", {"semestral defence": "2027-01-20"}, dt.date(2027, 1, 15)
    )
    after_defence = supervisor_deadline.semestral_lines(
        SEMESTRAL_ROW, "DP", {"semestral defence": "2027-01-20"}, dt.date(2027, 1, 25)
    )

    assert "Semestral text due in IS VUT: 2027-01-13 (2 days after deadline)" in before_defence
    assert "Semestral text due in IS VUT: 2027-01-13 (12 days ago; the defence has passed)" in after_defence


def test_semestral_lines_for_bp_say_nothing_about_a_text_date_for_an_out_of_window_defence() -> None:
    lines = supervisor_deadline.semestral_lines(
        SEMESTRAL_ROW, "BP", {"semestral defence": "2027-03-01"}, dt.date(2026, 12, 14)
    )

    assert any(line.startswith("Warning: Semestral defence lies outside the configured window") for line in lines)
    assert not any("text date" in line for line in lines)


def test_semestral_lines_derive_no_text_date_from_a_malformed_window_opening() -> None:
    row = {**SEMESTRAL_ROW, "semestral_defence_from": "2027-01-32"}

    lines = supervisor_deadline.semestral_lines(row, "DP", {"semestral defence": "2027-01-05"}, dt.date(2026, 12, 14))

    assert any(line.startswith("Warning: semestral_defence_from in config/supervisor-deadlines.tsv") for line in lines)
    assert any(line.startswith("Semestral text due in IS VUT: at least 7 days before") for line in lines)
    assert not any(re.match(r"Semestral text due in IS VUT: \d{4}-", line) for line in lines)


def test_semestral_lines_still_check_the_credit_deadline_with_a_malformed_window_opening() -> None:
    row = {**SEMESTRAL_ROW, "semestral_defence_from": "2027-01-32"}

    dp = supervisor_deadline.semestral_lines(row, "DP", {"semestral defence": "2027-03-01"}, dt.date(2026, 12, 14))
    bp = supervisor_deadline.semestral_lines(row, "BP", {"semestral defence": "2027-03-01"}, dt.date(2026, 12, 14))

    assert any(line.startswith("Warning: Semestral defence lies outside the configured window") for line in dp)
    assert any("malformed opening '2027-01-32' to 2027-02-05" in line for line in dp)
    assert not any("text date" in line for line in bp)


def test_semestral_lines_point_a_recorded_defence_to_the_flagged_window() -> None:
    row = {**SEMESTRAL_ROW, "semestral_defence_from": "2027-01-32"}

    lines = supervisor_deadline.semestral_lines(row, "DP", {"semestral defence": "2027-01-20"}, dt.date(2026, 12, 14))

    assert any(line.endswith("fix the date or window flagged above to compute it.") for line in lines)


@pytest.mark.parametrize("opening", ["2026-01-11", "2027-02-05", "2027-03-01"])
def test_semestral_lines_reject_a_configured_opening_outside_the_year_or_after_the_credit_deadline(
    opening: str,
) -> None:
    row = {**SEMESTRAL_ROW, "semestral_defence_from": opening}

    lines = supervisor_deadline.semestral_lines(row, "DP", {"semestral defence": "2026-01-20"}, dt.date(2026, 12, 14))

    assert any(line.startswith("Warning: semestral_defence_from in config/supervisor-deadlines.tsv") for line in lines)
    assert not any(re.match(r"Semestral text due in IS VUT: \d{4}-", line) for line in lines)


@pytest.mark.parametrize("credit", ["2026-02-05", "2027-09-01"])
def test_semestral_lines_report_a_credit_deadline_outside_the_academic_year(credit: str) -> None:
    row = {**SEMESTRAL_ROW, "semestral_credit_deadline": credit}

    lines = supervisor_deadline.semestral_lines(row, "DP", {}, dt.date(2026, 12, 14))

    assert len(lines) == 1
    assert lines[0].startswith("Warning: semestral_credit_deadline in config/supervisor-deadlines.tsv")


def test_semestral_lines_keep_the_milestones_when_the_configured_year_is_invalid() -> None:
    row = {**SEMESTRAL_ROW, "academic_year": "2027/2029"}

    lines = supervisor_deadline.earned_credit_lines(row, {"semestral credit earned": "2026/2027"})

    assert lines[0] is False
    assert lines[1][0].startswith("Warning: Semestral credit earned in case.md is not an academic year")


def test_rejected_date_values_are_printed_in_an_ascii_safe_form() -> None:
    value = "2027\u201101\u201120"

    lines = supervisor_deadline.semestral_lines(
        SEMESTRAL_ROW, "DP", {"semestral defence": value, "semestral credit earned": value}, dt.date(2026, 12, 14)
    )

    warnings = [line for line in lines if line.startswith("Warning:")]
    assert len(warnings) == 2
    for line in warnings:
        line.encode("cp1250")
        assert line.isascii()


def test_semestral_lines_report_a_malformed_credit_deadline_instead_of_dropping_the_context() -> None:
    row = {**SEMESTRAL_ROW, "semestral_credit_deadline": "2027-02-30"}

    lines = supervisor_deadline.semestral_lines(row, "DP", {}, dt.date(2026, 12, 14))

    assert len(lines) == 1
    assert lines[0].startswith("Warning: semestral_credit_deadline in config/supervisor-deadlines.tsv")


def test_semestral_lines_report_an_open_window_without_calling_it_a_missed_deadline() -> None:
    lines = supervisor_deadline.semestral_lines(
        SEMESTRAL_ROW, "DP", {"semestral defence": "2027-01-20"}, dt.date(2027, 1, 13)
    )

    assert "Semestral defence not before: 2027-01-11 (2 days ago; the defence window is open)" in lines
    assert not any("after deadline" in line for line in lines)


@pytest.mark.parametrize("value", ["2025/2026", "2024/2025", " 2025/2026 "])
def test_semestral_lines_drop_the_milestones_when_the_credit_was_earned_earlier(value: str) -> None:
    lines = supervisor_deadline.semestral_lines(
        SEMESTRAL_ROW, "DP", {"semestral credit earned": value}, dt.date(2026, 12, 14)
    )

    assert lines == [
        f"Semestral credit: earned in {value.strip()} (case.md); no semestral defence or text milestone "
        "applies this academic year."
    ]


def test_semestral_lines_flag_an_earned_credit_that_contradicts_a_recorded_defence() -> None:
    lines = supervisor_deadline.semestral_lines(
        SEMESTRAL_ROW,
        "DP",
        {"semestral credit earned": "2025/2026", "semestral defence": "2027-01-20"},
        dt.date(2026, 12, 14),
    )

    assert lines[0].startswith("Warning: case.md records both Semestral credit earned '2025/2026'")
    assert "Semestral text due in IS VUT: 2027-01-13 (30 days left)" in lines


@pytest.mark.parametrize(
    "value",
    [
        "2026/2027",
        "2027/2028",
        "2026/2025",
        "yes",
        "not earned in 2025/2026",
        "ne, neprošel v 2025/2026",
        "2025/26",
        "2025/20260",
        "2025/2026?",
        "0000/0001",
    ],
)
def test_semestral_lines_keep_the_milestones_for_an_unusable_earned_credit_value(value: str) -> None:
    lines = supervisor_deadline.semestral_lines(
        SEMESTRAL_ROW, "DP", {"semestral credit earned": value}, dt.date(2026, 12, 14)
    )

    assert lines[0].startswith("Warning: Semestral credit earned in case.md is not an academic year (YYYY/YYYY) before 2026/2027")
    assert any(line.startswith("Semestral text due in IS VUT: at least 7 days before") for line in lines)


def test_configured_semestral_dates_parse_and_precede_the_final_deadline() -> None:
    for row in supervisor_deadline.read_deadlines(CONFIG_PATH):
        label = f"{row.get('academic_year')} {row.get('work_type')}"
        for column in ("semestral_defence_from", "semestral_credit_deadline"):
            value = row.get(column, "")
            assert not value or supervisor_deadline.parse_calendar_date(value), f"{label}: {column} must be YYYY-MM-DD"
        defence_from = supervisor_deadline.parse_date(row.get("semestral_defence_from", ""))
        credit = supervisor_deadline.parse_date(row.get("semestral_credit_deadline", ""))
        if defence_from:
            assert credit and defence_from < credit, f"{label}: defence window must end at the credit deadline"
        if credit:
            assert credit < supervisor_deadline.parse_date(row["official_deadline"]), label


def test_tracked_academic_years_configure_the_semestral_schedule_inside_the_year() -> None:
    """Every row from the first tracked year on carries its semestral dates, and they fall in that year."""
    tracked = [
        row
        for row in supervisor_deadline.read_deadlines(CONFIG_PATH)
        if supervisor_deadline.normalize_academic_year(row["academic_year"]) >= SEMESTRAL_TRACKED_FROM
    ]
    assert {row["work_type"] for row in tracked} >= {"BP", "DP"}
    for row in tracked:
        label = f"{row['academic_year']} {row['work_type']}"
        assert row["work_type"] in {"BP", "DP"}, f"{label}: work type must be BP or DP"
        assert supervisor_deadline.parse_academic_year(row["academic_year"]), f"{label}: academic year must be YYYY/YYYY"
        assert row.get("semestral_notes", "").strip(), f"{label}: semestral_notes must name the source"
        year_start = supervisor_deadline.academic_year_start(row)
        assert year_start, label
        year_end = dt.date(year_start.year + 1, 8, 31)
        credit = supervisor_deadline.parse_date(row.get("semestral_credit_deadline", ""))
        assert credit and year_start <= credit <= year_end, f"{label}: credit deadline missing or outside the year"
        defence_from = supervisor_deadline.parse_date(row.get("semestral_defence_from", ""))
        if row["work_type"] == "DP":
            assert defence_from, f"{label}: DP needs the earliest SEP defence date"
        if defence_from:
            assert year_start <= defence_from, label


def run_deadline_cli(
    tmp_path: Path,
    monkeypatch,
    capsys,
    *,
    academic_year: str,
    work_type: str,
    today: dt.date,
    extra_case_fields: str = "",
    thesis_today: str | None = None,
) -> str:
    root = tmp_path / f"repo-{work_type}-{today.isoformat()}"
    (root / "config").mkdir(parents=True)
    (root / "config" / "supervisor-deadlines.tsv").write_text(CONFIG_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    case_dir = root / "cases" / "case-a"
    (case_dir / "rounds" / "round-a" / "notes").mkdir(parents=True)
    (case_dir / "case.md").write_text(
        f"Work type: {work_type}\nAcademic year: {academic_year}\nDeadline mode: standard\n{extra_case_fields}",
        encoding="utf-8",
    )
    monkeypatch.setattr(supervisor_deadline, "repo_root", lambda: root)
    monkeypatch.setenv("THESIS_TODAY", today.isoformat() if thesis_today is None else thesis_today)

    result = supervisor_deadline.main(["scripts/supervisor-deadline", "case-a", "round-a"])

    output = capsys.readouterr().out
    assert result == 0, output
    return output


def tracked_semestral_rows() -> list[dict[str, str]]:
    return [
        row
        for row in supervisor_deadline.read_deadlines(CONFIG_PATH)
        if row.get("semestral_credit_deadline")
    ]


def test_configured_rows_print_the_semestral_context_until_the_credit_deadline(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    rows = tracked_semestral_rows()
    assert rows
    for row in rows:
        credit = supervisor_deadline.parse_date(row["semestral_credit_deadline"])
        output = run_deadline_cli(
            tmp_path,
            monkeypatch,
            capsys,
            academic_year=row["academic_year"],
            work_type=row["work_type"],
            today=credit,
        )
        assert f"Semestral credit deadline: {credit.isoformat()} (today)" in output
        if row["work_type"] == "DP":
            assert "Semestral text due in IS VUT: at least 7 days before" in output
        assert row["semestral_notes"] and f"Semestral notes: {row['semestral_notes']}" in output


def test_configured_rows_print_no_semestral_context_after_the_credit_deadline(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    for row in tracked_semestral_rows():
        credit = supervisor_deadline.parse_date(row["semestral_credit_deadline"])
        output = run_deadline_cli(
            tmp_path,
            monkeypatch,
            capsys,
            academic_year=row["academic_year"],
            work_type=row["work_type"],
            today=credit + dt.timedelta(days=1),
            extra_case_fields="Semestral defence: 2027-01-20\n",
        )
        assert "Semestral" not in output
        assert "ITT" not in output and "SEP" not in output, "semestral wording belongs in semestral_notes, not notes"
        assert row["semestral_notes"] not in output


def test_configured_row_drops_the_milestones_for_an_earned_credit_through_the_cli(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    row = next(row for row in tracked_semestral_rows() if row["work_type"] == "DP")
    start = int(row["academic_year"][:4])
    output = run_deadline_cli(
        tmp_path,
        monkeypatch,
        capsys,
        academic_year=row["academic_year"],
        work_type="DP",
        today=supervisor_deadline.parse_date(row["semestral_credit_deadline"]),
        extra_case_fields=f"Semestral credit earned: {start - 1}/{start}\n",
    )

    assert f"Semestral credit: earned in {start - 1}/{start} (case.md)" in output
    assert "Semestral text due" not in output


def test_configured_dp_windows_derive_the_text_date_from_a_recorded_defence(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    rows = [row for row in tracked_semestral_rows() if row["work_type"] == "DP"]
    assert rows
    for row in rows:
        opening = supervisor_deadline.parse_date(row["semestral_defence_from"])
        output = run_deadline_cli(
            tmp_path,
            monkeypatch,
            capsys,
            academic_year=row["academic_year"],
            work_type="DP",
            today=opening - dt.timedelta(days=14),
            extra_case_fields=f"Semestral defence: {opening.isoformat()}\n",
        )
        text_due = opening - dt.timedelta(days=7)
        assert f"Semestral text due in IS VUT: {text_due.isoformat()} (7 days left)" in output


def test_supervisor_deadline_falls_back_from_an_invalid_thesis_today_to_the_review_date(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    row = next(row for row in tracked_semestral_rows() if row["work_type"] == "DP")
    credit = row["semestral_credit_deadline"]
    output = run_deadline_cli(
        tmp_path,
        monkeypatch,
        capsys,
        academic_year=row["academic_year"],
        work_type="DP",
        today=supervisor_deadline.parse_date(credit),
        extra_case_fields=f"Review date: {credit}\n",
        thesis_today="2027-W03",
    )

    assert "Warning: THESIS_TODAY is not a calendar date in the form YYYY-MM-DD: '2027-W03'; it is ignored." in output
    assert f"Semestral credit deadline: {credit} (today)" in output


def test_supervisor_deadline_ignores_a_deadline_override_that_is_not_a_calendar_date(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    row = next(row for row in tracked_semestral_rows() if row["work_type"] == "DP")
    output = run_deadline_cli(
        tmp_path,
        monkeypatch,
        capsys,
        academic_year=row["academic_year"],
        work_type="DP",
        today=supervisor_deadline.parse_date(row["semestral_credit_deadline"]),
        extra_case_fields="Deadline override: 2027-W28\n",
    )

    assert "Warning: Deadline override in case.md is not a calendar date in the form YYYY-MM-DD: '2027-W28'" in output
    assert f"Official deadline: {row['official_deadline']}" in output
    assert "Deadline override:" not in output


def test_semestral_lines_disappear_after_the_credit_deadline_or_without_config() -> None:
    assert supervisor_deadline.semestral_lines(SEMESTRAL_ROW, "DP", {}, dt.date(2027, 2, 6)) == []
    assert supervisor_deadline.semestral_lines({}, "DP", {}, dt.date(2026, 12, 14)) == []


def test_supervisor_ready_chains_the_reading_pass_validator(monkeypatch, tmp_path: Path) -> None:
    """A malformed reading pass must fail the gate the feedback skills already run."""
    root = tmp_path / "repo"
    (root / "cases" / "case-a" / "rounds" / "round-a").mkdir(parents=True)
    monkeypatch.setattr(check_supervisor_ready, "repo_root", lambda: root)
    called: list[str] = []

    def fake_run_step(root_arg: Path, label: str, args: list[str]) -> Step:
        called.append(label)
        failed = label == "check-supervisor-reading-pass"
        return Step(label=label, command=args, returncode=1 if failed else 0, output="")

    monkeypatch.setattr(check_supervisor_ready, "run_step", fake_run_step)

    result = check_supervisor_ready.main(["scripts/check-supervisor-ready", "case-a", "round-a"])

    assert result == 1
    assert called == ["check-round-ready", "supervisor-deadline", "check-supervisor-reading-pass"]


def test_supervisor_ready_passes_when_no_reading_pass_exists(monkeypatch, tmp_path: Path) -> None:
    root = tmp_path / "repo"
    round_dir = root / "cases" / "case-a" / "rounds" / "round-a"
    round_dir.mkdir(parents=True)
    monkeypatch.setattr(check_supervisor_ready, "repo_root", lambda: root)
    monkeypatch.setattr(
        check_supervisor_ready,
        "run_step",
        lambda root_arg, label, args: Step(label=label, command=args, returncode=0, output=""),
    )

    assert check_supervisor_ready.main(["scripts/check-supervisor-ready", "case-a", "round-a"]) == 0
