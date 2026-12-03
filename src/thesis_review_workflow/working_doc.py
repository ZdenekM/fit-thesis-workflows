"""Structural reading of a student's working document exported as `.docx`.

A supervisor typically keeps the student's working document as a shared Google Doc and
downloads it as `.docx`, because that export keeps the images and the comment threads. This
module turns such a file into a Markdown extract and compares two extracts structurally.

It parses the OOXML parts with the standard library only (`zipfile`, `xml.etree`), so it runs
the same way on a Windows operator checkout. It reads structure, never meaning: headings come
from paragraph styles, comments from `word/comments.xml`, reply threads from
`word/commentsExtended.xml`, images from the drawing relationships. Interpreting the text is
the reviewing agent's job.
"""

from __future__ import annotations

import difflib
import hashlib
import re
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
W14 = "http://schemas.microsoft.com/office/word/2010/wordml"
W15 = "http://schemas.microsoft.com/office/word/2012/wordml"
PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
DC = "http://purl.org/dc/elements/1.1/"
DCTERMS = "http://purl.org/dc/terms/"

DOCUMENT_PART = "word/document.xml"
MAX_MEMBERS = 4000
MAX_TOTAL_UNCOMPRESSED_BYTES = 300 * 1024 * 1024
MAX_XML_PART_BYTES = 64 * 1024 * 1024
MAX_DIFF_LINES_PER_SECTION = 80
MAX_DIFF_LINES_TOTAL = 800
MAX_ANCHOR_CHARS = 400
# Image references travel through the text between two private-use characters, which the reader
# strips from the document's own text, so a student's literal "[image: x]" stays their words.
IMAGE_OPEN = "\ue000"
IMAGE_CLOSE = "\ue001"
IMAGE_MARK_RE = re.compile(f"{IMAGE_OPEN}([^{IMAGE_CLOSE}]*){IMAGE_CLOSE}")
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".webp", ".svg", ".emf", ".wmf"}
ZIP_READ_ERRORS = (zipfile.BadZipFile, zlib.error, RuntimeError, OSError, EOFError, NotImplementedError)
# Elements that carry no document text of their own; everything else is searched for text, so
# an unfamiliar wrapper (w:dir, w:bdo, a future container) cannot silently drop a paragraph.
NON_TEXT_TAGS = {
    "rPr",
    "pPr",
    "instrText",
    "fldChar",
    "proofErr",
    "bookmarkStart",
    "bookmarkEnd",
    "commentReference",
    "lastRenderedPageBreak",
    "permStart",
    "permEnd",
}

HEADING_STYLE_NAME_RE = re.compile(r"^heading\s*([1-9])$", re.IGNORECASE)
HEADING_STYLE_ID_RE = re.compile(r"^heading([1-9])$", re.IGNORECASE)
FORBIDDEN_XML_RE = re.compile(rb"<!\s*(DOCTYPE|ENTITY)", re.IGNORECASE)


class WorkingDocError(ValueError):
    """The file is not a docx this module will read."""


def _w(tag: str) -> str:
    return f"{{{W}}}{tag}"


@dataclass(frozen=True)
class Block:
    """One body element in document order."""

    kind: str  # "heading", "paragraph", "list", "table"
    text: str
    level: int = 0


@dataclass(frozen=True)
class Comment:
    comment_id: str
    author: str
    date: str
    anchor: str
    text: str
    parent_id: str = ""
    done: bool = False


@dataclass(frozen=True)
class MediaItem:
    part_name: str  # e.g. word/media/image1.png
    sha256: str
    size_bytes: int
    file_name: str  # image-NN<suffix>: never derived from the archive's own member name


