"""Import a student's working document (.docx) into a round as a structured input.

One import gets one version identity, `working-doc-<date>[-N]`, shared by every file it
produces:

- `inputs/<id>.docx`: the stored document, recorded with role `working_document` in
  `work/input_provenance.json`;
- `extracted/<id>.md`: text, comments and image references;
- `extracted/<id>_media/`: the images, kept only for the round's newest import, because media
  under `extracted/` counts as the round's media evidence;
- `extracted/<id>.changes.md`: a structural comparison with the case's previous import.

Derived files stay under `extracted/`, which the local RAG case mirror does not copy: they carry
the student's text verbatim. Everything is staged in the round and published with
`os.replace`; the provenance record goes last, so an interrupted import leaves no record pointing
at missing derivatives and can simply be run again.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from datetime import UTC, date, datetime
from pathlib import Path, PurePosixPath

from thesis_review_workflow.assignment_promotion import contained_write_errors, private_root_errors
from thesis_review_workflow.cases import MissingCurrentRound, repo_root, resolve_round
from thesis_review_workflow.ids import validate_id
from thesis_review_workflow.input_provenance import (
    INPUT_PROVENANCE_REL,
    StoredInput,
    build_input_provenance_payload,
    sha256_file,
    validate_input_provenance_payload,
)
from thesis_review_workflow.operation_log import OPERATION_LOG_REL, append_operation
from thesis_review_workflow.paths import resolve_caller_path
from thesis_review_workflow.working_doc import (
    WorkingDoc,
    WorkingDocError,
    compare_markdown,
    extract_media,
    read_working_doc,
    render_markdown,
)

ROLE = "working_document"
STEM_PREFIX = "working-doc-"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LOCK_NAME = ".import-working-doc.lock"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="scripts/import-working-doc",
        description=(
            "Store a student's working document (.docx: a Google Doc downloaded as Word, or exported "
            "through a Drive connector) in a round's inputs/ as working-doc-<date>.docx, record it in "
            "work/input_provenance.json, and write to extracted/ a Markdown extract with the comments, "
            "the images, and a structural comparison with the case's previous import."
        ),
    )
    parser.add_argument("case_id")
    parser.add_argument("docx", help="path to the .docx file")
    parser.add_argument("round_id", nargs="?", help="target round; default: current-round.txt")
    parser.add_argument("--date", help="snapshot date YYYY-MM-DD for the version id; default: today")
    parser.add_argument(
        "--previous",
        help=(
            "a .docx in this case to compare with, relative to the case directory "
            "(rounds/<round>/inputs/<file>.docx); default: the case's previous working-document import. "
            "Use it once for a version stored before this command existed."
        ),
    )
    parser.add_argument("--actor", default=os.environ.get("USER", "operator"))
    return parser


def load_records(round_dir: Path) -> list[StoredInput]:
    path = round_dir / INPUT_PROVENANCE_REL
    if not path.is_file():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    errors = validate_input_provenance_payload(payload, round_dir=round_dir)
    if errors:
        raise ValueError("existing input provenance is invalid; repair it first:\n  " + "\n  ".join(errors))
    return [
        StoredInput(
            role=item["role"],
            original_name=item["original_name"],
            stored_rel=item["stored_ref"],
            sha256=item["sha256"],
            size_bytes=item["size_bytes"],
            is_first_occurrence=not item["deduplicated"],
        )
        for item in payload["inputs"]
    ]


def working_doc_imports(case_dir: Path) -> list[tuple[str, str]]:
    """(round id, stored ref) of every recorded working-document import, oldest first.

    Order comes from the records themselves: rounds in id order (timestamp-prefixed), and within a
    round the provenance list, which this command only ever appends to.
    """

    rounds = case_dir / "rounds"
    found: list[tuple[str, str]] = []
    if not rounds.is_dir():
        return found
    for round_path in sorted(path for path in rounds.iterdir() if path.is_dir() and not path.name.startswith(".")):
        provenance = round_path / INPUT_PROVENANCE_REL
        if not provenance.is_file():
            continue
        try:
            payload = json.loads(provenance.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        items = payload.get("inputs", []) if isinstance(payload, dict) else []
        for item in items if isinstance(items, list) else []:
            if isinstance(item, dict) and item.get("role") == ROLE and isinstance(item.get("stored_ref"), str):
                found.append((round_path.name, item["stored_ref"]))
    return found


def version_id(round_dir: Path, snapshot_date: str, sha256: str) -> tuple[str, bool]:
    """A free `working-doc-<date>[-N]`, or the existing one that holds these exact bytes."""

    index = 1
    while True:
        stem = f"{STEM_PREFIX}{snapshot_date}" + ("" if index == 1 else f"-{index}")
        candidate = round_dir / "inputs" / f"{stem}.docx"
        if not candidate.exists() and not candidate.is_symlink():
            return stem, False
        if candidate.is_file() and not candidate.is_symlink() and sha256_file(candidate) == sha256:
            return stem, True
        index += 1


def resolve_previous(case_dir: Path, explicit: str | None, current: tuple[str, str]) -> Path | None:
    if explicit:
        relative = PurePosixPath(explicit.replace("\\", "/"))
        if relative.is_absolute() or ".." in relative.parts or relative.suffix.casefold() != ".docx":
            raise ValueError(f"--previous must be a .docx path relative to the case directory: {explicit}")
        path = case_dir / relative
        if not path.is_file():
            raise ValueError(f"--previous does not exist: {explicit}")
        return path
    earlier = [entry for entry in working_doc_imports(case_dir) if entry != current]
    if not earlier:
        return None
    round_id, stored_ref = earlier[-1]
    return case_dir / "rounds" / round_id / stored_ref


def no_previous_report() -> str:
    return (
        "# Working document changes\n\n"
        "No earlier working-document import exists in this case, so there is nothing to compare.\n"
        "A version stored before `import-working-doc` existed can be named with "
        "`--previous rounds/<round>/inputs/<file>.docx`.\n"
    )


def remove_path(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def write_provenance(round_dir: Path, case_id: str, round_id: str, records: list[StoredInput], staging: Path) -> None:
    payload = build_input_provenance_payload(
        case_id=case_id,
        round_id=round_id,
        generated_at=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        records=tuple(records),
    )
    staged = staging / "input_provenance.json"
    staged.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    target = round_dir / INPUT_PROVENANCE_REL
    target.parent.mkdir(parents=True, exist_ok=True)
    os.replace(staged, target)


def prune_older_media(extracted_dir: Path, keep: str) -> list[str]:
    """Drop the extracted images of the round's other imports; each docx still holds its own."""

    removed: list[str] = []
    for path in sorted(extracted_dir.glob(f"{STEM_PREFIX}*_media")):
        if path.name != keep and path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
            removed.append(path.name)
    return removed


