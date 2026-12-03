"""Working-document docx extraction and comparison, on synthetic docx files built in the test."""

from __future__ import annotations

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

RELS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rImg" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image1.png"/>
  <Relationship Id="rLink" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="https://example.org/paper" TargetMode="External"/>
</Relationships>"""


def p(text: str, style: str = "", num_level: int | None = None) -> str:
    ppr = ""
    if style or num_level is not None:
        inner = f'<w:pStyle w:val="{style}"/>' if style else ""
        if num_level is not None:
            inner += f'<w:numPr><w:ilvl w:val="{num_level}"/><w:numId w:val="1"/></w:numPr>'
        ppr = f"<w:pPr>{inner}</w:pPr>"
    return f"<w:p>{ppr}<w:r><w:t xml:space=\"preserve\">{text}</w:t></w:r></w:p>"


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
    assert "![image1.png](doc_media/image1.png)" in markdown
    reply = next(comment for comment in doc.comments if comment.comment_id == "1")
    assert reply.parent_id == "0"
    root = next(comment for comment in doc.comments if comment.comment_id == "0")
    assert root.anchor == "Cílem je pomoci uživatelům."
    assert '- **Vedoucí**, 2026-11-01T10:00:00Z: Upřesněte cíl.' in markdown
    assert '  - **Student**, 2026-11-01T10:00:00Z: Doplním.' in markdown

    written = extract_media(path, doc, tmp_path / "media")
    assert [item.read_bytes() for item in written] == [b"PNG1"]


def test_a_doctype_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "evil.docx"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "word/document.xml",
            '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><w:document '
            + NS
            + "><w:body/></w:document>",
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
    return build_docx(tmp_path / "BP (Student) (1).docx", sample_body(), comments=comments, extended=extended, image=b"PNG1")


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
    assert (round_one / "extracted/working-doc-2026-11-01_media/image1.png").read_bytes() == b"PNG1"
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
    assert "Another import-working-doc" in capsys.readouterr().err
    assert not any((round_two / "inputs").iterdir())


def test_a_broken_docx_writes_nothing(tmp_path: Path, monkeypatch) -> None:
    _root, _round_one, round_two = make_case(tmp_path, monkeypatch)
    broken = tmp_path / "broken.docx"
    broken.write_text("not a zip", encoding="utf-8")

    assert run("case-a", str(broken)) == 1
    assert not any((round_two / "inputs").iterdir())
    assert not any((round_two / "extracted").iterdir())
    assert not any(path.name.startswith(".tmp-") for path in (round_two / "work").iterdir())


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