@dataclass
class WorkingDoc:
    blocks: list[Block] = field(default_factory=list)
    comments: list[Comment] = field(default_factory=list)
    media: list[MediaItem] = field(default_factory=list)
    footnotes: list[tuple[str, str]] = field(default_factory=list)
    title: str = ""
    modified: str = ""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class _Package:
    """Bounded, read-only access to the parts of one docx."""

    def __init__(self, path: Path) -> None:
        try:
            self._zip = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, OSError) as exc:
            raise WorkingDocError(f"not a readable .docx (zip) file: {path.name}: {exc}") from exc
        infos = self._zip.infolist()
        if len(infos) > MAX_MEMBERS:
            raise WorkingDocError(f"too many parts in {path.name}: {len(infos)} > {MAX_MEMBERS}")
        total = sum(info.file_size for info in infos)
        if total > MAX_TOTAL_UNCOMPRESSED_BYTES:
            raise WorkingDocError(
                f"{path.name} unpacks to {total} bytes, more than the {MAX_TOTAL_UNCOMPRESSED_BYTES} byte bound"
            )
        self._sizes = {info.filename: info.file_size for info in infos}
        if DOCUMENT_PART not in self._sizes:
            raise WorkingDocError(f"{path.name} has no {DOCUMENT_PART}; it is not a Word document")

    def close(self) -> None:
        self._zip.close()

    def has(self, name: str) -> bool:
        return name in self._sizes

    def read(self, name: str) -> bytes:
        try:
            return self._zip.read(name)
        except ZIP_READ_ERRORS as exc:
            raise WorkingDocError(f"part {name} cannot be read: {exc}") from exc

    def xml(self, name: str) -> ElementTree.Element | None:
        if name not in self._sizes:
            return None
        if self._sizes[name] > MAX_XML_PART_BYTES:
            raise WorkingDocError(f"part {name} is larger than {MAX_XML_PART_BYTES} bytes")
        data = self.read(name)
        try:
            # Every docx producer writes UTF-8; another encoding would also hide a DOCTYPE from
            # the byte check below.
            data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise WorkingDocError(f"part {name} is not UTF-8; refusing to parse it") from exc
        if b"\x00" in data or FORBIDDEN_XML_RE.search(data):
            raise WorkingDocError(f"part {name} declares a DOCTYPE or ENTITY, or is UTF-16; refusing to parse it")
        try:
            return ElementTree.fromstring(data)
        except ElementTree.ParseError as exc:
            raise WorkingDocError(f"part {name} is not well-formed XML: {exc}") from exc


def _relationships(package: _Package, part: str) -> dict[str, tuple[str, str]]:
    """Map relationship id -> (resolved target, target mode) for one part."""

    folder = PurePosixPath(part).parent
    rels_name = (folder / "_rels" / f"{PurePosixPath(part).name}.rels").as_posix()
    root = package.xml(rels_name)
    result: dict[str, tuple[str, str]] = {}
    if root is None:
        return result
    for rel in root.findall(f"{{{PKG_REL}}}Relationship"):
        rel_id = rel.get("Id", "")
        target = rel.get("Target", "")
        mode = rel.get("TargetMode", "")
        if mode != "External":
            target = _resolve_part(folder, target)
        result[rel_id] = (target, mode)
    return result


def _resolve_part(folder: PurePosixPath, target: str) -> str:
    parts: list[str] = [] if target.startswith("/") else list(folder.parts)
    for piece in target.lstrip("/").split("/"):
        if piece in ("", "."):
            continue
        if piece == "..":
            if parts:
                parts.pop()
            continue
        parts.append(piece)
    return "/".join(parts)


def _heading_levels(package: _Package) -> dict[str, int]:
    """Style id -> heading level (1-9), and title styles -> 1, from `word/styles.xml`."""

    levels: dict[str, int] = {}
    root = package.xml("word/styles.xml")
    if root is None:
        return levels
    for style in root.findall(_w("style")):
        if style.get(_w("type")) != "paragraph":
            continue
        style_id = style.get(_w("styleId"), "")
        name_el = style.find(_w("name"))
        name = name_el.get(_w("val"), "") if name_el is not None else ""
        match = HEADING_STYLE_NAME_RE.match(name.strip()) or HEADING_STYLE_ID_RE.match(style_id)
        if match:
            levels[style_id] = int(match.group(1))
        elif name.strip().casefold() == "title" or style_id.casefold() == "title":
            levels[style_id] = 1
        else:
            outline = style.find(f"{_w('pPr')}/{_w('outlineLvl')}")
            if outline is not None and (outline.get(_w("val")) or "").isdigit():
                level = int(outline.get(_w("val"), "0")) + 1
                if 1 <= level <= 9:
                    levels[style_id] = level
    return levels