def run_import(
    *,
    root: Path,
    case_dir: Path,
    case_id: str,
    round_id: str,
    source: Path,
    snapshot_date: str,
    previous: str | None,
    actor: str,
) -> list[str]:
    round_dir = case_dir / "rounds" / round_id
    doc = read_working_doc(source)
    records = load_records(round_dir)
    sha256 = sha256_file(source)
    stem, already_stored = version_id(round_dir, snapshot_date, sha256)
    stored_ref = f"inputs/{stem}.docx"
    previous_path = resolve_previous(case_dir, previous, (round_id, stored_ref))
    previous_doc: WorkingDoc | None = read_working_doc(previous_path) if previous_path else None

    extracted_dir = round_dir / "extracted"
    stored_path = round_dir / stored_ref
    extract_path = extracted_dir / f"{stem}.md"
    media_dir = extracted_dir / f"{stem}_media"
    changes_path = extracted_dir / f"{stem}.changes.md"
    staging = round_dir / "work" / f".tmp-import-working-doc-{os.getpid()}"
    targets = [
        stored_path,
        extract_path,
        media_dir,
        changes_path,
        staging,
        round_dir / INPUT_PROVENANCE_REL,
        round_dir / OPERATION_LOG_REL,
        round_dir / "work" / LOCK_NAME,
    ]
    errors = private_root_errors(root, case_dir) + contained_write_errors(case_dir, targets)
    if errors:
        raise ValueError("\n".join(errors))

    staging.mkdir(parents=True)
    try:
        if not already_stored:
            staged_docx = staging / "document.docx"
            shutil.copyfile(source, staged_docx)
            if sha256_file(staged_docx) != sha256:
                raise ValueError(f"{source.name} changed while it was being copied; download it again")
        staged_media = staging / "media"
        extract_media(stored_path if already_stored else staging / "document.docx", doc, staged_media)
        media_rel = media_dir.name
        (staging / "extract.md").write_text(
            render_markdown(doc, source_name=stored_ref, sha256=sha256, media_dir_rel=media_rel), encoding="utf-8"
        )
        if previous_doc is not None and previous_path is not None:
            previous_ref = previous_path.relative_to(case_dir).as_posix()
            report = compare_markdown(
                previous_doc, doc, previous_ref=previous_ref, current_ref=f"rounds/{round_id}/{stored_ref}"
            )
        else:
            previous_ref = ""
            report = no_previous_report()
        (staging / "changes.md").write_text(report, encoding="utf-8")

        extracted_dir.mkdir(parents=True, exist_ok=True)
        stored_path.parent.mkdir(parents=True, exist_ok=True)
        if not already_stored:
            os.replace(staging / "document.docx", stored_path)
        remove_path(media_dir)
        if staged_media.is_dir():
            os.replace(staged_media, media_dir)
        os.replace(staging / "extract.md", extract_path)
        os.replace(staging / "changes.md", changes_path)
        pruned = prune_older_media(extracted_dir, media_dir.name)
        if not any(record.role == ROLE and record.stored_rel == stored_ref for record in records):
            records.append(
                StoredInput(
                    role=ROLE,
                    original_name=source.name,
                    stored_rel=stored_ref,
                    sha256=sha256,
                    size_bytes=stored_path.stat().st_size,
                    is_first_occurrence=True,
                )
            )
            write_provenance(round_dir, case_id, round_id, records, staging)
    finally:
        shutil.rmtree(staging, ignore_errors=True)

    extract_rel = extract_path.relative_to(round_dir).as_posix()
    changes_rel = changes_path.relative_to(round_dir).as_posix()
    append_operation(
        round_dir,
        case_id=case_id,
        round_id=round_id,
        operation="import-working-doc",
        status="passed",
        actor=actor,
        summary=f"Imported the working document {source.name} as {stored_ref}.",
        command="import-working-doc",
        artifacts=[stored_ref, extract_rel, changes_rel],
        details={
            "sha256": sha256,
            "comments": str(len(doc.comments)),
            "images": str(len(doc.media)),
            "previous": previous_ref,
        },
    )
    lines = [
        f"Round: cases/{case_id}/rounds/{round_id}",
        f"Stored: {stored_ref}" + (" (these exact bytes were already stored; derivatives rebuilt)" if already_stored else ""),
        f"Extract: {extract_rel} ({len(doc.comments)} comments, {len(doc.media)} images)",
        f"Changes: {changes_rel}" + (f" against {previous_ref}" if previous_ref else " (no previous import)"),
        f"Round material: review-round-start ... --working-doc {stored_ref}",
    ]
    if pruned:
        lines.append(f"Removed older extracted images of this round: {', '.join(pruned)}")
    return lines


