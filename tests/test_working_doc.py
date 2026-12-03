"""Working-document docx extraction and comparison, on synthetic docx files built in the test."""

from __future__ import annotations

import os
import time
import zipfile
from pathlib import Path

import pytest
from thesis_review_workflow.working_doc import (
    WorkingDocError,
    compare_markdown,
    extract_media,
    read_working_doc,
    render_markdown,
)

NS = (
    'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" '
    'xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml"'
)

STYLES = f"""<?xml version="1.0" encoding="UTF-8"?>
<w:styles {NS}>
  <w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/></w:style>
  <w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/></w:style>
  <w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/></w:style>
</w:styles>"""

REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
RELS = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    f'<Relationship Id="rImg" Type="{REL_TYPE}/image" Target="media/image1.png"/>'
    f'<Relationship Id="rLink" Type="{REL_TYPE}/hyperlink" Target="https://example.org/paper" TargetMode="External"/>'
    "</Relationships>"
)


def p(text: str, style: str = "", num_level: int | None = None) -> str:
    ppr = ""
    if style or num_level is not None:
        inner = f'<w:pStyle w:val="{style}"/>' if style else ""
        if num_level is not None:
            inner += f'<w:numPr><w:ilvl w:val="{num_level}"/><w:numId w:val="1"/></w:numPr>'
        ppr = f"<w:pPr>{inner}</w:pPr>"
    return f'<w:p>{ppr}<w:r><w:t xml:space="preserve">{text}</w:t></w:r></w:p>'


def document(body: str) -> str:
    return f'<?xml version="1.0" encoding="UTF-8"?><w:document {NS}><w:body>{body}</w:body></w:document>'


def comments_xml(entries: list[tuple[str, str, str, str]]) -> str:
    items = "".join(
        f'<w:comment w:id="{cid}" w:author="{author}" w:date="2026-11-01T10:00:00Z">'
        f'<w:p w14:paraId="{para}"><w:r><w:t>{text}</w:t></w:r></w:p></w:comment>'
        for cid, author, text, para in entries
    )
    return f'<?xml version="1.0" encoding="UTF-8"?><w:comments {NS}>{items}</w:comments>'


def comments_extended(entries: list[tuple[str, str]]) -> str:
    items = "".join(
        f'<w15:commentEx w15:paraId="{para}"' + (f' w15:paraIdParent="{parent}"' if parent else "") + ' w15:done="0"/>'
        for para, parent in entries
    )
    return f'<?xml version="1.0" encoding="UTF-8"?><w15:commentsEx {NS}>{items}</w15:commentsEx>'


def build_docx(path: Path, body: str, *, comments: str = "", extended: str = "", image: bytes | None = None) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("word/document.xml", document(body))
        archive.writestr("word/styles.xml", STYLES)
        archive.writestr("word/_rels/document.xml.rels", RELS)
        if comments:
            archive.writestr("word/comments.xml", comments)
        if extended:
            archive.writestr("word/commentsExtended.xml", extended)
        if image is not None:
            archive.writestr("word/media/image1.png", image)
    return path


IMAGE_RUN = '<w:p><w:r><w:drawing><a:blip r:embed="rImg"/></w:drawing></w:r></w:p>'


def sample_body(goal: str = "Cílem je pomoci uživatelům.") -> str:
    return (
        p("Pracovní dokument", "Title")
        + p("Cíl práce", "Heading2")
        + '<w:p><w:commentRangeStart w:id="0"/><w:r><w:t>'
        + goal
        + '</w:t></w:r><w:commentRangeEnd w:id="0"/><w:r><w:commentReference w:id="0"/></w:r></w:p>'
        + p("Rešerše", "Heading2")
        + p("První položka", num_level=0)
        + p("Vnořená položka", num_level=1)
        + '<w:p><w:hyperlink r:id="rLink"><w:r><w:t>článek</w:t></w:r></w:hyperlink></w:p>'
        + "<w:tbl><w:tr><w:tc>"
        + p("Nástroj")
        + "</w:tc><w:tc>"
        + p("Poznámka")
        + "</w:tc></w:tr><w:tr><w:tc>"
        + p("A|B")
        + "</w:tc><w:tc>"
        + p("ok")
        + "</w:tc></w:tr></w:tbl>"
        + '<w:p><w:ins w:id="9" w:author="x"><w:r><w:t>vloženo</w:t></w:r></w:ins>'
        + '<w:del w:id="10" w:author="x"><w:r><w:delText>smazáno</w:delText></w:r></w:del></w:p>'
        + IMAGE_RUN
    )