class _BodyReader:
    def __init__(self, package: _Package) -> None:
        self.package = package
        self.rels = _relationships(package, DOCUMENT_PART)
        self.heading_levels = _heading_levels(package)
        self.open_anchors: dict[str, list[str]] = {}
        self.anchors: dict[str, str] = {}
        self.media_refs: list[str] = []

    # -- inline content -------------------------------------------------------------------

    def _note_text(self, text: str) -> None:
        for buffer in self.open_anchors.values():
            buffer.append(text)

    def _image_ref(self, drawing: ElementTree.Element) -> str:
        refs: list[str] = []
        for blip in drawing.iter(f"{{{A}}}blip"):
            rel_id = blip.get(f"{{{R}}}embed") or blip.get(f"{{{R}}}link") or ""
            target, _mode = self.rels.get(rel_id, ("", ""))
            if target:
                refs.append(target)
                if target not in self.media_refs:
                    self.media_refs.append(target)
        return "".join(f"{IMAGE_OPEN}{target}{IMAGE_CLOSE}" for target in refs)

    def _range_marker(self, element: ElementTree.Element) -> bool:
        tag = element.tag
        if tag == _w("commentRangeStart"):
            self.open_anchors.setdefault(element.get(_w("id"), ""), [])
            return True
        if tag == _w("commentRangeEnd"):
            comment_id = element.get(_w("id"), "")
            buffer = self.open_anchors.pop(comment_id, None)
            if buffer is not None:
                self.anchors[comment_id] = _anchor_text(buffer)
            return True
        return False

    def _runs(self, element: ElementTree.Element) -> str:
        out: list[str] = []
        for child in element:
            tag = child.tag
            local = tag.rsplit("}", 1)[-1]
            if self._range_marker(child) or (tag.startswith(f"{{{W}}}") and local in NON_TEXT_TAGS):
                continue
            if tag == _w("r"):
                piece = self._run(child)
                if piece:
                    out.append(piece)
                    self._note_text(piece)
            elif tag == _w("hyperlink"):
                inner = self._runs(child)
                rel_id = child.get(f"{{{R}}}id", "")
                target, mode = self.rels.get(rel_id, ("", ""))
                if inner and mode == "External" and target and target != inner:
                    out.append(f"[{inner}]({target})")
                else:
                    out.append(inner)
            elif tag in (_w("ins"), _w("moveTo")):
                inner = self._runs(child)
                if inner:
                    out.append(f"{{+{inner}+}}")
            elif tag in (_w("del"), _w("moveFrom")):
                inner = self._runs(child)
                if inner:
                    out.append(f"{{-{inner}-}}")
            elif tag in (f"{{{M}}}oMath", f"{{{M}}}oMathPara"):
                # The text nodes alone lose the structure (a fraction 1/2 reads "12"), so the
                # placeholder carries a digest of the whole equation: a changed structure is a change.
                formula = "".join(node.text or "" for node in child.iter(f"{{{M}}}t"))
                identity = hashlib.sha256(ElementTree.tostring(child)).hexdigest()[:10]
                out.append(f"[equation {identity}, structure not rendered, read it in the .docx: {formula}]")
                self._note_text(formula)
            elif tag == f"{{{MC}}}AlternateContent":
                chosen = _alternate(child)
                if chosen is not None:
                    out.append(self._runs(chosen))
            else:
                out.append(self._runs(child))
        return "".join(out)

    def _run(self, run: ElementTree.Element) -> str:
        out: list[str] = []
        for child in run:
            tag = child.tag
            if tag in (_w("t"), _w("delText")):
                out.append((child.text or "").replace(IMAGE_OPEN, "").replace(IMAGE_CLOSE, ""))
            elif tag == _w("tab"):
                out.append("\t")
            elif tag in (_w("br"), _w("cr")):
                out.append("\n")
            elif tag == _w("footnoteReference"):
                out.append(f"[^{child.get(_w('id'), '')}]")
            elif tag == f"{{{MC}}}AlternateContent":
                chosen = _alternate(child)
                if chosen is not None:
                    out.append(self._run(chosen))
            elif tag == _w("drawing") or tag.endswith("}pict"):
                out.append(self._image_ref(child))
                boxed = _paragraphs_text(child)
                if boxed:
                    out.append(f" [text box: {_squash(boxed)}]")
        return "".join(out)

    # -- block content --------------------------------------------------------------------

    def paragraph(self, paragraph: ElementTree.Element) -> Block | None:
        text = self._runs(paragraph).strip()
        self._note_text(" ")  # a comment range spanning paragraphs keeps them apart
        p_pr = paragraph.find(_w("pPr"))
        style_id = ""
        list_level = -1
        if p_pr is not None:
            style = p_pr.find(_w("pStyle"))
            style_id = style.get(_w("val"), "") if style is not None else ""
            num = p_pr.find(_w("numPr"))
            if num is not None:
                ilvl = num.find(_w("ilvl"))
                raw = ilvl.get(_w("val"), "0") if ilvl is not None else "0"
                list_level = int(raw) if raw.isdigit() else 0
        if not text:
            return None
        level = self.heading_levels.get(style_id, 0)
        if level:
            return Block("heading", _squash(text), level)
        if list_level >= 0:
            return Block("list", text, list_level)
        return Block("paragraph", text)

    def table(self, table: ElementTree.Element) -> Block | None:
        rows: list[list[str]] = []
        for row in table:
            if self._range_marker(row) or row.tag != _w("tr"):
                continue
            cells: list[str] = []
            for cell in row:
                if self._range_marker(cell) or cell.tag != _w("tc"):
                    continue
                parts = [block.text for block in self.blocks(cell) if block.text]
                cells.append(_squash(" / ".join(parts)).replace("|", "\\|"))
                # A merged cell spans grid columns; pad them so later values stay under their header.
                span = cell.find(f"{_w('tcPr')}/{_w('gridSpan')}")
                raw = span.get(_w("val"), "1") if span is not None else "1"
                cells.extend([""] * (int(raw) - 1 if raw.isdigit() and int(raw) > 1 else 0))
            revision = _row_revision(row)
            if revision and cells:
                cells[0] = f"{revision}{cells[0]}"
            if any(cells):
                rows.append(cells)
        if not rows:
            return None
        width = max(len(row) for row in rows)
        lines = []
        for index, row in enumerate(rows):
            padded = row + [""] * (width - len(row))
            lines.append("| " + " | ".join(padded) + " |")
            if index == 0:
                lines.append("|" + " --- |" * width)
        return Block("table", "\n".join(lines))

    def blocks(self, container: ElementTree.Element) -> list[Block]:
        out: list[Block] = []
        for child in container:
            tag = child.tag
            if tag == _w("p"):
                block = self.paragraph(child)
            elif tag == _w("tbl"):
                block = self.table(child)
            elif self._range_marker(child):
                continue
            elif tag in (_w("sdt"), _w("sdtContent"), _w("customXml")):
                out.extend(self.blocks(child))
                continue
            elif tag == f"{{{MC}}}AlternateContent":
                chosen = _alternate(child)
                if chosen is not None:
                    out.extend(self.blocks(chosen))
                continue
            else:
                continue
            if block is not None:
                out.append(block)
        return out


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _row_revision(row: ElementTree.Element) -> str:
    """A marker for a row the document tracks as deleted or inserted."""

    properties = row.find(_w("trPr"))
    if properties is None:
        return ""
    if properties.find(_w("del")) is not None:
        return "{-deleted row-} "
    if properties.find(_w("ins")) is not None:
        return "{+inserted row+} "
    return ""


