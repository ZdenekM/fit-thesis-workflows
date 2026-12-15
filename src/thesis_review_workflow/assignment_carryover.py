"""Carry a case's assignment context into its next round.

The assignment belongs to the thesis, not to one round, yet every consumer reads it from the
round it works in: the readiness gates, the packets, the manifests and the hashes all open
`notes/assignment.md` and the formal artifact beside it. A follow-up round scaffolded from the
blank template therefore failed `check-round-ready` until someone copied the previous round's
file by hand, every round. `import-round` makes that copy instead, from the newest earlier
round whose assignment context has content, and records where it came from.

What is carried is what the source notes themselves point at, never a guess from file names
or prose: the record `scripts/promote-assignment` names on its `Assignment source record:`
line, and the round-relative paths the two formal sections give as a code span, a link target
or a bullet holding nothing but the path; with a carried PDF or extract go the extract and its
sidecar. A path the notes name that the source round does not hold is reported and stays
reserved, so no input of this import can silently answer it.

Carried inputs go through the same storage planner as the operator's inputs, so one content is
stored once whoever supplied it, a clash is refused the same way, and a source name the
planner normalizes is rewritten in the carried notes rather than left dangling.
"""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from thesis_review_workflow.assignment_promotion import private_root_errors
from thesis_review_workflow.cases import previous_round_ids
from thesis_review_workflow.cli.check_round_ready import is_placeholder, section_has_content
from thesis_review_workflow.input_provenance import InputRequest, sha256_file
from thesis_review_workflow.paths import is_safe_round_relative_path
from thesis_review_workflow.pdf_extracts import (
    PDF_EXTRACT_SIDECAR_SUFFIX,
    expected_pdf_extract_ref,
    load_pdf_extract_manifest,
)

ASSIGNMENT_NOTES_REL = "notes/assignment.md"
CARRIED_FROM_LABEL = "Assignment carried from:"
SOURCE_RECORD_LABEL = "Assignment source record:"
CARRIED_INPUT_ROLE = "carried_assignment"

FORMAL_SECTIONS = ("## Formal Assignment Artifacts", "## Formal Assignment Text Or Summary")
AUTHORED_SECTIONS = ("## Formal Assignment Text Or Summary", "## Private Assignment Notes For Student")
"""A source round must have content in one of these, which only an operator or promotion fills.

`## Formal Assignment Artifacts` alone does not qualify: it lists where the assignment is, not
what it says, and a round holding only that pointer has nothing to carry a reviewer can read.
"""

CARRIED_ROOTS = ("inputs/", "extracted/", "work/assignment_source/")
CODE_SPAN_RE = re.compile(r"`([^`]+)`")
LINK_TARGET_RE = re.compile(r"\]\(([^)\s]+)\)")
BULLET_PATH_RE = re.compile(r"^\s*[-*]\s+(\S+)\s*$")


class CarryoverError(Exception):
    """The earlier round's assignment context exists but cannot be carried safely."""


@dataclass(frozen=True)
class AssignmentCarryover:
    source_round_id: str
    source_round_dir: Path
    notes_text: str
    notes_sha256: str
    files: tuple[str, ...]
    """Round-relative paths to carry from the source round, notes excluded."""
    missing: tuple[str, ...]
    """Paths the source notes name that the source round does not hold."""

    @property
    def inputs(self) -> tuple[str, ...]:
        return tuple(rel for rel in self.files if rel.startswith("inputs/"))


def section_lines(lines: list[str], heading: str) -> list[str]:
    """The body of `heading`, ending at the next H2, as `check_round_ready` reads it."""

    body: list[str] = []
    inside = False
    for line in lines:
        if line == heading:
            inside = True
            continue
        if inside and line.startswith("## "):
            break
        if inside:
            body.append(line)
    return body


def named_paths(notes_text: str) -> list[str]:
    """Round-relative paths the notes point at, in order, without duplicates.

    Only structural positions count, so a path in running prose ("inputs/outputs") is not a
    reference. A Windows-style separator is read as `/`.
    """

    lines = notes_text.splitlines()
    candidates: list[str] = []
    for line in lines:
        if line.startswith(SOURCE_RECORD_LABEL):
            candidates.append(line[len(SOURCE_RECORD_LABEL) :].strip())
    for heading in FORMAL_SECTIONS:
        for line in section_lines(lines, heading):
            if is_placeholder(line.strip()):
                continue
            candidates.extend(CODE_SPAN_RE.findall(line))
            candidates.extend(LINK_TARGET_RE.findall(line))
            bullet = BULLET_PATH_RE.match(line)
            if bullet:
                candidates.append(bullet.group(1))
    normalized = (candidate.strip().replace("\\", "/") for candidate in candidates)
    return [
        path
        for path in dict.fromkeys(normalized)
        if path and is_safe_round_relative_path(path) and path.startswith(CARRIED_ROOTS)
    ]


def contained_file(round_dir: Path, rel: str) -> bool:
    path = round_dir / rel
    if not path.is_file():
        return False
    try:
        path.resolve().relative_to(round_dir.resolve())
    except ValueError:
        return False
    return True