def sample_comments() -> tuple[str, str]:
    return (
        comments_xml(
            [
                ("0", "Vedoucí", "Upřesněte cíl.", "000000A1"),
                ("1", "Student", "Doplním.", "000000A2"),
            ]
        ),
        comments_extended([("000000A1", ""), ("000000A2", "000000A1")]),
    )


def test_structure_comments_and_images_are_extracted(tmp_path: Path) -> None:
    comments, extended = sample_comments()
    path = build_docx(tmp_path / "doc.docx", sample_body(), comments=comments, extended=extended, image=b"PNG1")

    doc = read_working_doc(path)
    markdown = render_markdown(doc, source_name="doc.docx", sha256="abc", media_dir_rel="doc_media")

    assert "## Pracovní dokument" in markdown
    assert "### Cíl práce" in markdown
    assert "- První položka" in markdown
    assert "  - Vnořená položka" in markdown
    assert "[článek](https://example.org/paper)" in markdown
    assert "| Nástroj | Poznámka |" in markdown
    assert "| A\\|B | ok |" in markdown
    assert "{+vloženo+}{-smazáno-}" in markdown
    assert "![image-01.png](doc_media/image-01.png)" in markdown
    reply = next(comment for comment in doc.comments if comment.comment_id == "1")
    assert reply.parent_id == "0"
    root = next(comment for comment in doc.comments if comment.comment_id == "0")
    assert root.anchor == "Cílem je pomoci uživatelům."
    assert "- **Vedoucí**, 2026-11-01T10:00:00Z: Upřesněte cíl." in markdown
    assert "  - **Student**, 2026-11-01T10:00:00Z: Doplním." in markdown

    written = extract_media(path, doc, tmp_path / "media")
    assert [item.read_bytes() for item in written] == [b"PNG1"]


def test_a_doctype_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "evil.docx"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "word/document.xml",
            '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><w:document ' + NS + "><w:body/></w:document>",
        )
    with pytest.raises(WorkingDocError, match="DOCTYPE"):
        read_working_doc(path)


def test_a_non_word_zip_and_a_non_zip_are_refused(tmp_path: Path) -> None:
    other = tmp_path / "other.docx"
    with zipfile.ZipFile(other, "w") as archive:
        archive.writestr("content.xml", "<x/>")
    with pytest.raises(WorkingDocError, match="not a Word document"):
        read_working_doc(other)
    text = tmp_path / "text.docx"
    text.write_text("plain", encoding="utf-8")
    with pytest.raises(WorkingDocError, match="not a readable"):
        read_working_doc(text)


def test_comparison_reports_sections_comments_and_images_structurally(tmp_path: Path) -> None:
    comments, extended = sample_comments()
    before = read_working_doc(
        build_docx(tmp_path / "a.docx", sample_body(), comments=comments, extended=extended, image=b"PNG1")
    )
    new_comments = comments_xml(
        [
            ("0", "Vedoucí", "Upřesněte cíl.", "000000A1"),
            ("2", "Vedoucí", "Kde je návrh?", "000000A3"),
        ]
    )
    after_body = sample_body("Cílem je odhalit konflikty.") + p("Návrh", "Heading2") + p("Nový oddíl.")
    after = read_working_doc(build_docx(tmp_path / "b.docx", after_body, comments=new_comments, image=b"PNG2"))

    report = compare_markdown(before, after, previous_ref="r1/inputs/a.docx", current_ref="r2/inputs/b.docx")

    # The goal sentence changed, and so did the picture in the research section.
    assert "- sections: 1 added, 0 removed, 2 changed" in report
    assert "- Pracovní dokument > Návrh (1 lines)" in report
    assert "### Pracovní dokument > Cíl práce" in report
    assert "-Cílem je pomoci uživatelům." in report
    assert "+Cílem je odhalit konflikty." in report
    assert "**Vedoucí**, 2026-11-01T10:00:00Z: Kde je návrh?" in report
    assert "**Student**: Doplním." in report
    assert "**Vedoucí**: Upřesněte cíl." not in report  # same comment, its anchor text changed
    assert "- added: 1, removed: 1, unchanged: 0" in report