def _anchor_text(buffer: list[str]) -> str:
    text = _squash("".join(buffer))
    return text if len(text) <= MAX_ANCHOR_CHARS else text[: MAX_ANCHOR_CHARS - 1].rstrip() + "…"


def _alternate(element: ElementTree.Element) -> ElementTree.Element | None:
    """The one branch of `mc:AlternateContent` to read: the first Choice, else the Fallback.

    Reading both would print a text box twice, once per rendering of it.
    """

    choice = element.find(f"{{{MC}}}Choice")
    return choice if choice is not None else element.find(f"{{{MC}}}Fallback")


def _paragraphs_text(element: ElementTree.Element) -> str:
    """Plain text of every paragraph below `element`; deleted text is marked, not merged."""

    paragraphs = []
    for paragraph in element.iter(_w("p")):
        texts = []
        for node in paragraph.iter():
            if node.tag == _w("t"):
                texts.append(node.text or "")
            elif node.tag == _w("delText") and node.text:
                texts.append(f"{{-{node.text}-}}")
        joined = _squash("".join(texts))
        if joined:
            paragraphs.append(joined)
    return "\n".join(paragraphs)


def _comments(package: _Package, anchors: dict[str, str]) -> list[Comment]:
    root = package.xml("word/comments.xml")
    if root is None:
        return []
    para_owner: dict[str, str] = {}
    raw: list[tuple[str, str, str, str]] = []
    for comment in root.findall(_w("comment")):
        comment_id = comment.get(_w("id"), "")
        for paragraph in comment.iter(_w("p")):
            para_id = paragraph.get(f"{{{W14}}}paraId")
            if para_id:
                para_owner[para_id] = comment_id
        raw.append((comment_id, comment.get(_w("author"), ""), comment.get(_w("date"), ""), _paragraphs_text(comment)))
    parents: dict[str, str] = {}
    done: dict[str, bool] = {}
    extended = package.xml("word/commentsExtended.xml")
    if extended is not None:
        for entry in extended.iter(f"{{{W15}}}commentEx"):
            owner = para_owner.get(entry.get(f"{{{W15}}}paraId", ""))
            if not owner:
                continue
            parent = para_owner.get(entry.get(f"{{{W15}}}paraIdParent", ""), "")
            if parent and parent != owner:
                parents[owner] = parent
            done[owner] = entry.get(f"{{{W15}}}done", "0") in ("1", "true")
    return [
        Comment(
            comment_id=comment_id,
            author=author,
            date=date,
            anchor=anchors.get(comment_id, ""),
            text=text,
            parent_id=parents.get(comment_id, ""),
            done=done.get(comment_id, False),
        )
        for comment_id, author, date, text in raw
    ]


