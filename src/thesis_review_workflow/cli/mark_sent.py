"""Record that a round's rendered output was sent to the student, or deliberately withheld."""

from __future__ import annotations

import argparse
import os
import re
import sys
from datetime import date
from pathlib import Path, PurePosixPath

from thesis_review_workflow.assignment_promotion import contained_write_errors, private_root_errors
from thesis_review_workflow.cases import MissingCurrentRound, repo_root, resolve_round
from thesis_review_workflow.delivery import DELIVERY_OPERATION, final_renders, undelivered_renders
from thesis_review_workflow.ids import validate_id
from thesis_review_workflow.input_provenance import sha256_file
from thesis_review_workflow.operation_log import OPERATION_LOG_REL, append_operation, load_operation_log

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DIGEST_RE = re.compile(r"^[0-9a-f]{12,64}$")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="scripts/mark-sent",
        description=(
            "Record in the round's operation log that a rendered output reached the student, or that "
            "this round's feedback was deliberately not sent. Without --artifact or --pdf-sha256 it "
            "marks the round's one final render-feedback PDF that no record covers yet."
        ),
    )
    parser.add_argument("case_id")
    parser.add_argument("round_id", nargs="?", help="default: current-round.txt")
    parser.add_argument("--artifact", help="the sent file, relative to the round, under outputs/")
    parser.add_argument("--pdf-sha256", help="a logged final render's digest (12+ hex characters suffice)")
    parser.add_argument("--date", help="when it was sent or the decision was made, YYYY-MM-DD; default: today")
    parser.add_argument("--channel", default="", help="how it was sent, e.g. email or discord")
    parser.add_argument(
        "--withheld",
        metavar="REASON",
        help=(
            "record that this round's feedback is not being sent; with --pdf-sha256 or --artifact the "
            "decision names that render, otherwise it covers the round without one"
        ),
    )
    parser.add_argument("--actor", default=os.environ.get("USER", "operator"))
    return parser


def artifact_target(round_dir: Path, raw: str) -> tuple[str, str]:
    relative = PurePosixPath(raw.replace("\\", "/"))
    if relative.is_absolute() or ".." in relative.parts or not relative.parts or relative.parts[0] != "outputs":
        raise ValueError(f"--artifact must be a path under the round's outputs/: {raw}")
    path = round_dir / relative
    if contained_write_errors(round_dir / "outputs", [path]) or not path.is_file():
        raise ValueError(f"--artifact is not a file inside the round's outputs/: {raw}")
    return relative.as_posix(), sha256_file(path)


def digest_target(round_dir: Path, prefix: str) -> tuple[str, str]:
    if not DIGEST_RE.match(prefix):
        raise ValueError("--pdf-sha256 takes 12 to 64 lowercase hex characters")
    matches = {render.pdf_sha256: render for render in final_renders(round_dir) if render.pdf_sha256.startswith(prefix)}
    if len(matches) != 1:
        raise ValueError(f"--pdf-sha256 {prefix} matches {len(matches)} logged final renders of this round")
    render = next(iter(matches.values()))
    # Name a file only while it still holds the sent bytes; a rerender may have replaced it, and the
    # digest stays the authority.
    current = [
        item
        for item in render.artifacts
        if (round_dir / item).is_file() and sha256_file(round_dir / item) == render.pdf_sha256
    ]
    return (current[-1] if current else ""), render.pdf_sha256


def default_target(round_dir: Path) -> tuple[str, str]:
    pending = undelivered_renders(round_dir)
    if len(pending) == 1:
        return digest_target(round_dir, pending[0].pdf_sha256)
    if not pending:
        raise ValueError(
            "no final render-feedback PDF of this round is waiting for a delivery record; "
            "name the sent file with --artifact outputs/<file>"
        )
    listing = "\n".join(f"  {render.pdf_sha256[:12]}  rendered {render.recorded_at}" for render in pending)
    raise ValueError(
        "several final renders of this round have no delivery record; say which one was sent with "
        f"--pdf-sha256:\n{listing}"
    )


def main(argv: list[str]) -> int:
    args = build_parser().parse_args(argv[1:])
    try:
        validate_id("CASE_ID", args.case_id)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    on = args.date or date.today().isoformat()
    if not DATE_RE.match(on):
        print(f"--date must be YYYY-MM-DD: {on}", file=sys.stderr)
        return 2
    if args.artifact and args.pdf_sha256:
        print("pass --artifact or --pdf-sha256, not both", file=sys.stderr)
        return 2

    root = repo_root()
    case_dir = root / "cases" / args.case_id
    if not case_dir.is_dir():
        print(f"Case does not exist: cases/{args.case_id}", file=sys.stderr)
        return 1
    try:
        round_id = resolve_round(case_dir, args.round_id)
        round_dir = case_dir / "rounds" / round_id
        if not round_dir.is_dir():
            raise ValueError(f"Round does not exist: cases/{args.case_id}/rounds/{round_id}")
        errors = private_root_errors(root, case_dir) + contained_write_errors(case_dir, [round_dir / OPERATION_LOG_REL])
        _records, log_errors = load_operation_log(round_dir)
        if log_errors:
            # Appending to a log readers reject would confirm a send nothing can read back.
            errors.append(f"repair {OPERATION_LOG_REL.as_posix()} first: {log_errors[0]}")
        if errors:
            raise ValueError("\n".join(errors))
        if args.artifact:
            artifact, digest = artifact_target(round_dir, args.artifact)
        elif args.pdf_sha256:
            artifact, digest = digest_target(round_dir, args.pdf_sha256)
        elif args.withheld is not None:
            artifact, digest = "", ""
        else:
            artifact, digest = default_target(round_dir)
    except (MissingCurrentRound, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1

    withheld = args.withheld is not None
    details = {"on": on}
    if digest:
        details["sha256"] = digest
    if args.channel:
        details["channel"] = args.channel
    if withheld:
        details["reason"] = args.withheld
    summary = f"Not sent to the student: {args.withheld}" if withheld else f"Sent to the student: {artifact or digest}."
    append_operation(
        round_dir,
        case_id=args.case_id,
        round_id=round_id,
        operation=DELIVERY_OPERATION,
        status="skipped" if withheld else "passed",
        actor=args.actor,
        summary=summary,
        command="mark-sent" + (" --withheld" if withheld else ""),
        artifacts=[artifact] if artifact else None,
        details=details,
    )
    state = "withheld" if withheld else "sent"
    target = f" {artifact}" if artifact else ""
    print(f"Recorded {state} on {on}:{target}" + (f" (sha256 {digest[:12]})" if digest else ""))
    return 0


def console_main() -> int:
    return main(sys.argv)


if __name__ == "__main__":
    raise SystemExit(console_main())