def test_a_renumbered_identical_image_is_not_a_change(tmp_path: Path) -> None:
    first = read_working_doc(build_docx(tmp_path / "a.docx", p("Oddíl", "Heading2") + IMAGE_RUN, image=b"SAME"))
    renumbered_rels = RELS.replace("media/image1.png", "media/image7.png")
    path = tmp_path / "b.docx"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("word/document.xml", document(p("Oddíl", "Heading2") + IMAGE_RUN))
        archive.writestr("word/styles.xml", STYLES)
        archive.writestr("word/_rels/document.xml.rels", renumbered_rels)
        archive.writestr("word/media/image7.png", b"SAME")
    second = read_working_doc(path)

    report = compare_markdown(first, second, previous_ref="a", current_ref="b")

    assert "- sections: 0 added, 0 removed, 0 changed" in report
    assert "- added: 0, removed: 0, unchanged: 1" in report


# -- import-working-doc ------------------------------------------------------------------------

import json  # noqa: E402

from thesis_review_workflow.cli import import_working_doc  # noqa: E402
from thesis_review_workflow.input_provenance import (  # noqa: E402
    INPUT_PROVENANCE_REL,
    validate_input_provenance_payload,
)
from thesis_review_workflow.rag_case_mirror import select_case_markdown  # noqa: E402
from thesis_review_workflow.review_pipeline_orchestration import (  # noqa: E402
    RoundMaterialDescriptor,
    plan_review_round_start,
)


def make_case(tmp_path: Path, monkeypatch) -> tuple[Path, Path, Path]:
    root = tmp_path / "repo"
    case_dir = root / "cases" / "case-a"
    round_one = case_dir / "rounds" / "20261101-100000-first"
    round_two = case_dir / "rounds" / "20261115-100000-second"
    for round_dir in (round_one, round_two):
        for sub in ("inputs", "extracted", "work", "notes", "outputs"):
            (round_dir / sub).mkdir(parents=True)
    (case_dir / "current-round.txt").write_text(round_two.name + "\n", encoding="utf-8")
    monkeypatch.setattr(import_working_doc, "repo_root", lambda: root)
    return root, round_one, round_two


def run(*argv: str) -> int:
    return import_working_doc.main(["import-working-doc", *argv])


def docx_v1(tmp_path: Path) -> Path:
    comments, extended = sample_comments()
    return build_docx(
        tmp_path / "BP (Student) (1).docx", sample_body(), comments=comments, extended=extended, image=b"PNG1"
    )


def docx_v2(tmp_path: Path) -> Path:
    body = sample_body("Cílem je odhalit konflikty.") + p("Návrh", "Heading2") + p("Nový oddíl.")
    return build_docx(tmp_path / "BP (Student) (2).docx", body, comments=comments_xml([]), image=None)


def provenance(round_dir: Path) -> dict:
    return json.loads((round_dir / INPUT_PROVENANCE_REL).read_text(encoding="utf-8"))