def _core_properties(package: _Package) -> tuple[str, str]:
    root = package.xml("docProps/core.xml")
    if root is None:
        return "", ""
    title = root.find(f"{{{DC}}}title")
    modified = root.find(f"{{{DCTERMS}}}modified")
    return (
        _squash(title.text or "") if title is not None else "",
        _squash(modified.text or "") if modified is not None else "",
    )


def read_working_doc(path: Path) -> WorkingDoc:
    """Parse one docx. Raises WorkingDocError for anything it will not read."""

    package = _Package(path)
    try:
        document = package.xml(DOCUMENT_PART)
        body = document.find(_w("body")) if document is not None else None
        if body is None:
            raise WorkingDocError(f"{path.name}: {DOCUMENT_PART} has no body")
        reader = _BodyReader(package)
        blocks = reader.blocks(body)
        for comment_id, buffer in reader.open_anchors.items():
            reader.anchors.setdefault(comment_id, _anchor_text(buffer))
        comments = _comments(package, reader.anchors)
        media: list[MediaItem] = []
        names: dict[str, str] = {}
        for part_name in reader.media_refs:
            if not package.has(part_name):
                continue
            data = package.read(part_name)
            suffix = PurePosixPath(part_name).suffix.lower()
            file_name = f"image-{len(media) + 1:02d}{suffix if suffix in IMAGE_SUFFIXES else '.bin'}"
            names[part_name] = file_name
            media.append(MediaItem(part_name, sha256_bytes(data), len(data), file_name))
        blocks = [
            Block(
                block.kind,
                IMAGE_MARK_RE.sub(
                    lambda match: f"{IMAGE_OPEN}{names.get(match.group(1), '')}{IMAGE_CLOSE}", block.text
                ),
                block.level,
            )
            for block in blocks
        ]
        footnotes = _footnotes(package)
        title, modified = _core_properties(package)
        return WorkingDoc(
            blocks=blocks, comments=comments, media=media, footnotes=footnotes, title=title, modified=modified
        )
    finally:
        package.close()


def extract_media(path: Path, doc: WorkingDoc, destination: Path) -> list[Path]:
    """Copy the referenced images out of the docx into `destination`, under their own names."""

    written: list[Path] = []
    if not doc.media:
        return written
    destination.mkdir(parents=True, exist_ok=True)
    resolved = destination.resolve()
    try:
        with zipfile.ZipFile(path) as archive:
            for item in doc.media:
                target = destination / item.file_name
                if target.resolve().parent != resolved:
                    raise WorkingDocError(f"image name {item.file_name!r} would leave {destination}")
                target.write_bytes(archive.read(item.part_name))
                written.append(target)
    except ZIP_READ_ERRORS as exc:
        raise WorkingDocError(f"images of {path.name} cannot be read: {exc}") from exc
    return written


