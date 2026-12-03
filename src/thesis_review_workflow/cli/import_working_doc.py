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
import time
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
from thesis_review_workflow.operation_log import OPERATION_LOG_REL, append_operation, load_operation_log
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
STAGING_PREFIX = ".tmp-import-working-doc-"
STALE_LOCK_SECONDS = 15 * 60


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
    """The round's existing id for these exact bytes, whatever its date, or a free `working-doc-<date>[-N]`."""

    inputs = round_dir / "inputs"
    for existing in sorted(inputs.glob(f"{STEM_PREFIX}*.docx")) if inputs.is_dir() else []:
        if existing.is_file() and not existing.is_symlink() and sha256_file(existing) == sha256:
            return existing.stem, True
    index = 1
    while True:
        stem = f"{STEM_PREFIX}{snapshot_date}" + ("" if index == 1 else f"-{index}")
        candidate = inputs / f"{stem}.docx"
        if not candidate.exists() and not candidate.is_symlink():
            return stem, False
        index += 1


def previous_import(imports: list[tuple[str, str]], current: tuple[str, str]) -> tuple[str, str] | None:
    """The import recorded just before `current`, which is either recorded or about to be appended.

    Order is the record order, never the order commands happened to run in: re-running an older
    version's import must compare it with what came before it, not with a newer version.
    """

    if current in imports:
        index = imports.index(current)
        return imports[index - 1] if index else None
    round_id = current[0]
    earlier = [entry for entry in imports if entry[0] <= round_id]
    return earlier[-1] if earlier else None


def confined_docx(case_dir: Path, relative: PurePosixPath, label: str) -> Path:
    """A .docx under some round's `inputs/` of THIS case, after resolving links."""

    parts = relative.parts
    if (
        relative.is_absolute()
        or ".." in parts
        or relative.suffix.casefold() != ".docx"
        or len(parts) < 4
        or parts[0] != "rounds"
        or parts[2] != "inputs"
    ):
        raise ValueError(f"{label} must be rounds/<round>/inputs/<file>.docx in this case: {relative}")
    path = case_dir / relative
    try:
        path.resolve(strict=True).relative_to((case_dir / "rounds" / parts[1] / "inputs").resolve(strict=True))
    except (OSError, ValueError) as exc:
        raise ValueError(
            f"{label} does not resolve to a file inside this case's {parts[1]}/inputs/: {relative}"
        ) from exc
    if not path.is_file():
        raise ValueError(f"{label} does not exist: {relative}")
    return path


def resolve_previous(case_dir: Path, explicit: str | None, current: tuple[str, str]) -> Path | None:
    if explicit:
        return confined_docx(case_dir, PurePosixPath(explicit.replace("\\", "/")), "--previous")
    found = previous_import(working_doc_imports(case_dir), current)
    if not found:
        return None
    return confined_docx(case_dir, PurePosixPath("rounds", found[0], found[1]), "the previous import")


def recorded_baseline(round_dir: Path, stored_ref: str) -> str:
    """The baseline an earlier import of these bytes compared with, from the operation log."""

    records, _ = load_operation_log(round_dir)
    baseline = ""
    for record in records:
        artifacts = record.get("artifacts")
        details = record.get("details")
        if (
            record.get("operation") == "import-working-doc"
            and isinstance(artifacts, list)
            and stored_ref in artifacts
            and isinstance(details, dict)
        ):
            baseline = str(details.get("previous", ""))
    return baseline


def no_previous_report() -> str:
    return (
        "# Working document changes\n\n"
        "No earlier working-document import exists in this case, so there is nothing to compare.\n"
        "A version stored before `import-working-doc` existed can be named with "
        "`--previous rounds/<round>/inputs/<file>.docx`.\n"
    )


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