def test_an_import_stores_one_version_identity_and_compares_with_the_previous_round(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    _root, round_one, round_two = make_case(tmp_path, monkeypatch)

    assert run("case-a", str(docx_v1(tmp_path)), round_one.name, "--date", "2026-11-01") == 0
    assert run("case-a", str(docx_v2(tmp_path)), "--date", "2026-11-15") == 0

    assert (round_one / "inputs/working-doc-2026-11-01.docx").is_file()
    assert (round_one / "extracted/working-doc-2026-11-01.md").is_file()
    assert (round_one / "extracted/working-doc-2026-11-01_media/image-01.png").read_bytes() == b"PNG1"
    changes = (round_two / "extracted/working-doc-2026-11-15.changes.md").read_text(encoding="utf-8")
    assert "rounds/20261101-100000-first/inputs/working-doc-2026-11-01.docx" in changes
    assert "- Pracovní dokument > Návrh (1 lines)" in changes
    assert "**Vedoucí**: Upřesněte cíl." in changes  # the comment is gone from the new export
    payload = provenance(round_two)
    assert [item["role"] for item in payload["inputs"]] == ["working_document"]
    assert payload["inputs"][0]["original_name"] == "BP (Student) (2).docx"
    assert validate_input_provenance_payload(payload, round_dir=round_two) == []
    log = (round_two / "work/operation_log.jsonl").read_text(encoding="utf-8")
    assert '"operation": "import-working-doc"' in log
    assert "--working-doc inputs/working-doc-2026-11-15.docx" in capsys.readouterr().out
    assert not (round_two / "work" / import_working_doc.LOCK_NAME).exists()


def test_two_versions_on_one_day_get_distinct_ids_and_a_retry_rebuilds_in_place(tmp_path: Path, monkeypatch) -> None:
    _root, _round_one, round_two = make_case(tmp_path, monkeypatch)
    first, second = docx_v1(tmp_path), docx_v2(tmp_path)

    assert run("case-a", str(first), "--date", "2026-11-15") == 0
    assert run("case-a", str(second), "--date", "2026-11-15") == 0
    (round_two / "extracted/working-doc-2026-11-15-2.md").unlink()  # an interrupted earlier run
    assert run("case-a", str(second), "--date", "2026-11-15") == 0

    stored = sorted(path.name for path in (round_two / "inputs").iterdir())
    assert stored == ["working-doc-2026-11-15-2.docx", "working-doc-2026-11-15.docx"]
    assert (round_two / "extracted/working-doc-2026-11-15-2.md").is_file()
    refs = [item["stored_ref"] for item in provenance(round_two)["inputs"]]
    assert refs == ["inputs/working-doc-2026-11-15.docx", "inputs/working-doc-2026-11-15-2.docx"]
    changes = (round_two / "extracted/working-doc-2026-11-15-2.changes.md").read_text(encoding="utf-8")
    assert "rounds/20261115-100000-second/inputs/working-doc-2026-11-15.docx" in changes
    # Only the newest import keeps its images under extracted/, which counts as media evidence.
    assert not (round_two / "extracted/working-doc-2026-11-15_media").exists()


def test_previous_names_a_docx_stored_before_the_command_existed(tmp_path: Path, monkeypatch) -> None:
    _root, round_one, round_two = make_case(tmp_path, monkeypatch)
    legacy = round_one / "inputs" / "BP-Student.docx"
    legacy.write_bytes(docx_v1(tmp_path).read_bytes())

    assert run("case-a", str(docx_v2(tmp_path)), "--previous", f"rounds/{round_one.name}/inputs/BP-Student.docx") == 0
    report = next((round_two / "extracted").glob("*.changes.md")).read_text(encoding="utf-8")
    assert f"rounds/{round_one.name}/inputs/BP-Student.docx" in report
    assert run("case-a", str(docx_v2(tmp_path)), "--previous", "../elsewhere.docx") == 1


def test_a_case_tree_redirected_out_of_the_private_root_is_refused(tmp_path: Path, monkeypatch) -> None:
    root, _round_one, round_two = make_case(tmp_path, monkeypatch)
    outside = root / "docs" / "leak"
    outside.mkdir(parents=True)
    extracted = round_two / "extracted"
    extracted.rmdir()
    extracted.symlink_to(outside, target_is_directory=True)

    assert run("case-a", str(docx_v1(tmp_path))) == 1
    assert not any(outside.iterdir())
    assert not any((round_two / "inputs").iterdir())
    assert not (round_two / INPUT_PROVENANCE_REL).exists()


def test_a_concurrent_import_is_refused(tmp_path: Path, monkeypatch, capsys) -> None:
    _root, _round_one, round_two = make_case(tmp_path, monkeypatch)
    (round_two / "work" / import_working_doc.LOCK_NAME).write_text("", encoding="utf-8")

    assert run("case-a", str(docx_v1(tmp_path))) == 1
    assert "another import-working-doc is running" in capsys.readouterr().err
    assert not any((round_two / "inputs").iterdir())


def test_a_broken_docx_writes_nothing(tmp_path: Path, monkeypatch) -> None:
    _root, _round_one, round_two = make_case(tmp_path, monkeypatch)
    broken = tmp_path / "broken.docx"
    broken.write_text("not a zip", encoding="utf-8")

    assert run("case-a", str(broken)) == 1
    assert not any((round_two / "inputs").iterdir())
    assert not any((round_two / "extracted").iterdir())
    assert not any(path.name.startswith(".tmp-") for path in round_two.parents[1].iterdir())


def test_the_rag_mirror_does_not_select_any_working_document_derivative(tmp_path: Path, monkeypatch) -> None:
    root, round_one, round_two = make_case(tmp_path, monkeypatch)
    assert run("case-a", str(docx_v1(tmp_path)), round_one.name) == 0
    assert run("case-a", str(docx_v2(tmp_path))) == 0
    (round_two / "notes" / "round-notes.md").write_text("# Notes\n", encoding="utf-8")

    mirrored = select_case_markdown(root / "cases")
    assert "case-a/rounds/20261115-100000-second/notes/round-notes.md" in mirrored  # the mirror does run
    assert [path for path in mirrored if "working-doc" in path or "working_doc" in path] == []


def test_a_working_document_counts_as_a_fresh_round_material() -> None:
    fresh = plan_review_round_start(
        case_id="case-a",
        round_id="r",
        profile_id="supervisor_feedback",
        materials=(RoundMaterialDescriptor("working_document", path="inputs/working-doc-2026-11-15.docx"),),
        fresh_materials_expected=True,
    )
    assert fresh.blockers == ()
    stale = plan_review_round_start(
        case_id="case-a",
        round_id="r",
        profile_id="supervisor_feedback",
        materials=(
            RoundMaterialDescriptor("working_document", path="inputs/working-doc-2026-11-15.docx", currentness="stale"),
        ),
        fresh_materials_expected=True,
    )
    assert [blocker.code for blocker in stale.blockers] == ["fresh_materials_missing"]
    misplaced = plan_review_round_start(
        case_id="case-a",
        round_id="r",
        profile_id="supervisor_feedback",
        materials=(RoundMaterialDescriptor("working_document", path="extracted/working-doc-2026-11-15.md"),),
    )
    assert [blocker.code for blocker in misplaced.blockers] == ["invalid_material_descriptor"]


def test_reimporting_an_older_version_keeps_the_newest_one_current(tmp_path: Path, monkeypatch) -> None:
    _root, round_one, round_two = make_case(tmp_path, monkeypatch)
    assert run("case-a", str(docx_v1(tmp_path)), round_one.name, "--date", "2026-11-01") == 0
    first, second = docx_v1(tmp_path), docx_v2(tmp_path)
    second_with_image = build_docx(tmp_path / "v2img.docx", sample_body("Jiný cíl.") + IMAGE_RUN, image=b"PNG9")
    assert run("case-a", str(first), "--date", "2026-11-15") == 0
    assert run("case-a", str(second_with_image), "--date", "2026-11-15") == 0
    report_before = (round_two / "extracted/working-doc-2026-11-15.changes.md").read_text(encoding="utf-8")

    assert run("case-a", str(first), "--date", "2026-11-20") == 0  # same bytes, other day: same id

    assert sorted(p.name for p in (round_two / "inputs").iterdir()) == [
        "working-doc-2026-11-15-2.docx",
        "working-doc-2026-11-15.docx",
    ]
    assert (round_two / "extracted/working-doc-2026-11-15-2_media").is_dir()
    assert not (round_two / "extracted/working-doc-2026-11-15_media").exists()
    assert (round_two / "extracted/working-doc-2026-11-15.changes.md").read_text(encoding="utf-8") == report_before
    assert "rounds/20261101-100000-first/inputs/working-doc-2026-11-01.docx" in report_before
    assert second.is_file()


def test_an_import_into_an_earlier_round_never_compares_with_a_later_one(tmp_path: Path, monkeypatch) -> None:
    _root, round_one, round_two = make_case(tmp_path, monkeypatch)
    assert run("case-a", str(docx_v2(tmp_path)), round_two.name) == 0
    assert run("case-a", str(docx_v1(tmp_path)), round_one.name) == 0

    report = next((round_one / "extracted").glob("*.changes.md")).read_text(encoding="utf-8")
    assert "nothing to compare" in report


@pytest.mark.skipif(os.name != "posix", reason="only POSIX can probe a PID without touching the process")
def test_a_lock_left_by_a_dead_process_and_its_staging_are_cleared(tmp_path: Path, monkeypatch) -> None:
    _root, _round_one, round_two = make_case(tmp_path, monkeypatch)
    (round_two / "work" / import_working_doc.LOCK_NAME).write_text("999999999\n", encoding="ascii")
    leftover = round_two.parents[1] / f"{import_working_doc.STAGING_PREFIX}999999999" / "media"
    leftover.mkdir(parents=True)
    (leftover / "image-01.png").write_bytes(b"old")

    assert run("case-a", str(docx_v1(tmp_path))) == 0
    assert not leftover.parent.exists()


def test_an_old_lock_whose_owner_cannot_be_asked_is_broken_on_every_platform(tmp_path: Path, monkeypatch) -> None:
    _root, _round_one, round_two = make_case(tmp_path, monkeypatch)
    lock = round_two / "work" / import_working_doc.LOCK_NAME
    lock.write_text("unknown\n", encoding="ascii")
    old = time.time() - import_working_doc.STALE_LOCK_SECONDS - 60
    os.utime(lock, (old, old))

    assert run("case-a", str(docx_v1(tmp_path))) == 0
    assert not lock.exists()


def test_round_start_refuses_a_working_document_that_was_not_imported(tmp_path: Path, monkeypatch) -> None:
    from thesis_review_workflow.cli.review_round_start import working_document_errors

    _root, _round_one, round_two = make_case(tmp_path, monkeypatch)
    assert run("case-a", str(docx_v1(tmp_path)), "--date", "2026-11-15") == 0
    (round_two / "inputs/loose.docx").write_bytes(b"x")

    def descriptor(path: str) -> RoundMaterialDescriptor:
        return RoundMaterialDescriptor("working_document", path=path)

    assert working_document_errors(round_two, (descriptor("inputs/working-doc-2026-11-15.docx"),)) == []
    assert working_document_errors(round_two, (descriptor("inputs/working-doc-2026-12-30.docx"),))
    assert working_document_errors(round_two, (descriptor("inputs/loose.docx"),))
    assert run("case-a", str(docx_v2(tmp_path)), "--date", "2026-11-15") == 0
    older = working_document_errors(round_two, (descriptor("inputs/working-doc-2026-11-15.docx"),))
    assert older and "newest" in older[0]
    (round_two / "inputs/working-doc-2026-11-15-2.docx").write_bytes(b"changed")
    changed = working_document_errors(round_two, (descriptor("inputs/working-doc-2026-11-15-2.docx"),))
    assert changed and "changed after it was imported" in changed[0]


def test_the_reviewer_briefing_lists_the_newest_extract_and_change_report(tmp_path: Path, monkeypatch) -> None:
    from thesis_review_workflow.review_packets import extracted_text_paths

    _root, _round_one, round_two = make_case(tmp_path, monkeypatch)
    assert run("case-a", str(docx_v1(tmp_path)), "--date", "2026-11-15") == 0
    assert run("case-a", str(docx_v2(tmp_path)), "--date", "2026-11-15") == 0

    assert extracted_text_paths(round_two)[:2] == [
        "extracted/working-doc-2026-11-15-2.md",
        "extracted/working-doc-2026-11-15-2.changes.md",
    ]


def test_hidden_containers_ranges_outside_paragraphs_and_footnotes_keep_their_text(tmp_path: Path) -> None:
    mc = 'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"'
    math = 'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
    body = (
        '<w:commentRangeStart w:id="5"/>'
        + p("Začátek komentáře")
        + "<w:tbl><w:tr><w:tc>"
        + p("buňka")
        + "</w:tc></w:tr></w:tbl>"
        + '<w:commentRangeEnd w:id="5"/>'
        + p("Za komentářem")
        + f'<w:p><w:r><mc:AlternateContent {mc}><mc:Choice Requires="wps"><w:t>VOLBA</w:t></mc:Choice>'
        + "<mc:Fallback><w:t>ZÁLOHA</w:t></mc:Fallback></mc:AlternateContent></w:r></w:p>"
        + '<w:p><w:moveTo w:id="1"><w:r><w:t>přesunuto</w:t></w:r></w:moveTo>'
        + '<w:moveFrom w:id="2"><w:r><w:t>odsud</w:t></w:r></w:moveFrom></w:p>'
        + "<w:p><w:dir><w:r><w:t>uvnitř dir</w:t></w:r></w:dir></w:p>"
        + f"<w:p><m:oMath {math}><m:r><m:t>x=1</m:t></m:r></m:oMath></w:p>"
        + '<w:p><w:r><w:t>Tvrzení</w:t></w:r><w:r><w:footnoteReference w:id="2"/></w:r></w:p>'
    )
    footnotes = (
        f'<?xml version="1.0" encoding="UTF-8"?><w:footnotes {NS}>'
        '<w:footnote w:type="separator" w:id="0"><w:p><w:r><w:t>---</w:t></w:r></w:p></w:footnote>'
        '<w:footnote w:id="2"><w:p><w:r><w:t>Zdroj tvrzení.</w:t></w:r></w:p></w:footnote></w:footnotes>'
    )
    path = build_docx(tmp_path / "doc.docx", body, comments=comments_xml([("5", "V", "Celé?", "000000C1")]))
    with zipfile.ZipFile(path, "a") as archive:
        archive.writestr("word/footnotes.xml", footnotes)

    doc = read_working_doc(path)
    markdown = render_markdown(doc, source_name="d", sha256="s", media_dir_rel="m")

    assert doc.comments[0].anchor == "Začátek komentáře buňka"
    assert "Za komentářem" in markdown
    assert "VOLBA" in markdown and "ZÁLOHA" not in markdown
    assert "{+přesunuto+}{-odsud-}" in markdown
    assert "uvnitř dir" in markdown
    assert "structure not rendered, read it in the .docx: x=1]" in markdown
    assert "Tvrzení[^2]" in markdown
    assert "[^2]: Zdroj tvrzení." in markdown and "---" not in markdown.split("## Footnotes")[1]


def test_a_utf16_part_and_a_corrupt_member_are_refused_cleanly(tmp_path: Path) -> None:
    utf16 = tmp_path / "utf16.docx"
    with zipfile.ZipFile(utf16, "w") as archive:
        archive.writestr("word/document.xml", document(p("x")).encode("utf-16"))
    with pytest.raises(WorkingDocError, match="not UTF-8"):
        read_working_doc(utf16)

    good = build_docx(tmp_path / "good.docx", p("Text"))
    data = bytearray(good.read_bytes())
    marker = data.find(b"word/document.xml") + len("word/document.xml")
    data[marker + 5] ^= 0xFF  # damage the compressed body of the first member
    corrupt = tmp_path / "corrupt.docx"
    corrupt.write_bytes(bytes(data))
    with pytest.raises(WorkingDocError):
        read_working_doc(corrupt)


def test_recheck_regressions_stay_fixed(tmp_path: Path, monkeypatch) -> None:
    body = (
        p("Viz [image: obrazek.png] v textu")
        + '<w:tbl><w:commentRangeStart w:id="7"/><w:tr><w:tc>'
        + p("buňka")
        + '</w:tc></w:tr><w:commentRangeEnd w:id="7"/></w:tbl>'
        + p("Konec")
    )
    doc = read_working_doc(build_docx(tmp_path / "a.docx", body, comments=comments_xml([("7", "V", "?", "000000D1")])))
    markdown = render_markdown(doc, source_name="a", sha256="s", media_dir_rel="m")
    assert "Viz [image: obrazek.png] v textu" in markdown
    assert doc.comments[0].anchor == "buňka"

    bomless = tmp_path / "utf16le.docx"
    with zipfile.ZipFile(bomless, "w") as archive:
        archive.writestr(
            "word/document.xml", document(p("x")).replace('encoding="UTF-8"', 'encoding="UTF-16"').encode("utf-16-le")
        )
    with pytest.raises(WorkingDocError, match="UTF-16"):
        read_working_doc(bomless)

    _root, _round_one, round_two = make_case(tmp_path, monkeypatch)
    (round_two / "work" / import_working_doc.LOCK_NAME).write_text("9" * 40 + "\n", encoding="ascii")
    assert run("case-a", str(docx_v1(tmp_path))) == 1  # an absurd PID is not proof the owner is gone


def test_codex_round_importer_boundaries(tmp_path: Path, monkeypatch) -> None:
    root, round_one, round_two = make_case(tmp_path, monkeypatch)
    legacy = round_one / "inputs" / "BP-Student.docx"
    legacy.write_bytes(docx_v1(tmp_path).read_bytes())
    unrecorded_media = round_two / "extracted" / "working-doc-legacy_media"
    unrecorded_media.mkdir(parents=True)
    (unrecorded_media / "only-copy.png").write_bytes(b"keep")

    assert run("case-a", str(docx_v2(tmp_path)), "--previous", f"rounds/{round_one.name}/inputs/BP-Student.docx") == 0
    assert run("case-a", str(docx_v2(tmp_path))) == 0  # a retry keeps the one-time legacy baseline
    report = next((round_two / "extracted").glob("*.changes.md")).read_text(encoding="utf-8")
    assert f"rounds/{round_one.name}/inputs/BP-Student.docx" in report
    assert (unrecorded_media / "only-copy.png").is_file()  # nothing recorded owns it, so it stays

    other_case = root / "cases" / "case-b" / "rounds" / "r" / "inputs"
    other_case.mkdir(parents=True)
    (other_case / "theirs.docx").write_bytes(docx_v1(tmp_path).read_bytes())
    (round_one / "inputs" / "link.docx").symlink_to(other_case / "theirs.docx")
    assert run("case-a", str(docx_v1(tmp_path)), "--previous", f"rounds/{round_one.name}/inputs/link.docx") == 1


def test_an_extracted_dir_redirected_inside_the_case_is_refused(tmp_path: Path, monkeypatch) -> None:
    _root, _round_one, round_two = make_case(tmp_path, monkeypatch)
    extracted = round_two / "extracted"
    extracted.rmdir()
    extracted.symlink_to(round_two / "work", target_is_directory=True)

    assert run("case-a", str(docx_v1(tmp_path))) == 1
    assert not any(path.name.startswith("working-doc") for path in (round_two / "work").iterdir())


def test_codex_round_parser_cases(tmp_path: Path) -> None:
    math = 'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
    fraction = (
        f"<w:p><m:oMath {math}><m:f><m:num><m:r><m:t>1</m:t></m:r></m:num>"
        "<m:den><m:r><m:t>2</m:t></m:r></m:den></m:f></m:oMath></w:p>"
    )
    integer = f"<w:p><m:oMath {math}><m:r><m:t>12</m:t></m:r></m:oMath></w:p>"
    merged = (
        "<w:tbl><w:tr><w:tc>"
        + p("ID")
        + "</w:tc><w:tc>"
        + p("Initial")
        + "</w:tc><w:tc>"
        + p("Final")
        + "</w:tc></w:tr>"
        '<w:tr><w:tc><w:tcPr><w:gridSpan w:val="2"/></w:tcPr>' + p("A") + "</w:tc><w:tc>" + p("0.9") + "</w:tc></w:tr>"
        '<w:tr><w:trPr><w:del w:id="3" w:author="s"/></w:trPr><w:tc>' + p("old") + "</w:tc></w:tr></w:tbl>"
    )
    first = read_working_doc(build_docx(tmp_path / "a.docx", p("Oddíl", "Heading2") + fraction + merged))
    second = read_working_doc(build_docx(tmp_path / "b.docx", p("Oddíl", "Heading2") + integer + merged))
    markdown = render_markdown(first, source_name="a", sha256="s", media_dir_rel="m")

    assert "| A |  | 0.9 |" in markdown
    assert "{-deleted row-} old" in markdown
    assert "1 changed" in compare_markdown(first, second, previous_ref="a", current_ref="b")

    open_comment = comments_xml([("0", "V", "Doplňte", "000000E1")])
    with_note = build_docx(
        tmp_path / "c.docx", p("Text"), comments=open_comment, extended=comments_extended([("000000E1", "")])
    )
    resolved = build_docx(
        tmp_path / "d.docx",
        p("Text"),
        comments=open_comment,
        extended=comments_extended([("000000E1", "")]).replace('w15:done="0"', 'w15:done="1"'),
    )
    report = compare_markdown(
        read_working_doc(with_note), read_working_doc(resolved), previous_ref="c", current_ref="d"
    )
    assert "- resolved: **V**: Doplňte" in report

    footnotes = (
        f'<?xml version="1.0" encoding="UTF-8"?><w:footnotes {NS}>'
        '<w:footnote w:id="2"><w:p><w:r><w:t>Zdroj A</w:t></w:r></w:p></w:footnote></w:footnotes>'
    )
    docs = []
    for name, note in (("e.docx", footnotes), ("f.docx", footnotes.replace("Zdroj A", "Zdroj B"))):
        path = build_docx(tmp_path / name, p("Tvrzení"))
        with zipfile.ZipFile(path, "a") as archive:
            archive.writestr("word/footnotes.xml", note)
        docs.append(read_working_doc(path))
    assert "(footnotes)" in compare_markdown(docs[0], docs[1], previous_ref="e", current_ref="f")


def test_renumbered_footnotes_with_the_same_text_are_not_a_change(tmp_path: Path) -> None:
    docs = []
    for name, note_id in (("g.docx", "2"), ("h.docx", "7")):
        path = build_docx(tmp_path / name, p("Tvrzení"))
        with zipfile.ZipFile(path, "a") as archive:
            archive.writestr(
                "word/footnotes.xml",
                f'<?xml version="1.0" encoding="UTF-8"?><w:footnotes {NS}>'
                f'<w:footnote w:id="{note_id}"><w:p><w:r><w:t>Zdroj A</w:t></w:r></w:p></w:footnote></w:footnotes>',
            )
        docs.append(read_working_doc(path))
    assert "0 changed" in compare_markdown(docs[0], docs[1], previous_ref="g", current_ref="h")