def derived_extract_files(round_dir: Path, files: list[str]) -> list[str]:
    """The extract and sidecar beside every carried PDF or extract, when the source holds them."""

    derived: list[str] = []
    for rel in files:
        if rel.startswith("inputs/") and rel.casefold().endswith(".pdf"):
            derived.append(expected_pdf_extract_ref(rel))
    for rel in [*files, *derived]:
        if rel.startswith("extracted/") and rel.endswith(".txt"):
            derived.append(rel + PDF_EXTRACT_SIDECAR_SUFFIX)
    return [rel for rel in dict.fromkeys(derived) if rel not in files and contained_file(round_dir, rel)]


def source_round_errors(case_dir: Path, round_dir: Path) -> list[str]:
    """A source round must be a real directory of this case, not a link to another one."""

    expected_parent = case_dir.resolve() / "rounds"
    if round_dir.is_symlink() or round_dir.resolve().parent != expected_parent:
        return [
            f"round {round_dir.name} resolves to {round_dir.resolve()}, outside {expected_parent}; "
            "its assignment context is not carried"
        ]
    return []


def read_round_assignment(round_dir: Path) -> AssignmentCarryover | None:
    """What a round's assignment context names, or None when it has no authored content.

    Read for an earlier round to carry from, and for a just-carried round when a later
    entrypoint adds inputs to it and must not take a place the notes refer to.
    """

    notes = round_dir / ASSIGNMENT_NOTES_REL
    try:
        text = notes.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise CarryoverError(f"rounds/{round_dir.name}/{ASSIGNMENT_NOTES_REL} is not UTF-8: {exc}") from exc
    if not any(section_has_content(notes, heading) for heading in AUTHORED_SECTIONS):
        return None
    files: list[str] = []
    missing: list[str] = []
    for rel in named_paths(text):
        (files if contained_file(round_dir, rel) else missing).append(rel)
    files.extend(derived_extract_files(round_dir, files))
    return AssignmentCarryover(
        source_round_id=round_dir.name,
        source_round_dir=round_dir,
        notes_text=text,
        notes_sha256=sha256_file(notes),
        files=tuple(files),
        missing=tuple(missing),
    )


def find_carryover(root: Path, case_dir: Path, new_round_id: str) -> AssignmentCarryover | None:
    """The newest earlier round's assignment context, or None when no round has one.

    Raises CarryoverError when the private case root is redirected, when a candidate round is
    not a round of this case, or when its notes do not read as UTF-8: carrying past such a
    round would silently pick an older, possibly stale assignment.
    """

    # Only rounds that sort before the new timestamped id: a hand-named round has no known
    # place in time (`previous_round_ids`), so it is never assumed to be the newest.
    for round_id in (rid for rid in previous_round_ids(case_dir, new_round_id) if rid < new_round_id):
        round_dir = case_dir / "rounds" / round_id
        notes = round_dir / ASSIGNMENT_NOTES_REL
        if not notes.is_file():
            continue
        errors = private_root_errors(root, case_dir) or source_round_errors(case_dir, round_dir)
        if not errors and not contained_file(round_dir, ASSIGNMENT_NOTES_REL):
            errors = [f"rounds/{round_id}/{ASSIGNMENT_NOTES_REL} links outside its round"]
        if errors:
            raise CarryoverError("; ".join(errors))
        carryover = read_round_assignment(round_dir)
        if carryover is not None:
            return carryover
    return None


def carried_input_requests(carryover: AssignmentCarryover) -> list[InputRequest]:
    return [
        InputRequest(
            role=CARRIED_INPUT_ROLE,
            source=carryover.source_round_dir / rel,
            dest_dir_rel=PurePosixPath(rel).parent,
        )
        for rel in carryover.inputs
    ]


def renamed_paths(carryover: AssignmentCarryover, stored_inputs: list[str]) -> dict[str, str]:
    """Source path -> new path for each carried input the planner stored under another name.

    `stored_inputs` is the stored path of each carried input, in `carryover.inputs` order. A
    renamed PDF's derived extract is renamed with it, so a carried note naming the extract
    still resolves once the import re-extracts the PDF.
    """

    renames: dict[str, str] = {}
    for rel, stored in zip(carryover.inputs, stored_inputs, strict=True):
        if rel == stored:
            continue
        renames[rel] = stored
        if rel.casefold().endswith(".pdf"):
            renames[expected_pdf_extract_ref(rel)] = expected_pdf_extract_ref(stored)
    return renames


