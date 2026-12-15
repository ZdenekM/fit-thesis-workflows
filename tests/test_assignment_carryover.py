import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest
from thesis_review_workflow.assignment_carryover import (
    CARRIED_FROM_LABEL,
    CARRIED_INPUT_ROLE,
    named_paths,
    rewrite_paths,
)
from thesis_review_workflow.cli import check_round_ready, import_round
from thesis_review_workflow.input_provenance import sha256_file, validate_input_provenance_payload

REPO_ROOT = Path(__file__).resolve().parents[1]

FILLED_ASSIGNMENT = """# Assignment Context

This file is required before generating supervisor feedback or opponent materials.

Assignment source: topic=topic-a variant=bp approval_sha256=abc
Assignment source record: work/assignment_source/topic-a__bp__approval.json
Assignment issued: yes (asserted by operator)

## Formal Assignment Artifacts

- `inputs/zadani.pdf`, the IS export.

## Formal Assignment Text Or Summary

See `extracted/zadani.txt`. Build a synthetic evaluator that reads inputs/outputs.

## Private Assignment Notes For Student

None. The student also got `inputs/thesis.pdf` comments in person.

## Assignment Coverage Hints

-
"""

SIDECAR = "extracted/zadani.txt.pdf-extract.json"


@pytest.fixture
def repo(tmp_path: Path, monkeypatch) -> Path:
    root = tmp_path / "repo"
    shutil.copytree(REPO_ROOT / "templates", root / "templates")
    (root / "cases" / "case-a" / "rounds").mkdir(parents=True)
    monkeypatch.setattr(import_round, "repo_root", lambda: root)
    # PDF extraction is not under test, and this root has no scripts/ to run it; a failed
    # extraction is the harshest case for a carried extract.
    monkeypatch.setattr(import_round, "run_step", lambda *_args, **_kwargs: SimpleNamespace(ok=False))
    monkeypatch.setattr(check_round_ready, "repo_root", lambda: root)
    monkeypatch.setattr(check_round_ready, "run_step", lambda *_args, **_kwargs: SimpleNamespace(ok=True))
    return root


def rounds_dir(root: Path) -> Path:
    return root / "cases" / "case-a" / "rounds"


def current_round(root: Path) -> Path:
    round_id = (root / "cases" / "case-a" / "current-round.txt").read_text(encoding="utf-8").strip()
    return rounds_dir(root) / round_id


def filled_round(root: Path, round_id: str, notes: str = FILLED_ASSIGNMENT) -> Path:
    round_dir = rounds_dir(root) / round_id
    for sub in ("notes", "inputs", "extracted", "work/assignment_source"):
        (round_dir / sub).mkdir(parents=True, exist_ok=True)
    (round_dir / "notes" / "assignment.md").write_text(notes, encoding="utf-8")
    (round_dir / "inputs" / "zadani.pdf").write_bytes(b"%PDF-1.4 assignment\n")
    (round_dir / "inputs" / "thesis.pdf").write_bytes(b"%PDF-1.4 old thesis\n")
    (round_dir / "extracted" / "zadani.txt").write_text("assignment text\n", encoding="utf-8")
    (round_dir / SIDECAR).write_text(
        json.dumps({"input_pdf": {"path": "inputs/zadani.pdf"}, "output_text": {"path": "extracted/zadani.txt"}})
        + "\n",
        encoding="utf-8",
    )
    (round_dir / "work" / "assignment_source" / "topic-a__bp__approval.json").write_text("{}\n", encoding="utf-8")
    return round_dir


def upload(tmp_path: Path, name: str, content: bytes) -> Path:
    path = tmp_path / "upload" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def provenance(round_dir: Path) -> list[tuple[str, str, bool]]:
    payload = json.loads((round_dir / "work" / "input_provenance.json").read_text(encoding="utf-8"))
    assert validate_input_provenance_payload(payload, round_dir=round_dir) == []
    return [(item["role"], item["stored_ref"], item["deduplicated"]) for item in payload["inputs"]]


def gate(capsys, round_dir: Path) -> tuple[int, str]:
    capsys.readouterr()
    result = check_round_ready.main(["check-round-ready", "case-a", round_dir.name])
    return result, capsys.readouterr().err