def _footnotes(package: _Package) -> list[tuple[str, str]]:
    root = package.xml("word/footnotes.xml")
    if root is None:
        return []
    notes: list[tuple[str, str]] = []
    for note in root.findall(_w("footnote")):
        if note.get(_w("type")) in ("separator", "continuationSeparator", "continuationNotice"):
            continue
        text = _squash(_paragraphs_text(note))
        if text:
            notes.append((note.get(_w("id"), ""), text))
    return notes


# -- rendering --------------------------------------------------------------------------------


def _image_markdown(name: str, media_prefix: str) -> str:
    return f"![{name}]({media_prefix}/{name})" if name else "[image missing from the package]"


def _block_markdown(block: Block, media_prefix: str) -> str:
    text = block.text
    if media_prefix:
        text = IMAGE_MARK_RE.sub(lambda m: _image_markdown(m.group(1), media_prefix), text)
    if block.kind == "heading":
        return "#" * min(block.level + 1, 6) + " " + text
    if block.kind == "list":
        return "  " * block.level + "- " + text.replace("\n", " ")
    return text


def comment_lines(comments: list[Comment]) -> list[str]:
    by_parent: dict[str, list[Comment]] = {}
    for comment in comments:
        by_parent.setdefault(comment.parent_id, []).append(comment)
    known = {comment.comment_id for comment in comments}
    lines: list[str] = []

    def emit(comment: Comment, depth: int) -> None:
        indent = "  " * depth
        state = " (resolved)" if comment.done else ""
        lines.append(
            f"{indent}- **{comment.author or '?'}**, {comment.date or 'no date'}{state}: {_squash(comment.text)}"
        )
        if comment.anchor and depth == 0:
            lines.append(f'{indent}  - on text: "{comment.anchor}"')
        for reply in by_parent.get(comment.comment_id, []):
            emit(reply, depth + 1)

    for comment in comments:
        if not comment.parent_id or comment.parent_id not in known:
            emit(comment, 0)
    return lines


def render_markdown(doc: WorkingDoc, *, source_name: str, sha256: str, media_dir_rel: str) -> str:
    lines = [
        "# Working document (extract)",
        "",
        f"- source: `{source_name}`",
        f"- sha256: `{sha256}`",
    ]
    if doc.title:
        lines.append(f"- title in metadata: {doc.title}")
    if doc.modified:
        lines.append(f"- modified (docx metadata): {doc.modified}")
    lines.append(f"- comments: {len(doc.comments)}, images: {len(doc.media)}")
    lines += [
        "",
        "Headings sit one level lower than in the document. This is a mechanical extract, not an assessment.",
        "",
        "## Text",
        "",
    ]
    for block in doc.blocks:
        lines.append(_block_markdown(block, media_dir_rel))
        lines.append("")
    lines += ["## Comments", ""]
    lines += comment_lines(doc.comments) or ["(none)"]
    lines.append("")
    if doc.footnotes:
        lines += ["## Footnotes", ""]
        lines += [f"[^{note_id}]: {text}" for note_id, text in doc.footnotes]
        lines.append("")
    return "\n".join(lines)


# -- comparison -------------------------------------------------------------------------------


def sections(doc: WorkingDoc) -> dict[str, list[str]]:
    """Heading path -> the Markdown lines under it, in document order.

    Image placeholders are keyed by content, not by part name: a Google Docs export renumbers
    `word/media/imageN` on every download, so the same picture would otherwise show as a change.
    """

    by_name = {item.file_name: item.sha256[:12] for item in doc.media}

    def stable(line: str) -> str:
        return IMAGE_MARK_RE.sub(lambda match: f"[image sha256:{by_name.get(match.group(1), 'missing')}]", line)

    result: dict[str, list[str]] = {}
    stack: list[tuple[int, str]] = []
    seen: dict[str, int] = {}
    key = "(before the first heading)"
    result[key] = []
    for block in doc.blocks:
        if block.kind == "heading":
            while stack and stack[-1][0] >= block.level:
                stack.pop()
            stack.append((block.level, block.text))
            base = " > ".join(title for _level, title in stack)
            seen[base] = seen.get(base, 0) + 1
            key = base if seen[base] == 1 else f"{base} [{seen[base]}]"
            result[key] = []
            continue
        result[key].extend(stable(line) for line in _block_markdown(block, "").splitlines())
    if not result["(before the first heading)"]:
        del result["(before the first heading)"]
    if doc.footnotes:
        # By text, not by id: an export renumbers footnotes, so one inserted note would otherwise
        # make every later one look changed.
        result["(footnotes)"] = [text for _note_id, text in doc.footnotes]
    return result