def reservation_errors(
    carryover: AssignmentCarryover,
    operator_inputs: dict[str, str],
    operator_directories: list[str],
) -> list[str]:
    """Operator inputs that would take a place the carried notes refer to.

    The planner already refuses two different contents at one stored path. What it cannot see:
    a directory input over a carried file, a stored path the notes name but the source round
    lacks (an input landing there would answer a reference the operator never made), and a PDF
    whose extract would overwrite a carried extract. `operator_inputs` maps each stored file
    path of this import to its sha256.
    """

    reserved = [*carryover.files, *carryover.missing]
    folded_reserved = {rel.casefold(): rel for rel in reserved}
    carried_digests = {rel: sha256_file(carryover.source_round_dir / rel) for rel in carryover.inputs}
    errors: list[str] = []

    def refuse(rel: str, claimed: str) -> None:
        errors.append(
            f"{claimed}, an input of this import, takes the place of {rel}, which the assignment "
            f"notes carried from rounds/{carryover.source_round_id} refer to"
        )

    for directory in operator_directories:
        folded = directory.casefold()
        for key, rel in folded_reserved.items():
            if key == folded or key.startswith(folded + "/"):
                refuse(rel, directory)
    for stored, digest in operator_inputs.items():
        named = folded_reserved.get(stored.casefold())
        if named is not None and named in carryover.missing:
            refuse(named, stored)
        pure = PurePosixPath(stored)
        if pure.parent.as_posix() == "inputs" and pure.suffix.casefold() == ".pdf":
            if carried_digests.get(stored) == digest:
                continue
            extract = folded_reserved.get(expected_pdf_extract_ref(stored).casefold())
            if extract is not None:
                refuse(extract, stored)
    return errors


def rewrite_paths(text: str, renames: dict[str, str]) -> str:
    """Replace whole renamed paths, in either separator, never a prefix of a longer path."""

    for old, new in sorted(renames.items(), key=lambda item: -len(item[0])):
        for spelled in dict.fromkeys((old, old.replace("/", "\\"))):
            pattern = re.compile(rf"(?<![\w./\\-]){re.escape(spelled)}(?![\w./\\-])")
            text = pattern.sub(new.replace("\\", "\\\\"), text)
    return text


def carried_notes(carryover: AssignmentCarryover, renames: dict[str, str]) -> str:
    """The source notes with one line saying where they came from.

    A chain of carried rounds keeps one line naming the immediate source, not a growing list,
    and the blank line that followed the old line goes with it.
    """

    marker = (
        f"{CARRIED_FROM_LABEL} rounds/{carryover.source_round_id}/{ASSIGNMENT_NOTES_REL} "
        f"sha256={carryover.notes_sha256}"
    )
    lines: list[str] = []
    skip_blank = False
    for line in rewrite_paths(carryover.notes_text, renames).splitlines():
        if line.startswith(CARRIED_FROM_LABEL):
            skip_blank = True
            continue
        if skip_blank and not line.strip():
            skip_blank = False
            continue
        skip_blank = False
        lines.append(line)
    insert_at = 0
    if lines and lines[0].startswith("# "):
        insert_at = 1
        while insert_at < len(lines) and not lines[insert_at].strip():
            insert_at += 1
    return "\n".join([*lines[:insert_at], marker, "", *lines[insert_at:]]).rstrip("\n") + "\n"


def sidecar_still_valid(carryover: AssignmentCarryover, rel: str, renames: dict[str, str]) -> bool:
    """Whether a carried sidecar's recorded PDF lands at the same path in the new round."""

    manifest = load_pdf_extract_manifest(carryover.source_round_dir / rel)
    record = manifest.get("input_pdf") if manifest else None
    pdf = record.get("path") if isinstance(record, dict) else None
    return isinstance(pdf, str) and pdf in carryover.inputs and pdf not in renames


def apply_carryover(carryover: AssignmentCarryover, target_round_dir: Path, renames: dict[str, str]) -> list[str]:
    """Write the notes and copy the carried non-input files; return what was copied.

    Inputs are copied by the caller's storage plan. An extract or sidecar of a renamed PDF is
    not copied: its sidecar names the old path, so the caller extracts the PDF again.

    A sidecar whose recorded PDF is renamed or not carried unchanged is left behind, whatever
    the extract is called: it describes a PDF this round does not hold under that path. An
    extract the notes do not name travels only with a valid sidecar, because one derived from a
    PDF's name alone may be another PDF's text; without it the caller extracts the PDF afresh.
    """

    (target_round_dir / ASSIGNMENT_NOTES_REL).write_text(carried_notes(carryover, renames), encoding="utf-8")
    named = set(named_paths(carryover.notes_text))
    dropped = {rel for rel in renames if rel.startswith("extracted/")}
    for rel in carryover.files:
        if rel.endswith(PDF_EXTRACT_SIDECAR_SUFFIX) and not sidecar_still_valid(carryover, rel, renames):
            dropped.add(rel)
    for rel in carryover.files:
        if not rel.startswith("extracted/") or not rel.endswith(".txt") or rel in named:
            continue
        sidecar = rel + PDF_EXTRACT_SIDECAR_SUFFIX
        if sidecar not in carryover.files or sidecar in dropped:
            dropped.add(rel)
    copied: list[str] = []
    for rel in carryover.files:
        if rel.startswith("inputs/") or rel in dropped or rel.removesuffix(PDF_EXTRACT_SIDECAR_SUFFIX) in dropped:
            continue
        destination = target_round_dir / rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(carryover.source_round_dir / rel, destination)
        copied.append(rel)
    return copied