def test_a_second_round_carries_the_assignment_and_passes_the_gate(repo: Path, capsys) -> None:
    first = filled_round(repo, "20261101-090000-first")

    assert import_round.main(["import-round", "case-a", "second"]) == 0

    second = current_round(repo)
    assert second.name != first.name
    notes = (second / "notes" / "assignment.md").read_text(encoding="utf-8")
    source_sha = sha256_file(first / "notes" / "assignment.md")
    marker = f"{CARRIED_FROM_LABEL} rounds/{first.name}/notes/assignment.md sha256={source_sha}"
    assert notes.splitlines()[2] == marker
    assert notes.replace(marker + "\n\n", "", 1) == FILLED_ASSIGNMENT
    for rel in (
        "inputs/zadani.pdf",
        "extracted/zadani.txt",
        SIDECAR,
        "work/assignment_source/topic-a__bp__approval.json",
    ):
        assert (second / rel).read_bytes() == (first / rel).read_bytes(), rel
    assert not (second / "inputs" / "thesis.pdf").exists(), "private notes are not a list of artifacts"
    assert provenance(second) == [(CARRIED_INPUT_ROLE, "inputs/zadani.pdf", False)]
    operation = json.loads((second / "work" / "operation_log.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert operation["operation"] == "carry-assignment"
    assert operation["details"] == {"source_round": first.name, "source_notes_sha256": source_sha}

    assert gate(capsys, second) == (0, "")


def test_a_chain_of_rounds_names_only_the_immediate_source_and_adds_no_lines(repo: Path) -> None:
    filled_round(repo, "20261101-090000-first")
    assert import_round.main(["import-round", "case-a", "second"]) == 0
    second = current_round(repo)
    second_notes = (second / "notes" / "assignment.md").read_text(encoding="utf-8")

    assert import_round.main(["import-round", "case-a", "third"]) == 0

    third_notes = (current_round(repo) / "notes" / "assignment.md").read_text(encoding="utf-8")
    assert len(third_notes.splitlines()) == len(second_notes.splitlines())
    carried_lines = [line for line in third_notes.splitlines() if line.startswith(CARRIED_FROM_LABEL)]
    assert len(carried_lines) == 1
    assert f"rounds/{second.name}/notes/assignment.md" in carried_lines[0]
    assert (current_round(repo) / "inputs" / "zadani.pdf").is_file()


def test_an_unfilled_newer_round_is_skipped_for_the_newest_filled_one(repo: Path) -> None:
    filled_round(repo, "20261101-090000-first")
    blank = rounds_dir(repo) / "20261110-090000-blank"
    (blank / "notes").mkdir(parents=True)
    shutil.copy2(repo / "templates" / "assignment.md", blank / "notes" / "assignment.md")

    assert import_round.main(["import-round", "case-a", "third"]) == 0

    notes = (current_round(repo) / "notes" / "assignment.md").read_text(encoding="utf-8")
    assert "rounds/20261101-090000-first/notes/assignment.md" in notes


def test_a_case_without_assignment_content_gets_the_blank_template(repo: Path, capsys) -> None:
    assert import_round.main(["import-round", "case-a", "first"]) == 0
    first = current_round(repo)
    template = (repo / "templates" / "assignment.md").read_text(encoding="utf-8")
    assert (first / "notes" / "assignment.md").read_text(encoding="utf-8") == template
    assert not (first / "work" / "operation_log.jsonl").exists()

    assert import_round.main(["import-round", "case-a", "second"]) == 0

    second = current_round(repo)
    assert (second / "notes" / "assignment.md").read_text(encoding="utf-8") == template
    result, err = gate(capsys, second)
    assert result == 1
    assert "Missing private assignment notes" in err


def test_opting_out_scaffolds_the_blank_template(repo: Path) -> None:
    filled_round(repo, "20261101-090000-first")

    assert import_round.main(["import-round", "--no-carry-assignment", "case-a", "changed"]) == 0

    second = current_round(repo)
    template = (repo / "templates" / "assignment.md").read_text(encoding="utf-8")
    assert (second / "notes" / "assignment.md").read_text(encoding="utf-8") == template
    assert not (second / "inputs" / "zadani.pdf").exists()


def only_first_round(root: Path) -> bool:
    return sorted(path.name for path in rounds_dir(root).iterdir()) == ["20261101-090000-first"]


def test_a_different_input_that_meets_a_carried_artifact_only_by_case_is_refused(
    repo: Path, tmp_path: Path, capsys
) -> None:
    filled_round(repo, "20261101-090000-first")
    new_assignment = upload(tmp_path, "Zadani.pdf", b"%PDF-1.4 a different assignment\n")

    assert import_round.main(["import-round", "case-a", "second", str(new_assignment)]) == 1

    err = capsys.readouterr().err
    assert "differ only by case on Windows" in err
    assert "--no-carry-assignment" in err
    assert only_first_round(repo), "a refused import must leave no round behind"


def test_the_same_assignment_supplied_again_is_stored_once_and_keeps_its_extract(repo: Path, tmp_path: Path) -> None:
    first = filled_round(repo, "20261101-090000-first")
    again = upload(tmp_path, "zadani.pdf", (first / "inputs" / "zadani.pdf").read_bytes())
    renamed = upload(tmp_path, "renamed.pdf", (first / "inputs" / "zadani.pdf").read_bytes())

    assert import_round.main(["import-round", "case-a", "second", str(again), str(renamed)]) == 0

    second = current_round(repo)
    assert provenance(second) == [
        (CARRIED_INPUT_ROLE, "inputs/zadani.pdf", False),
        ("input", "inputs/zadani.pdf", True),
        ("input", "inputs/zadani.pdf", True),
    ]
    assert sorted(path.name for path in (second / "inputs").iterdir()) == ["zadani.pdf"]
    assert (second / "extracted" / "zadani.txt").read_text(encoding="utf-8") == "assignment text\n"
    assert (second / SIDECAR).is_file()


def test_an_input_cannot_answer_a_reference_the_source_round_lacks(repo: Path, tmp_path: Path, capsys) -> None:
    first = filled_round(repo, "20261101-090000-first")
    (first / "extracted" / "zadani.txt").unlink()
    (first / SIDECAR).unlink()
    (first / "inputs" / "zadani.pdf").unlink()
    unrelated = upload(tmp_path, "zadani.pdf", b"%PDF-1.4 something else\n")

    assert import_round.main(["import-round", "case-a", "second", str(unrelated)]) == 1

    assert "takes the place of inputs/zadani.pdf" in capsys.readouterr().err
    assert only_first_round(repo)


def test_a_named_artifact_the_source_round_lacks_is_reported_not_invented(repo: Path, capsys) -> None:
    first = filled_round(repo, "20261101-090000-first")
    (first / "extracted" / "zadani.txt").unlink()
    (first / "inputs" / "zadani.pdf").unlink()

    assert import_round.main(["import-round", "case-a", "second"]) == 0

    err = capsys.readouterr().err
    assert "names inputs/zadani.pdf" in err
    assert "names extracted/zadani.txt" in err
    assert not (current_round(repo) / "inputs" / "zadani.pdf").exists()


def test_a_directory_input_over_a_carried_file_is_refused(repo: Path, tmp_path: Path, capsys) -> None:
    notes = FILLED_ASSIGNMENT.replace("`inputs/zadani.pdf`", "`inputs/assignment/zadani.pdf`")
    first = filled_round(repo, "20261101-090000-first", notes=notes)
    (first / "inputs" / "assignment").mkdir()
    shutil.copy2(first / "inputs" / "zadani.pdf", first / "inputs" / "assignment" / "zadani.pdf")
    directory = tmp_path / "upload" / "assignment"
    directory.mkdir(parents=True)
    (directory / "other.txt").write_text("x\n", encoding="utf-8")

    assert import_round.main(["import-round", "case-a", "second", str(directory)]) == 1

    assert "takes the place of inputs/assignment/zadani.pdf" in capsys.readouterr().err
    assert only_first_round(repo)


def test_a_source_name_the_planner_normalizes_is_rewritten_in_the_notes(repo: Path) -> None:
    notes = FILLED_ASSIGNMENT.replace("inputs/zadani.pdf", "inputs/Zadání (1).pdf").replace(
        "extracted/zadani.txt", "extracted/Zadání (1).txt"
    )
    first = filled_round(repo, "20261101-090000-first", notes=notes)
    (first / "inputs" / "zadani.pdf").rename(first / "inputs" / "Zadání (1).pdf")
    (first / "extracted" / "zadani.txt").rename(first / "extracted" / "Zadání (1).txt")

    assert import_round.main(["import-round", "case-a", "second"]) == 0

    second = current_round(repo)
    carried = (second / "notes" / "assignment.md").read_text(encoding="utf-8")
    assert "`inputs/Zadání.pdf`" in carried
    assert "`extracted/Zadání.txt`" in carried
    assert (second / "inputs" / "Zadání.pdf").is_file()
    assert not (second / "extracted" / "Zadání (1).txt").exists(), "its sidecar would name the old path"


def test_a_round_linked_from_another_case_is_not_carried(repo: Path, capsys) -> None:
    other_case_rounds = repo / "cases" / "case-b" / "rounds"
    other = filled_round(repo, "20261101-090000-first")
    other_case_rounds.mkdir(parents=True)
    other.rename(other_case_rounds / other.name)
    (rounds_dir(repo) / other.name).symlink_to(other_case_rounds / other.name, target_is_directory=True)

    assert import_round.main(["import-round", "case-a", "second"]) == 1

    assert "outside" in capsys.readouterr().err
    assert [path.name for path in rounds_dir(repo).iterdir()] == [other.name]


def test_a_named_file_linking_out_of_its_round_is_not_carried(repo: Path, tmp_path: Path, capsys) -> None:
    first = filled_round(repo, "20261101-090000-first")
    outside = upload(tmp_path, "outside.pdf", b"%PDF-1.4 outside\n")
    (first / "inputs" / "zadani.pdf").unlink()
    (first / "inputs" / "zadani.pdf").symlink_to(outside)

    assert import_round.main(["import-round", "case-a", "second"]) == 0

    assert "names inputs/zadani.pdf" in capsys.readouterr().err
    assert not (current_round(repo) / "inputs" / "zadani.pdf").exists()


def test_notes_that_are_not_utf8_stop_the_import(repo: Path, capsys) -> None:
    first = filled_round(repo, "20261101-090000-first")
    (first / "notes" / "assignment.md").write_bytes("# Zadání\n".encode("cp1250"))

    assert import_round.main(["import-round", "case-a", "second"]) == 1

    assert "is not UTF-8" in capsys.readouterr().err
    assert only_first_round(repo)


def test_only_structural_references_are_artifacts() -> None:
    notes = """# Assignment Context

Assignment source record: work/assignment_source/topic-a__bp__approval.json

## Formal Assignment Artifacts

- TODO: see `inputs/todo.pdf`
- inputs/bare.pdf
- **inputs/bold.pdf**
- [IS export](inputs/linked.pdf)
- `inputs\\windows.pdf`

## Formal Assignment Text Or Summary

Reads inputs/outputs and `inputs/Assignment-(draft).pdf`.

## Private Assignment Notes For Student

- `inputs/private.pdf`
"""

    assert named_paths(notes) == [
        "work/assignment_source/topic-a__bp__approval.json",
        "inputs/bare.pdf",
        "inputs/linked.pdf",
        "inputs/windows.pdf",
        "inputs/Assignment-(draft).pdf",
    ]


def test_the_template_names_no_artifact(repo: Path) -> None:
    template = (repo / "templates" / "assignment.md").read_text(encoding="utf-8")

    assert named_paths(template) == []


def test_a_rename_rewrites_whole_paths_in_either_separator() -> None:
    text = "`inputs/a b.pdf`, `inputs\\a b.pdf`, `inputs/a b.pdf.bak`, `old/inputs/a b.pdf`"

    assert rewrite_paths(text, {"inputs/a b.pdf": "inputs/a-b.pdf"}) == (
        "`inputs/a-b.pdf`, `inputs/a-b.pdf`, `inputs/a b.pdf.bak`, `old/inputs/a b.pdf`"
    )


def test_a_hand_named_round_is_never_taken_for_the_newest(repo: Path) -> None:
    filled_round(repo, "20261101-090000-first")
    filled_round(repo, "final", notes=FILLED_ASSIGNMENT.replace("synthetic evaluator", "different evaluator"))

    assert import_round.main(["import-round", "case-a", "second"]) == 0

    notes = (current_round(repo) / "notes" / "assignment.md").read_text(encoding="utf-8")
    assert "rounds/20261101-090000-first/notes/assignment.md" in notes


def test_the_blank_template_names_no_formal_artifact_to_the_gate(repo: Path) -> None:
    notes = repo / "templates" / "assignment.md"

    assert not check_round_ready.section_has_content(notes, "## Formal Assignment Artifacts")


def test_a_todo_list_item_is_a_placeholder_and_a_real_item_is_content(tmp_path: Path) -> None:
    notes = tmp_path / "assignment.md"
    notes.write_text("## Formal Assignment Artifacts\n\n- TODO: add the PDF\n* TODO later\n", encoding="utf-8")
    assert not check_round_ready.section_has_content(notes, "## Formal Assignment Artifacts")

    notes.write_text("## Formal Assignment Artifacts\n\n- `inputs/zadani.pdf`\n", encoding="utf-8")
    assert check_round_ready.section_has_content(notes, "## Formal Assignment Artifacts")


def test_a_sidecar_whose_pdf_is_not_carried_unchanged_stays_behind(repo: Path) -> None:
    notes = FILLED_ASSIGNMENT.replace("inputs/zadani.pdf", "inputs/Zadání (1).pdf").replace(
        "`extracted/zadani.txt`", "`extracted/zadani-2.txt`"
    )
    first = filled_round(repo, "20261101-090000-first", notes=notes)
    (first / "inputs" / "zadani.pdf").rename(first / "inputs" / "Zadání (1).pdf")
    (first / "extracted" / "zadani.txt").rename(first / "extracted" / "zadani-2.txt")
    (first / SIDECAR).write_text(json.dumps({"input_pdf": {"path": "inputs/Zadání (1).pdf"}}) + "\n", encoding="utf-8")
    (first / SIDECAR).rename(first / "extracted" / "zadani-2.txt.pdf-extract.json")

    assert import_round.main(["import-round", "case-a", "second"]) == 0

    second = current_round(repo)
    assert (second / "extracted" / "zadani-2.txt").is_file(), "the notes name the extract, so it is carried"
    assert not (second / "extracted" / "zadani-2.txt.pdf-extract.json").exists()


def sidecar_for(round_dir: Path, rel: str, pdf: str | None) -> None:
    (round_dir / rel).write_text(json.dumps({"input_pdf": {"path": pdf}}) + "\n", encoding="utf-8")


def test_a_derived_extract_with_another_pdfs_sidecar_is_not_carried(repo: Path) -> None:
    """Bootstrap's unique extract names can give `zadani.txt` to a different PDF."""

    notes = FILLED_ASSIGNMENT.replace("See `extracted/zadani.txt`. ", "")
    first = filled_round(repo, "20261101-090000-first", notes=notes)
    sidecar_for(first, SIDECAR, "inputs/a/zadani.pdf")

    assert import_round.main(["import-round", "case-a", "second"]) == 0

    second = current_round(repo)
    assert (second / "inputs" / "zadani.pdf").is_file()
    assert not (second / "extracted" / "zadani.txt").exists(), "another PDF's text, extracted afresh instead"
    assert not (second / SIDECAR).exists()


def test_a_derived_extract_without_a_sidecar_is_not_carried(repo: Path) -> None:
    notes = FILLED_ASSIGNMENT.replace("See `extracted/zadani.txt`. ", "")
    first = filled_round(repo, "20261101-090000-first", notes=notes)
    (first / SIDECAR).unlink()

    assert import_round.main(["import-round", "case-a", "second"]) == 0

    assert not (current_round(repo) / "extracted" / "zadani.txt").exists()


def test_a_named_extract_survives_a_failed_fresh_extraction(repo: Path) -> None:
    first = filled_round(repo, "20261101-090000-first")
    sidecar_for(first, SIDECAR, None)  # recorded from a PDF outside the round

    assert import_round.main(["import-round", "case-a", "second"]) == 0

    second = current_round(repo)
    assert (second / "extracted" / "zadani.txt").read_text(encoding="utf-8") == "assignment text\n"
    assert not (second / SIDECAR).exists()


@pytest.mark.parametrize(
    "line",
    ["- TODO: add", "-TODO: add", "* TODO later", "+ TODO: add", "1. TODO: add", "- [ ] TODO: add", "TODO: add"],
)
def test_list_forms_of_a_placeholder_are_placeholders(line: str) -> None:
    assert check_round_ready.is_placeholder(line)


@pytest.mark.parametrize("line", ["- `inputs/zadani.pdf`", "- TODOs were all resolved in IS", "**TODO:** none"])
def test_real_lines_are_not_placeholders(line: str) -> None:
    assert not check_round_ready.is_placeholder(line)