def prune_older_media(extracted_dir: Path, keep: str, recorded_stems: list[str]) -> tuple[list[str], list[str]]:
    """Drop the extracted images of the round's other recorded imports; each docx keeps its own.

    Only directories of recorded imports are touched: a `working-doc-*_media` folder nothing
    recorded may hold images no stored docx can restore. Returns (removed, not removable); a file
    held open by an image viewer on Windows must not fail an import whose record is written.
    """

    removed: list[str] = []
    failed: list[str] = []
    for stem in recorded_stems:
        path = extracted_dir / f"{stem}_media"
        if path.name == keep or not path.is_dir() or path.is_symlink():
            continue
        try:
            shutil.rmtree(path)
            removed.append(path.name)
        except OSError:
            failed.append(path.name)
    return removed, failed


def owner_gone(path: Path, pid_text: str) -> bool:
    """True when the process that owns a lock or staging directory has ended.

    POSIX asks the process table, so a live importer keeps its lock however long it pauses (a
    suspended laptop). On Windows `os.kill(pid, 0)` terminates the process instead of probing it, so
    there, and for an unreadable PID, only age decides: an import takes seconds, so a lock older than
    STALE_LOCK_SECONDS is abandoned. The residual risk is a Windows import suspended for longer.
    """

    if os.name == "posix" and pid_text.isdigit():
        try:
            os.kill(int(pid_text), 0)
        except ProcessLookupError:
            return True
        except (OverflowError, ValueError):
            pass
        except OSError:
            return False
        else:
            return False
    try:
        age = time.time() - path.stat().st_mtime
    except OSError:
        return False
    return age > STALE_LOCK_SECONDS


def sweep_stale_staging(case_dir: Path) -> None:
    """Remove staging a killed import left behind in the case directory."""

    for path in case_dir.glob(f"{STAGING_PREFIX}*"):
        if path.is_dir() and not path.is_symlink() and owner_gone(path, path.name.removeprefix(STAGING_PREFIX)):
            shutil.rmtree(path, ignore_errors=True)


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
    extracted_dir = round_dir / "extracted"
    # Staging sits in the case directory, outside every round: nothing there counts as a round's
    # evidence even if a killed import leaves it behind, and it is on the same filesystem as the
    # round, so publishing is a rename.
    staging = case_dir / f"{STAGING_PREFIX}{os.getpid()}"
    fixed = [
        staging,
        extracted_dir,
        round_dir / "inputs",
        round_dir / INPUT_PROVENANCE_REL,
        round_dir / OPERATION_LOG_REL,
    ]
    errors = private_root_errors(root, case_dir) + contained_write_errors(case_dir, fixed)
    # Inside the case is not enough: an `extracted/` linked to `work/` or `notes/` would put the
    # student's text where the local RAG mirror copies from.
    for name in ("extracted", "inputs"):
        directory = round_dir / name
        if directory.is_symlink() or (directory.exists() and directory.resolve() != round_dir.resolve() / name):
            errors.append(f"{name}/ of this round is redirected; refusing to write the working document there")
    if errors:
        raise ValueError("\n".join(errors))
    records = load_records(round_dir)
    sweep_stale_staging(case_dir)
    staging.mkdir(parents=True)
    pruned: list[str] = []
    unpruned: list[str] = []
    try:
        # Copy first, then hash and parse the copy: a download or sync replacing the source in the
        # meantime cannot make the extract describe other bytes than the ones stored.
        staged_docx = staging / "document.docx"
        shutil.copyfile(source, staged_docx)
        sha256 = sha256_file(staged_docx)
        doc = read_working_doc(staged_docx)
        stem, already_stored = version_id(round_dir, snapshot_date, sha256)
        stored_ref = f"inputs/{stem}.docx"
        current = (round_id, stored_ref)
        if previous is None and already_stored:
            previous = recorded_baseline(round_dir, stored_ref) or None
        previous_path = resolve_previous(case_dir, previous, current)
        previous_doc: WorkingDoc | None = read_working_doc(previous_path) if previous_path else None

        stored_path = round_dir / stored_ref
        extract_path = extracted_dir / f"{stem}.md"
        media_dir = extracted_dir / f"{stem}_media"
        changes_path = extracted_dir / f"{stem}.changes.md"
        errors = contained_write_errors(case_dir, [stored_path, extract_path, media_dir, changes_path])
        if errors:
            raise ValueError("\n".join(errors))
        recorded = [record.stored_rel for record in records if record.role == ROLE]
        newest = stored_ref not in recorded or recorded[-1] == stored_ref

        staged_media = staging / "media"
        if newest:
            extract_media(staged_docx, doc, staged_media)
        (staging / "extract.md").write_text(
            render_markdown(doc, source_name=stored_ref, sha256=sha256, media_dir_rel=media_dir.name),
            encoding="utf-8",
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
            os.replace(staged_docx, stored_path)
        retired = staging / "retired_media"
        if media_dir.is_symlink() or media_dir.is_file():
            media_dir.unlink()
        elif media_dir.is_dir():
            os.replace(media_dir, retired)  # one rename out, one rename in: no window without images
        if staged_media.is_dir():
            try:
                os.replace(staged_media, media_dir)
            except OSError:
                if retired.is_dir() and not media_dir.exists():
                    os.replace(retired, media_dir)  # keep the published images rather than none
                raise
        os.replace(staging / "extract.md", extract_path)
        os.replace(staging / "changes.md", changes_path)
        if stored_ref not in recorded:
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
        if newest:
            stems = [PurePosixPath(ref).stem for ref in recorded]
            pruned, unpruned = prune_older_media(extracted_dir, media_dir.name, stems)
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
        f"Stored: {stored_ref}"
        + (" (these exact bytes were already stored; derivatives rebuilt)" if already_stored else ""),
        f"Extract: {extract_rel} ({len(doc.comments)} comments, {len(doc.media)} images)",
        f"Changes: {changes_rel}" + (f" against {previous_ref}" if previous_ref else " (no previous import)"),
        f"Round material: review-round-start ... --working-doc {stored_ref}",
    ]
    if not newest:
        lines.append("Not the round's newest import, so its images stay inside the stored .docx only.")
    if pruned:
        lines.append(f"Removed older extracted images of this round: {', '.join(pruned)}")
    if unpruned:
        lines.append(f"Could not remove (close any viewer and rerun): {', '.join(unpruned)}")
    return lines