def _comment_key(comment: Comment) -> tuple[str, str, str]:
    """Identity of a comment across two exports.

    Not the anchor: when the student rewrites the commented sentence, the comment stays the
    same comment. Not the id: ids are renumbered per export.
    """

    return (comment.author, comment.date, _squash(comment.text))


def compare_markdown(previous: WorkingDoc, current: WorkingDoc, *, previous_ref: str, current_ref: str) -> str:
    before = sections(previous)
    after = sections(current)
    added = [key for key in after if key not in before]
    removed = [key for key in before if key not in after]
    changed = [key for key in after if key in before and after[key] != before[key]]
    lines = [
        "# Working document changes",
        "",
        f"- previous version: `{previous_ref}`",
        f"- current version: `{current_ref}`",
        f"- sections: {len(added)} added, {len(removed)} removed, {len(changed)} changed",
        "",
        "A structural comparison by heading path; what the changes mean is for the reviewing agent",
        "to read in the text.",
        "",
        "## Added sections",
        "",
    ]
    lines += [f"- {key} ({len(after[key])} lines)" for key in added] or ["(none)"]
    lines += ["", "## Removed sections", ""]
    lines += [f"- {key}" for key in removed] or ["(none)"]
    lines += ["", "## Changed sections", ""]
    budget = MAX_DIFF_LINES_TOTAL
    if not changed:
        lines.append("(none)")
    for key in changed:
        diff = list(difflib.unified_diff(before[key], after[key], lineterm="", n=1))[2:]
        lines += [f"### {key}", "", "```diff"]
        shown = diff[: min(MAX_DIFF_LINES_PER_SECTION, max(budget, 0))]
        lines += shown
        if len(shown) < len(diff):
            lines.append(f"... truncated, {len(diff) - len(shown)} more diff lines; the extract has the full text")
        budget -= len(shown)
        lines += ["```", ""]
    before_comments = {_comment_key(comment) for comment in previous.comments}
    after_comments = {_comment_key(comment) for comment in current.comments}
    new_comments = [comment for comment in current.comments if _comment_key(comment) not in before_comments]
    gone_comments = [comment for comment in previous.comments if _comment_key(comment) not in after_comments]
    lines += ["", "## New comments", ""]
    lines += [
        f"- **{c.author or '?'}**, {c.date or 'no date'}{' (reply)' if c.parent_id else ''}: {_squash(c.text)}"
        + (f' - on text "{c.anchor}"' if c.anchor else "")
        for c in new_comments
    ] or ["(none)"]
    lines += [
        "",
        "## Comments no longer present",
        "",
        "A comment also disappears from the export when someone resolves or deletes it.",
        "",
    ]
    lines += [f"- **{c.author or '?'}**: {_squash(c.text)}" for c in gone_comments] or ["(none)"]
    earlier_state = {_comment_key(comment): comment.done for comment in previous.comments}
    flipped = [
        comment
        for comment in current.comments
        if _comment_key(comment) in earlier_state and earlier_state[_comment_key(comment)] != comment.done
    ]
    lines += ["", "## Comments resolved or reopened", ""]
    lines += [
        f"- {'resolved' if c.done else 'reopened'}: **{c.author or '?'}**: {_squash(c.text)}" for c in flipped
    ] or ["(none)"]
    before_media = {item.sha256 for item in previous.media}
    after_media = {item.sha256 for item in current.media}
    lines += ["", "## Images", ""]
    lines.append(
        f"- added: {len(after_media - before_media)}, removed: {len(before_media - after_media)}, "
        f"unchanged: {len(after_media & before_media)}"
    )
    lines += [f"  - added: {item.file_name}" for item in current.media if item.sha256 not in before_media]
    lines.append("")
    return "\n".join(lines)
