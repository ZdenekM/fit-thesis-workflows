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


def delivery_records(round_dir: Path) -> list[DeliveryRecord]:
    records, _ = load_operation_log(round_dir)
    found: list[DeliveryRecord] = []
    for record in records:
        if record.get("operation") != DELIVERY_OPERATION:
            continue
        details = _details(record)
        status = "sent" if record.get("status") == "passed" else "withheld" if record.get("status") == "skipped" else ""
        on = str(details.get("on", ""))
        sha256 = str(details.get("sha256", ""))
        # A hand-edited or malformed record is not a statement that something reached the student.
        if not status or not DATE_RE.match(on) or (sha256 and not SHA256_RE.match(sha256)):
            continue
        found.append(
            DeliveryRecord(
                status=status,
                on=on,
                sha256=sha256,
                artifacts=_artifacts(record),
                reason=str(details.get("reason", "")),
                channel=str(details.get("channel", "")),
            )
        )
    return found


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
    """One phrase for indexes: what the student received from this round, as far as it is recorded.

    Any send outweighs a withheld decision (the student has what was sent), and the latest send by
    its date counts. When the sent render came from other Markdown than the current
    `outputs/feedback_student.md`, the phrase says so: the student must not be held to text they
    never received.
    """

    records = delivery_records(round_dir)
    sent = [record for record in records if record.status == "sent"]
    if sent:
        latest = max(sent, key=lambda record: record.on)
        phrase = f"sent {latest.on}" + (f" ({latest.channel})" if latest.channel else "")
        sources = {render.pdf_sha256: render.source_sha256 for render in final_renders(round_dir)}
        source = sources.get(latest.sha256, "")
        feedback = round_dir / FEEDBACK_REL
        if not source:
            phrase += "; the sent file is not tied to outputs/feedback_student.md"
        elif feedback.is_file() and sha256_file(feedback) != source:
            phrase += "; an earlier version than the current outputs/feedback_student.md"
        return phrase
    if records:
        latest = max(records, key=lambda record: record.on)
        return f"withheld {latest.on}" + (f": {latest.reason}" if latest.reason else "")
    if final_renders(round_dir):
        return "rendered, delivery not recorded"
    return "delivery not recorded"


def round_delivery_lines(round_dir: Path) -> list[str]:
    """Every final render and delivery decision of one round, for case-doctor."""

    lines: list[str] = []
    records = delivery_records(round_dir)
    by_digest = {record.sha256: record for record in records if record.sha256}
    for render in {render.pdf_sha256: render for render in final_renders(round_dir)}.values():
        record = by_digest.get(render.pdf_sha256)
        name = render.artifacts[-1] if render.artifacts else "(pdf)"
        state = (
            f"{record.status} {record.on}" + (f" ({record.channel})" if record.channel else "")
            if record
            else "NOT RECORDED as sent or withheld"
        )
        lines.append(f"{name} sha256 {render.pdf_sha256[:12]} rendered {render.recorded_at}: {state}")
    rendered = {render.pdf_sha256 for render in final_renders(round_dir)}
    for record in records:
        if record.sha256 and record.sha256 in rendered:
            continue
        what = ", ".join(record.artifacts) or "no artifact"
        detail = f": {record.reason}" if record.reason else ""
        lines.append(f"{record.status} {record.on} ({what}){detail}")
    return lines
