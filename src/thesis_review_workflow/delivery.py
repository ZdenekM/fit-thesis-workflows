"""Whether a round's rendered output reached the student.

Rendering is not sending. `render-feedback` logs every final render with the PDF's digest;
`mark-sent` logs the operator's statement that one of those files was sent, or that the round's
feedback was deliberately withheld. Both live in the round's `work/operation_log.jsonl`, so this
module only reads that log. A round with no delivery record is "not recorded", which says nothing
about whether the student got anything: rounds before `mark-sent` existed all look like that.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from thesis_review_workflow.input_provenance import sha256_file
from thesis_review_workflow.operation_log import load_operation_log

DELIVERY_OPERATION = "student-delivery"
RENDER_OPERATION = "render-feedback"
FEEDBACK_REL = "outputs/feedback_student.md"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class FinalRender:
    pdf_sha256: str
    source_sha256: str
    recorded_at: str
    artifacts: tuple[str, ...]


@dataclass(frozen=True)
class DeliveryRecord:
    status: str  # "sent" or "withheld"
    on: str
    sha256: str
    artifacts: tuple[str, ...]
    reason: str
    channel: str


def _details(record: dict[str, Any]) -> dict[str, Any]:
    details = record.get("details")
    return details if isinstance(details, dict) else {}


def _artifacts(record: dict[str, Any]) -> tuple[str, ...]:
    artifacts = record.get("artifacts")
    return tuple(item for item in artifacts if isinstance(item, str)) if isinstance(artifacts, list) else ()


def final_renders(round_dir: Path) -> list[FinalRender]:
    records, _ = load_operation_log(round_dir)
    renders: list[FinalRender] = []
    for record in records:
        details = _details(record)
        if record.get("operation") != RENDER_OPERATION or record.get("status") != "passed":
            continue
        if details.get("draft") != "false" or not isinstance(details.get("pdf_sha256"), str):
            continue
        renders.append(
            FinalRender(
                pdf_sha256=details["pdf_sha256"],
                source_sha256=str(details.get("source_sha256", "")),
                recorded_at=str(record.get("recorded_at", "")),
                artifacts=tuple(item for item in _artifacts(record) if item.lower().endswith(".pdf")),
            )
        )
    return renders


def _delivery_record(record: dict[str, Any]) -> DeliveryRecord | None:
    if record.get("operation") != DELIVERY_OPERATION:
        return None
    details = _details(record)
    status = "sent" if record.get("status") == "passed" else "withheld" if record.get("status") == "skipped" else ""
    on = str(details.get("on", ""))
    sha256 = str(details.get("sha256", ""))
    # A hand-edited or malformed record is not a statement that something reached the student.
    if not status or not DATE_RE.match(on) or (sha256 and not SHA256_RE.match(sha256)):
        return None
    return DeliveryRecord(
        status=status,
        on=on,
        sha256=sha256,
        artifacts=_artifacts(record),
        reason=str(details.get("reason", "")),
        channel=str(details.get("channel", "")),
    )


def delivery_records(round_dir: Path) -> list[DeliveryRecord]:
    records, _ = load_operation_log(round_dir)
    return [found for found in map(_delivery_record, records) if found is not None]


def current_feedback_decided(round_dir: Path) -> bool:
    """Whether this round's log records a delivery decision for the current final feedback.

    A record of another case or round does not count. A send counts when its digest is the current
    `outputs/feedback_student.md` or a final render of those bytes; a withheld decision counts for
    that version or, without a digest, for the round as a whole.
    """

    feedback = round_dir / FEEDBACK_REL
    if not feedback.is_file():
        return False
    parents = round_dir.resolve().parents
    if len(parents) < 2:
        return False
    case_id = parents[1].name
    current = sha256_file(feedback)
    covered = {current} | {render.pdf_sha256 for render in final_renders(round_dir) if render.source_sha256 == current}
    records, _ = load_operation_log(round_dir)
    for record in records:
        if record.get("case_id") != case_id or record.get("round_id") != round_dir.name:
            continue
        found = _delivery_record(record)
        if found is None:
            continue
        if found.sha256 in covered or (found.status == "withheld" and not found.sha256):
            return True
    return False


def undelivered_renders(round_dir: Path) -> list[FinalRender]:
    """Final renders whose digest no delivery or withheld record covers, newest last, one per digest."""

    covered = {record.sha256 for record in delivery_records(round_dir) if record.sha256}
    unique: dict[str, FinalRender] = {}
    for render in final_renders(round_dir):
        if render.pdf_sha256 not in covered:
            unique.pop(render.pdf_sha256, None)
            unique[render.pdf_sha256] = render
    return list(unique.values())


def round_delivery_summary(round_dir: Path) -> str:
    """One phrase for indexes: what the student received of this round's current feedback.

    Decisions are matched to the current `outputs/feedback_student.md` through the logged render's
    source digest; log order breaks ties. A send of the current version wins; a send of an earlier
    version says so, because the student must not be held to text they never received; a withheld
    decision counts only for the current version or for the round as a whole.
    """

    feedback = round_dir / FEEDBACK_REL
    current = sha256_file(feedback) if feedback.is_file() else ""
    sources = {render.pdf_sha256: render.source_sha256 for render in final_renders(round_dir)}
    current_sent = earlier_sent = unbound_sent = withheld = None
    for record in delivery_records(round_dir):
        source = sources.get(record.sha256, "") if record.sha256 else ""
        if record.status == "sent":
            if not source:
                unbound_sent = record
            elif not current or source == current:
                current_sent = record
            else:
                earlier_sent = record
        elif not record.sha256 or not current or source == current:
            withheld = record
    if current_sent:
        return f"sent {current_sent.on}" + (f" ({current_sent.channel})" if current_sent.channel else "")
    if earlier_sent:
        return (
            f"an earlier version sent {earlier_sent.on}; the current outputs/feedback_student.md is not "
            "recorded as sent"
        )
    if unbound_sent:
        return f"sent {unbound_sent.on}; the sent file is not tied to outputs/feedback_student.md"
    if withheld:
        return f"withheld {withheld.on}" + (f": {withheld.reason}" if withheld.reason else "")
    if final_renders(round_dir):
        return "rendered, delivery not recorded"
    return "delivery not recorded"


def round_delivery_lines(round_dir: Path) -> list[str]:
    """Every final render with its full decision history, and decisions tied to no render."""

    lines: list[str] = []
    records = delivery_records(round_dir)
    renders = {render.pdf_sha256: render for render in final_renders(round_dir)}
    for digest, render in renders.items():
        name = render.artifacts[-1] if render.artifacts else "(pdf)"
        history = [
            f"{record.status} {record.on}"
            + (f" ({record.channel})" if record.channel else "")
            + (f": {record.reason}" if record.reason else "")
            for record in records
            if record.sha256 == digest
        ]
        state = "; then ".join(history) if history else "NOT RECORDED as sent or withheld"
        lines.append(f"{name} sha256 {digest[:12]} rendered {render.recorded_at}: {state}")
    for record in records:
        if record.sha256 and record.sha256 in renders:
            continue
        what = ", ".join(record.artifacts) or "no artifact"
        detail = f": {record.reason}" if record.reason else ""
        lines.append(f"{record.status} {record.on} ({what}){detail}")
    return lines