def main(argv: list[str]) -> int:
    args = build_parser().parse_args(argv[1:])
    try:
        validate_id("CASE_ID", args.case_id)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    snapshot_date = args.date or date.today().isoformat()
    if not DATE_RE.match(snapshot_date):
        print(f"--date must be YYYY-MM-DD: {snapshot_date}", file=sys.stderr)
        return 2

    root = repo_root()
    case_dir = root / "cases" / args.case_id
    if not case_dir.is_dir():
        print(f"Case does not exist: cases/{args.case_id}", file=sys.stderr)
        return 1
    try:
        round_id = resolve_round(case_dir, args.round_id)
    except (MissingCurrentRound, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    round_dir = case_dir / "rounds" / round_id
    if not round_dir.is_dir():
        print(f"Round does not exist: cases/{args.case_id}/rounds/{round_id}", file=sys.stderr)
        return 1
    source = resolve_caller_path(args.docx)
    if not source.is_file() or source.suffix.casefold() != ".docx":
        print(f"Not a .docx file: {args.docx}", file=sys.stderr)
        return 1

    errors = private_root_errors(root, case_dir)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    lock = round_dir / "work" / LOCK_NAME
    lock.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        print(
            f"Another import-working-doc holds {lock.relative_to(root).as_posix()}; wait for it, or delete the "
            "lock file if no import is running.",
            file=sys.stderr,
        )
        return 1
    os.close(descriptor)
    try:
        lines = run_import(
            root=root,
            case_dir=case_dir,
            case_id=args.case_id,
            round_id=round_id,
            source=source,
            snapshot_date=snapshot_date,
            previous=args.previous,
            actor=args.actor,
        )
    except (WorkingDocError, ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    finally:
        lock.unlink(missing_ok=True)
    print("\n".join(lines))
    return 0


def console_main() -> int:
    return main(sys.argv)


if __name__ == "__main__":
    raise SystemExit(console_main())