def acquire_lock(lock: Path) -> str:
    """Create the round's import lock, breaking one whose owner is gone; '' on success."""

    for _attempt in range(3):
        try:
            descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                owner = lock.read_text(encoding="ascii", errors="replace").strip()
            except OSError:
                owner = ""
            if owner_gone(lock, owner):
                # Break it by renaming to a name only this process uses: of two importers that both
                # judged it stale, only one rename succeeds, so neither removes the other's lock.
                moved = lock.with_name(f"{lock.name}.stale-{os.getpid()}")
                try:
                    os.replace(lock, moved)
                except FileNotFoundError:
                    continue
                try:
                    taken = moved.read_text(encoding="ascii", errors="replace").strip()
                except OSError:
                    taken = owner
                if taken != owner:
                    # Another importer broke the stale lock first and this rename took its fresh
                    # one: give it back and stand aside.
                    try:
                        os.link(moved, lock)
                    except OSError:
                        pass
                    moved.unlink(missing_ok=True)
                    return f"another import-working-doc is running in this round ({lock.name}); wait for it"
                moved.unlink(missing_ok=True)
                continue
            return (
                f"another import-working-doc is running in this round ({lock.name}); wait for it, or, "
                f"if none is running, delete {lock}"
            )
        os.write(descriptor, f"{os.getpid()}\n".encode("ascii"))
        os.close(descriptor)
        return ""
    return f"could not take the import lock {lock}; delete it if no import is running"


def release_lock(lock: Path) -> None:
    """Remove the lock only while it is still this process's own."""

    try:
        if lock.read_text(encoding="ascii", errors="replace").strip() == str(os.getpid()):
            lock.unlink()
    except OSError:
        pass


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

    lock = round_dir / "work" / LOCK_NAME
    errors = private_root_errors(root, case_dir) + contained_write_errors(case_dir, [lock])
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    lock.parent.mkdir(parents=True, exist_ok=True)
    problem = acquire_lock(lock)
    if problem:
        print(problem, file=sys.stderr)
        return 1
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
        release_lock(lock)
    print("\n".join(lines))
    return 0


def console_main() -> int:
    return main(sys.argv)


if __name__ == "__main__":
    raise SystemExit(console_main())
