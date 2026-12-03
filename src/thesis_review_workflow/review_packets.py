"""Shared helpers for role-specific review packet generation."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from thesis_review_workflow.cases import previous_round_ids
from thesis_review_workflow.claim_review_basis import CLAIM_REVIEW_BASIS_REL, validate_claim_review_basis_payload
from thesis_review_workflow.code_workspace import code_workspace_holds_code
from thesis_review_workflow.commands import repo_command_environment, resolve_repo_command
from thesis_review_workflow.delivery import round_delivery_summary
from thesis_review_workflow.evidence_capsules import EVIDENCE_CAPSULES_REL, validate_evidence_capsules_payload
from thesis_review_workflow.input_provenance import INPUT_PROVENANCE_REL
from thesis_review_workflow.operation_log import OPERATION_LOG_REL
from thesis_review_workflow.paths import is_safe_round_relative_path
from thesis_review_workflow.report_calibration import (
    REPORT_CALIBRATION_BASIS_REL,
    effective_reviewer_profile,
    is_report_calibration_source_path,
    report_calibration_source_paths,
    validate_report_calibration_artifact,
)
from thesis_review_workflow.review_materiality import (
    is_materiality_decision_path,
    unresolved_required_next_actions,
    validate_review_materiality_artifact,
)
from thesis_review_workflow.structured_evidence import (
    STRUCTURED_EVIDENCE_SCHEMAS,
    validate_structured_evidence_artifact,
)
from thesis_review_workflow.submission_bundle import (
    SUBMISSION_BUNDLE_VISIBILITY_REFS,
    render_submission_bundle_visibility_markdown,
    submission_bundle_visibility_lines,
)
from thesis_review_workflow.supervisor_reading_pass import SUPERVISOR_READING_PASS_REL
from thesis_review_workflow.theses_checker_summary import (
    THESES_CHECKER_SUMMARY_REL,
    validate_theses_checker_summary_artifact,
)
from thesis_review_workflow.theses_similarity import (
    THESES_SIMILARITY_ASSESSMENT_REL,
    THESES_SIMILARITY_EXTRACTED_TEXT_REL,
    THESES_SIMILARITY_INTAKE_REL,
    THESES_SIMILARITY_REPORT_REL,
    THESES_SIMILARITY_REVIEW_APPROVAL_REL,
    THESES_SIMILARITY_REVIEW_DRAFT_REL,
    THESES_SIMILARITY_REVIEW_REL,
)

SEMANTIC_MODEL = "gpt-6.2-astra"
SEMANTIC_REASONING = "xhigh"
MECHANICAL_MODEL = "gpt-6-luna"
MECHANICAL_REASONING = "high"

CASE_INPUTS = ("case.md",)
# Scopes of the closeout attestation a briefing check may judge by the attested record.
ATTESTED_SCOPES = frozenset({"case", "repo", "round"})
PROFILE_INPUTS = (
    "profiles/default.md",
    "profiles/local/default.md",
)
COMMON_CONSTRAINTS = (
    "Use only case-local or round-relative paths in notes and outputs.",
    "State missing, unavailable, or uninspected evidence as a limitation; do not infer failure from absence.",
    "Use confidence labels for important claims: [FAKT], [INTERPRETACE], [ODHAD], [NEOVERENO], [K RUCNI KONTROLE].",
    "Do not move private case inputs, generated outputs, or submitted code into tracked repository paths.",
)
SNAPSHOT_SOURCE_PATHS = (
    "work/current_evidence_snapshot.json",
    "work/code_workspace.md",
    "work/serena_roots.json",
    *SUBMISSION_BUNDLE_VISIBILITY_REFS,
    "outputs/github_code_intake.md",
    "outputs/oponent_podklady_revidovane.md",
    REPORT_CALIBRATION_BASIS_REL,
    THESES_CHECKER_SUMMARY_REL,
    "work/opponent_report_trace.json",
    "work/oponent_posudek_draft.md",
    "work/supervisor_report_feedback_history.json",
    "work/supervisor_report_trace.json",
    "work/vedouci_posudek_draft.md",
    "outputs/vedouci_posudek_revidovany.md",
    "work/supervisor_report_confirmation.json",
    THESES_SIMILARITY_REPORT_REL,
    THESES_SIMILARITY_EXTRACTED_TEXT_REL,
    THESES_SIMILARITY_INTAKE_REL,
    THESES_SIMILARITY_ASSESSMENT_REL,
    THESES_SIMILARITY_REVIEW_DRAFT_REL,
    THESES_SIMILARITY_REVIEW_REL,
    THESES_SIMILARITY_REVIEW_APPROVAL_REL,
    "work/reviews/supervisor_feedback_review.json",
    "work/reviews/opponent_materials_review.json",
    "work/reviews/opponent_report_review.json",
    "work/reviews/supervisor_report_review.json",
)
LATE_COMMUNICATION_PATHS = (
    "notes/operator-late-communications.md",
    "notes/late-communications.md",
    "notes/round-notes.md",
    "work/current_evidence_snapshot.json",
)
CODE_WORKSPACE_PATHS = (
    "work/code_workspace.md",
    "work/serena_roots.json",
    "work/code/.prepare-code-workspace-manifest.json",
)
QUANTITATIVE_CLAIMS_REL = "work/quantitative_claims.json"
COMMON_BRIEFING_SCHEMA_VERSION = "common-briefing-v1"
COMMON_BRIEFING_REL = "work/common_briefing.json"
REUSE_INDEX_REL = "work/reuse/reuse_index.json"
REUSABLE_HANDOFF_REFS = (
    COMMON_BRIEFING_REL,
    REUSE_INDEX_REL,
    EVIDENCE_CAPSULES_REL,
    CLAIM_REVIEW_BASIS_REL,
    REPORT_CALIBRATION_BASIS_REL,
    QUANTITATIVE_CLAIMS_REL,
)
COMMON_BRIEFING_BASE_INPUTS = (
    "notes/assignment.md",
    "notes/round-notes.md",
    "outputs/revision_diff.md",
    SUPERVISOR_READING_PASS_REL,
    "notes/supervisor-report-operator-input.md",
    "work/supervisor_report_feedback_history.json",
)
COMMON_BRIEFING_ADVISORY_ARTIFACTS = tuple(
    dict.fromkeys(
        (
            "work/assignment_coverage_agent.json",
            "work/evidence_requirements.json",
            "work/code_reproducibility.json",
            "work/quantitative_claims.json",
            "work/media_presence_inventory.jsonl",
            "work/figure_media/visual_inventory.jsonl",
            *SUBMISSION_BUNDLE_VISIBILITY_REFS,
            "work/code_workspace.md",
            "work/serena_roots.json",
            "outputs/github_code_intake.md",
            "outputs/code_consistency.md",
            "outputs/code_quality_review.md",
            "outputs/literature_citation_review.md",
            "outputs/figure_media_review.md",
            "outputs/typography_formal_review.md",
            "outputs/revision_diff.md",
            REPORT_CALIBRATION_BASIS_REL,
            THESES_CHECKER_SUMMARY_REL,
            "work/supervisor_report_trace.json",
            "work/vedouci_posudek_draft.md",
            "outputs/vedouci_posudek_revidovany.md",
            "work/supervisor_report_confirmation.json",
            "work/opponent_report_trace.json",
            "work/oponent_posudek_draft.md",
            "outputs/oponent_podklady_revidovane.md",
            REUSE_INDEX_REL,
            EVIDENCE_CAPSULES_REL,
            CLAIM_REVIEW_BASIS_REL,
            QUANTITATIVE_CLAIMS_REL,
        )
    )
)
RECORD_STATUSES = {"present", "missing", "invalid", "current"}
REPORT_CALIBRATION_SCOPES = {"opponent_report", "not_applicable"}
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class PacketRole:
    key: str
    title: str
    skill: str
    expected_output: str
    mission: str
    focus: tuple[str, ...]
    role_inputs: tuple[str, ...]
    constraints: tuple[str, ...]
    activation: str = "mandatory"
    activation_paths: tuple[str, ...] = ()
    model: str = SEMANTIC_MODEL
    reasoning: str = SEMANTIC_REASONING
    model_note: str = (
        f"Semantic reviewer role; keep on {SEMANTIC_MODEL}/{SEMANTIC_REASONING} unless the operator changes the policy."
    )
    activation_check: tuple[str, ...] = ()
    activation_workflow_profile: str | None = None
    agent_profile_id: str = ""


def agent_profile_metadata_lines(role: PacketRole) -> list[str]:
    return [f"Agent profile: `{role.agent_profile_id}`"] if role.agent_profile_id else []


def rel_status(
    round_dir: Path,
    rel_path: str,
    *,
    case_id: str | None = None,
    round_id: str | None = None,
    materiality_workflow_profile: str | None = None,
) -> str:
    path = round_dir / rel_path
    if not path.exists():
        return "missing"
    if is_materiality_decision_path(rel_path):
        errors = validate_review_materiality_artifact(
            round_dir,
            rel_path,
            case_id=case_id,
            round_id=round_id,
            workflow_profile=materiality_workflow_profile,
        )
        if errors:
            return "invalid"
    if rel_path == COMMON_BRIEFING_REL:
        errors = validate_common_briefing_artifact(round_dir, case_id=case_id, round_id=round_id)
        return "invalid" if errors else "current"
    if rel_path == EVIDENCE_CAPSULES_REL:
        errors = validate_json_artifact_payload(
            round_dir,
            rel_path,
            validate_evidence_capsules_payload,
            case_id=case_id,
            round_id=round_id,
        )
        return "invalid" if errors else "current"
    if rel_path == CLAIM_REVIEW_BASIS_REL:
        errors = validate_json_artifact_payload(
            round_dir,
            rel_path,
            validate_claim_review_basis_payload,
            case_id=case_id,
            round_id=round_id,
        )
        return "invalid" if errors else "current"
    if rel_path == REPORT_CALIBRATION_BASIS_REL:
        expected_profile_id: str | None = None
        expected_profile_sources: list[str] | None = None
        if case_id is not None:
            expected_profile_id, expected_profile_sources, profile_errors = effective_reviewer_profile(
                round_dir.parents[1] / "case.md",
                round_dir.parents[3],
            )
            if profile_errors:
                return "invalid"
        errors = validate_report_calibration_artifact(
            round_dir,
            case_id=case_id,
            round_id=round_id,
            expected_reviewer_profile_id=expected_profile_id,
            expected_profile_source_paths=expected_profile_sources,
        )
        return "invalid" if errors else "current"
    if rel_path == THESES_CHECKER_SUMMARY_REL:
        errors = validate_theses_checker_summary_artifact(
            round_dir,
            rel_path,
            case_id=case_id,
            round_id=round_id,
        )
        return "invalid" if errors else "current"
    if rel_path == REUSE_INDEX_REL:
        errors = validate_reuse_index_artifact(round_dir, case_id=case_id, round_id=round_id)
        return "invalid" if errors else "current"
    if rel_path in STRUCTURED_EVIDENCE_SCHEMAS:
        errors = validate_structured_evidence_artifact(round_dir, rel_path, case_id=case_id, round_id=round_id)
        if errors:
            return "invalid"
    return "present"


def validate_json_artifact_payload(
    round_dir: Path,
    rel_path: str,
    validator: object,
    *,
    case_id: str | None = None,
    round_id: str | None = None,
) -> list[str]:
    path = round_dir / rel_path
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return [f"{rel_path}: missing JSON artifact"]
    except OSError as exc:
        return [f"{rel_path}: cannot read JSON artifact: {exc}"]
    except json.JSONDecodeError as exc:
        return [f"{rel_path}: invalid JSON: {exc.msg}"]
    if not callable(validator):
        return [f"{rel_path}: validator is not callable"]
    result = validator(loaded, rel_path, round_dir=round_dir, case_id=case_id, round_id=round_id)
    return result if isinstance(result, list) else [f"{rel_path}: validator returned non-list result"]


def validate_reuse_index_artifact(
    round_dir: Path,
    *,
    case_id: str | None = None,
    round_id: str | None = None,
) -> list[str]:
    rel_path = REUSE_INDEX_REL
    path = round_dir / rel_path
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return [f"{rel_path}: missing reuse index"]
    except OSError as exc:
        return [f"{rel_path}: cannot read reuse index: {exc}"]
    except json.JSONDecodeError as exc:
        return [f"{rel_path}: invalid JSON: {exc.msg}"]
    if not isinstance(loaded, dict):
        return [f"{rel_path}: reuse index must be a JSON object"]
    errors: list[str] = []
    if loaded.get("schema_version") != "round-reuse-index-v1":
        errors.append(f"{rel_path}: schema_version must be round-reuse-index-v1")
    if case_id is not None and loaded.get("case_id") != case_id:
        errors.append(f"{rel_path}: case_id does not match requested case")
    if round_id is not None and loaded.get("round_id") != round_id:
        errors.append(f"{rel_path}: round_id does not match requested round")
    for field in ("generated_at", "producer"):
        if not isinstance(loaded.get(field), str) or not loaded[field]:
            errors.append(f"{rel_path}: {field} must be non-empty str")
    for field in ("current_source_fingerprints", "decisions", "limitations"):
        if not isinstance(loaded.get(field), list):
            errors.append(f"{rel_path}: {field} must be list")
    return errors


def existing_paths(
    round_dir: Path,
    rel_paths: tuple[str, ...],
    *,
    case_id: str | None = None,
    round_id: str | None = None,
    materiality_workflow_profile: str | None = None,
) -> list[str]:
    return [
        rel_path
        for rel_path in rel_paths
        if rel_status(
            round_dir,
            rel_path,
            case_id=case_id,
            round_id=round_id,
            materiality_workflow_profile=materiality_workflow_profile,
        )
        in {"present", "current"}
    ]


def top_level_paths(round_dir: Path, rel_dir: str, *, limit: int = 12) -> list[str]:
    directory = round_dir / rel_dir
    if not directory.is_dir():
        return []
    paths = sorted(path for path in directory.iterdir() if path.is_file() or (path.is_dir() and not path.is_symlink()))
    rendered: list[str] = []
    for path in paths[:limit]:
        suffix = "/" if path.is_dir() else ""
        rendered.append(f"{rel_dir}/{path.name}{suffix}")
    return rendered


def working_document_refs(round_dir: Path) -> list[str]:
    """The extract and change report of the round's newest working-document import.

    Newest is the last `working_document` record in the round's input provenance, the order
    `import-working-doc` appends in.
    """

    provenance = round_dir / INPUT_PROVENANCE_REL
    if not provenance.is_file():
        return []
    try:
        payload = json.loads(provenance.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return []
    items = payload.get("inputs", []) if isinstance(payload, dict) else []
    stored = [
        item["stored_ref"]
        for item in (items if isinstance(items, list) else [])
        if isinstance(item, dict) and item.get("role") == "working_document" and isinstance(item.get("stored_ref"), str)
    ]
    if not stored:
        return []
    stem = PurePosixPath(stored[-1]).stem
    refs = [f"extracted/{stem}.md", f"extracted/{stem}.changes.md"]
    return [ref for ref in refs if (round_dir / ref).is_file()]


def extracted_text_paths(round_dir: Path, *, limit: int = 8) -> list[str]:
    extracted = round_dir / "extracted"
    if not extracted.is_dir():
        return []
    paths = sorted(path for path in extracted.rglob("*.txt") if path.is_file())
    return working_document_refs(round_dir) + [path.relative_to(round_dir).as_posix() for path in paths[:limit]]


def path_list(lines: list[str]) -> str:
    if not lines:
        return "- none detected\n"
    return "".join(f"- `{line}`\n" for line in lines)


def text_list(lines: list[str]) -> str:
    if not lines:
        return "- none\n"
    return "".join(f"- {line}\n" for line in lines)


def status_list(
    round_dir: Path,
    paths: tuple[str, ...],
    *,
    case_id: str | None = None,
    round_id: str | None = None,
) -> str:
    return "".join(
        f"- `{rel_path}` ({rel_status(round_dir, rel_path, case_id=case_id, round_id=round_id)})\n"
        for rel_path in paths
    )


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def hash_status_list(
    round_dir: Path,
    paths: tuple[str, ...],
    *,
    case_id: str | None = None,
    round_id: str | None = None,
) -> str:
    lines: list[str] = []
    for rel_path in paths:
        status = rel_status(round_dir, rel_path, case_id=case_id, round_id=round_id)
        digest = sha256_file(round_dir / rel_path)
        hash_text = f", sha256={digest}" if digest else ""
        lines.append(f"- `{rel_path}` ({status}{hash_text})")
    return "\n".join(lines) + "\n"


def artifact_record(
    base_dir: Path,
    rel_path: str,
    *,
    case_id: str | None = None,
    round_id: str | None = None,
    materiality_workflow_profile: str | None = None,
    validate_round_artifact: bool = False,
) -> dict[str, str]:
    path = base_dir / rel_path
    if validate_round_artifact:
        status = rel_status(
            base_dir,
            rel_path,
            case_id=case_id,
            round_id=round_id,
            materiality_workflow_profile=materiality_workflow_profile,
        )
    else:
        status = "present" if path.exists() else "missing"
    record = {"path": rel_path, "status": status}
    digest = sha256_file(path)
    if digest:
        record["sha256"] = digest
    return record


def write_text_if_changed(path: Path, text: str) -> bool:
    if path.is_file() and path.read_text(encoding="utf-8") == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return True


def write_json_if_semantically_changed(path: Path, payload: dict[str, object], *, generated_at: str) -> bool:
    semantic_payload = dict(payload)
    semantic_payload.pop("generated_at", None)
    if path.is_file():
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            existing = None
        if isinstance(existing, dict):
            existing_semantic = dict(existing)
            existing_semantic.pop("generated_at", None)
            existing_generated_at = existing.get("generated_at")
            if (
                existing_semantic == semantic_payload
                and isinstance(existing_generated_at, str)
                and existing_generated_at
            ):
                return False
    writable = dict(payload)
    writable["generated_at"] = generated_at
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(writable, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return True


def materiality_artifact_paths(round_dir: Path) -> list[str]:
    root = round_dir / "work" / "review_materiality"
    if not root.is_dir():
        return []
    return [path.relative_to(round_dir).as_posix() for path in sorted(root.rglob("*.json")) if path.is_file()]


def context_handoff_records(round_dir: Path, *, case_id: str, round_id: str) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for rel_path, validator in (
        (EVIDENCE_CAPSULES_REL, validate_evidence_capsules_payload),
        (CLAIM_REVIEW_BASIS_REL, validate_claim_review_basis_payload),
    ):
        path = round_dir / rel_path
        record: dict[str, object] = {"path": rel_path, "status": "missing"}
        digest = sha256_file(path)
        if digest:
            record["sha256"] = digest
        if path.is_file():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                record["status"] = "invalid"
                record["errors"] = [f"invalid JSON: {exc}"]
            else:
                errors = validator(loaded, rel_path, round_dir=round_dir, case_id=case_id, round_id=round_id)
                record["status"] = "current" if not errors else "invalid"
                if errors:
                    record["errors"] = errors[:5]
        records.append(record)
    return records


def scoped_reusable_handoff_refs(*, exclude_refs: tuple[str, ...] = ()) -> tuple[str, ...]:
    excluded = set(exclude_refs)
    return tuple(rel_path for rel_path in REUSABLE_HANDOFF_REFS if rel_path not in excluded)


def scoped_common_briefing_refs(paths: tuple[str, ...], *, exclude_refs: tuple[str, ...] = ()) -> tuple[str, ...]:
    excluded = set(exclude_refs)
    return tuple(rel_path for rel_path in paths if rel_path not in excluded)


def reusable_handoff_refs_section(
    round_dir: Path,
    *,
    case_id: str,
    round_id: str,
    exclude_refs: tuple[str, ...] = (),
) -> str:
    lines = ["## Reusable Handoff Refs", ""]
    for rel_path in scoped_reusable_handoff_refs(exclude_refs=exclude_refs):
        record = artifact_record(round_dir, rel_path, case_id=case_id, round_id=round_id, validate_round_artifact=True)
        hash_text = f", sha256={record['sha256']}" if "sha256" in record else ""
        lines.append(f"- `{rel_path}` ({record['status']}{hash_text})")
    lines.extend(
        [
            "",
            "Use current common briefing, capsules, claim basis, reuse index, and structured handoffs before "
            "opening broad raw sources.",
            "",
        ]
    )
    return "\n".join(lines)


def has_code_evidence(round_dir: Path) -> bool:
    """Whether this round's code workspace carries code.

    Marker existence is not enough: `prepare-code-workspace` writes its report and its
    manifest even when it prepares nothing, so the markers alone report code on a round
    whose code has not been fetched. `code_workspace_holds_code` owns that question, and
    materiality asks it too, so the two cannot disagree about the workspace. They can still
    differ about an unprepared archive under `inputs/`, which `code_bearing_contract`
    deliberately treats as evidence through `agent_coverage.code_evidence_present` in order
    to nudge the operator into preparing it.
    """

    return code_workspace_holds_code(round_dir)


def check_passes(root: Path, args: tuple[str, ...], *, case_id: str, round_id: str) -> bool:
    if not root.is_dir():
        return False
    command_args = [item.format(case_id=case_id, round_id=round_id) for item in args]
    if case_id not in command_args and round_id not in command_args:
        command_args = [*command_args, case_id, round_id]
    completed = subprocess.run(
        resolve_repo_command(root, command_args),
        cwd=root,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=repo_command_environment(root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    return completed.returncode == 0


def role_is_active(
    round_dir: Path,
    role: PacketRole,
    *,
    case_id: str | None = None,
    round_id: str | None = None,
) -> bool:
    if role.activation == "mandatory":
        return True
    if role.activation == "code":
        return has_code_evidence(round_dir)
    if role.activation == "existing_artifact":
        paths = role.activation_paths or role.role_inputs
        return bool(
            existing_paths(
                round_dir,
                paths,
                case_id=case_id,
                round_id=round_id,
                materiality_workflow_profile=role.activation_workflow_profile,
            )
        )
    if role.activation == "existing_artifact_or_next_action":
        paths = role.activation_paths or role.role_inputs
        if existing_paths(
            round_dir,
            paths,
            case_id=case_id,
            round_id=round_id,
            materiality_workflow_profile=role.activation_workflow_profile,
        ):
            return True
        if case_id is None or round_id is None or role.activation_workflow_profile is None:
            return False
        actions, errors = unresolved_required_next_actions(
            round_dir,
            workflow_profile=role.activation_workflow_profile,
            case_id=case_id,
            round_id=round_id,
        )
        if errors:
            return False
        return any(action.get("role") == role.key for action in actions)
    if role.activation == "check":
        if case_id is None or round_id is None or not role.activation_check:
            return False
        return check_passes(round_dir.parents[3], role.activation_check, case_id=case_id, round_id=round_id)
    raise ValueError(f"Unknown packet activation mode: {role.activation}")


def prune_inactive_packets(
    packet_dir: Path,
    roles: tuple[PacketRole, ...],
    round_dir: Path,
    *,
    case_id: str,
    round_id: str,
) -> None:
    for role in roles:
        if role_is_active(round_dir, role, case_id=case_id, round_id=round_id):
            continue
        path = packet_dir / f"{role.key}.md"
        if path.is_file():
            path.unlink()


def generated_role_paths(
    roles: tuple[PacketRole, ...],
    round_dir: Path,
    *,
    case_id: str,
    round_id: str,
) -> list[str]:
    return [f"{role.key}.md" for role in roles if role_is_active(round_dir, role, case_id=case_id, round_id=round_id)]


def first_nonempty_lines(path: Path, *, limit: int = 5) -> list[str]:
    if not path.is_file():
        return []
    lines: list[str] = []
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line == "-":
            continue
        lines.append(line)
        if len(lines) >= limit:
            break
    return lines


def previous_feedback_index(round_dir: Path, *, limit: int = 8) -> list[str]:
    case_dir = round_dir.parents[1]
    current_round = round_dir.name
    rounds_dir = case_dir / "rounds"
    if not rounds_dir.is_dir():
        return []
    entries: list[str] = []
    # Only earlier rounds, the most recent first: a later round's feedback is not feedback the
    # student had before this one. Order is the documented lexical round order.
    for name in previous_round_ids(case_dir, current_round):
        if len(entries) >= limit:
            break
        candidate = rounds_dir / name
        feedback = candidate / "outputs" / "feedback_student.md"
        if feedback.is_file():
            entries.append(
                f"round `{candidate.name}`: `outputs/feedback_student.md` "
                f"(delivery: {round_delivery_summary(candidate)})"
            )
    return entries


def build_common_briefing_payload(
    case_id: str,
    round_id: str,
    round_dir: Path,
    *,
    workflow_profile: str | None = None,
) -> dict[str, object]:
    case_dir = round_dir.parents[1]
    repo_root = round_dir.parents[3]
    report_calibration_applicable = workflow_profile != "supervisor_report"
    excluded_refs = () if report_calibration_applicable else (REPORT_CALIBRATION_BASIS_REL,)
    report_calibration_sources = report_calibration_source_paths(round_dir) if report_calibration_applicable else ()
    review_records = tuple(
        path.relative_to(round_dir).as_posix()
        for path in sorted((round_dir / "work" / "reviews").glob("*.json"))
        if path.is_file()
    )
    materiality_refs = tuple(materiality_artifact_paths(round_dir))
    return {
        "schema_version": COMMON_BRIEFING_SCHEMA_VERSION,
        "case_id": case_id,
        "round_id": round_id,
        "workflow_profile": workflow_profile or "shared",
        "report_calibration_scope": "opponent_report" if report_calibration_applicable else "not_applicable",
        "common_constraints": list(COMMON_CONSTRAINTS),
        "common_inputs": [artifact_record(case_dir, rel_path) for rel_path in CASE_INPUTS],
        "reviewer_profile_inputs": [artifact_record(repo_root, rel_path) for rel_path in PROFILE_INPUTS],
        "base_inputs": [
            artifact_record(
                round_dir,
                rel_path,
                case_id=case_id,
                round_id=round_id,
                validate_round_artifact=True,
            )
            for rel_path in COMMON_BRIEFING_BASE_INPUTS
        ],
        "available_round_inputs": top_level_paths(round_dir, "inputs"),
        "available_round_notes": top_level_paths(round_dir, "notes"),
        "extracted_text_refs": extracted_text_paths(round_dir),
        "previous_feedback_refs": previous_feedback_index(round_dir),
        "submission_bundle_visibility": submission_bundle_visibility_lines(round_dir, include_absent=False),
        "report_calibration_sources": [
            artifact_record(round_dir, rel_path, case_id=case_id, round_id=round_id, validate_round_artifact=True)
            for rel_path in report_calibration_sources
        ],
        "prepared_code_roots": [
            artifact_record(round_dir, rel_path, case_id=case_id, round_id=round_id, validate_round_artifact=True)
            for rel_path in CODE_WORKSPACE_PATHS
        ],
        "snapshot_refs": [
            artifact_record(round_dir, rel_path, case_id=case_id, round_id=round_id, validate_round_artifact=True)
            for rel_path in (
                scoped_common_briefing_refs(SNAPSHOT_SOURCE_PATHS, exclude_refs=excluded_refs) + review_records
            )
        ],
        "materiality_refs": [
            artifact_record(
                round_dir,
                rel_path,
                case_id=case_id,
                round_id=round_id,
                validate_round_artifact=True,
            )
            for rel_path in materiality_refs
        ],
        "advisory_artifacts": [
            artifact_record(
                round_dir,
                rel_path,
                case_id=case_id,
                round_id=round_id,
                validate_round_artifact=True,
            )
            for rel_path in scoped_common_briefing_refs(COMMON_BRIEFING_ADVISORY_ARTIFACTS, exclude_refs=excluded_refs)
        ],
        "context_handoffs": context_handoff_records(round_dir, case_id=case_id, round_id=round_id),
        "open_full_artifact_triggers": [
            "missing_anchor",
            "contradiction",
            "p0_p1_verification",
            "grade_impact",
            "reviewer_challenge",
        ],
        "limitations": [],
    }


def write_common_briefing(
    case_id: str,
    round_id: str,
    generated_at: str,
    round_dir: Path,
    *,
    workflow_profile: str | None = None,
) -> Path:
    payload = build_common_briefing_payload(case_id, round_id, round_dir, workflow_profile=workflow_profile)
    path = round_dir / COMMON_BRIEFING_REL
    write_json_if_semantically_changed(path, payload, generated_at=generated_at)
    return path


def validate_common_briefing_artifact(
    round_dir: Path,
    *,
    case_id: str | None = None,
    round_id: str | None = None,
) -> list[str]:
    path = round_dir / COMMON_BRIEFING_REL
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return [f"{COMMON_BRIEFING_REL}: missing common briefing"]
    except OSError as exc:
        return [f"{COMMON_BRIEFING_REL}: cannot read common briefing: {exc}"]
    except json.JSONDecodeError as exc:
        return [f"{COMMON_BRIEFING_REL}: invalid JSON: {exc.msg}"]
    return validate_common_briefing_payload(
        loaded, COMMON_BRIEFING_REL, round_dir=round_dir, case_id=case_id, round_id=round_id
    )


def validate_common_briefing_payload(
    loaded: object,
    rel_path: str = COMMON_BRIEFING_REL,
    *,
    round_dir: Path | None = None,
    case_id: str | None = None,
    round_id: str | None = None,
    attested_hashes: dict[str, str] | None = None,
    attested_scopes: frozenset[str] = ATTESTED_SCOPES,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(loaded, dict):
        return [f"{rel_path}: common briefing must be a JSON object"]
    if loaded.get("schema_version") != COMMON_BRIEFING_SCHEMA_VERSION:
        errors.append(f"{rel_path}: schema_version must be {COMMON_BRIEFING_SCHEMA_VERSION}")
    if case_id is not None and loaded.get("case_id") != case_id:
        errors.append(f"{rel_path}: case_id does not match requested case")
    if round_id is not None and loaded.get("round_id") != round_id:
        errors.append(f"{rel_path}: round_id does not match requested round")
    for field in ("case_id", "round_id", "generated_at"):
        if not isinstance(loaded.get(field), str) or not loaded[field]:
            errors.append(f"{rel_path}: {field} must be non-empty str")
    workflow_profile = loaded.get("workflow_profile")
    if workflow_profile is not None and (not isinstance(workflow_profile, str) or not workflow_profile):
        errors.append(f"{rel_path}: workflow_profile must be non-empty str when present")
    report_calibration_scope = loaded.get("report_calibration_scope", "opponent_report")
    if report_calibration_scope not in REPORT_CALIBRATION_SCOPES:
        errors.append(f"{rel_path}: report_calibration_scope must be one of {sorted(REPORT_CALIBRATION_SCOPES)}")
    for field in (
        "common_constraints",
        "available_round_inputs",
        "available_round_notes",
        "extracted_text_refs",
        "previous_feedback_refs",
        "submission_bundle_visibility",
        "open_full_artifact_triggers",
        "limitations",
    ):
        _validate_string_list_field(loaded, field, f"{rel_path}: {field}", errors)
    attested_records = _attested_briefing_records(attested_hashes, attested_scopes)
    for field, base in (
        ("common_inputs", round_dir.parents[1] if round_dir is not None else None),
        ("reviewer_profile_inputs", round_dir.parents[3] if round_dir is not None else None),
        ("base_inputs", round_dir),
        ("report_calibration_sources", round_dir),
        ("prepared_code_roots", round_dir),
        ("snapshot_refs", round_dir),
        ("materiality_refs", round_dir),
        ("advisory_artifacts", round_dir),
        ("context_handoffs", round_dir),
    ):
        _validate_record_list(loaded.get(field), f"{rel_path}: {field}", base, errors, attested_records.get(field, {}))
    _require_attested_rows(loaded, rel_path, attested_records, errors)
    if report_calibration_scope == "not_applicable":
        _validate_report_calibration_absent(loaded, rel_path, errors)
    else:
        _validate_report_calibration_source_records(
            loaded.get("report_calibration_sources"),
            rel_path,
            round_dir,
            errors,
            attested_log=attested_records.get("report_calibration_sources"),
        )
    return errors


ATTESTED_BRIEFING_FIELDS = (
    ("common_inputs", "case", CASE_INPUTS),
    ("reviewer_profile_inputs", "repo", PROFILE_INPUTS),
    ("report_calibration_sources", "round", (OPERATION_LOG_REL.as_posix(),)),
)


def _require_attested_rows(
    loaded: dict[str, object], rel_path: str, attested_records: dict[str, dict[str, str | None]], errors: list[str]
) -> None:
    """An input present at closeout must keep its briefing row; dropping it would hide the input."""
    for field in ("common_inputs", "reviewer_profile_inputs"):
        rows = loaded.get(field)
        recorded = {row.get("path") for row in rows if isinstance(row, dict)} if isinstance(rows, list) else set()
        for path, digest in attested_records.get(field, {}).items():
            if digest is not None and path not in recorded:
                errors.append(f"{rel_path}: {field} lacks the record of {path} attested at closeout")


def _attested_briefing_records(
    attested_hashes: dict[str, str] | None, attested_scopes: frozenset[str]
) -> dict[str, dict[str, str | None]]:
    """Map the closeout's attested dependency keys onto briefing record paths, per judged scope."""
    if attested_hashes is None:
        return {}
    return {
        field: {path: attested_hashes.get(f"{scope}:{path}") for path in paths}
        for field, scope, paths in ATTESTED_BRIEFING_FIELDS
        if scope in attested_scopes
    }


def _validate_string_list_field(loaded: dict[str, object], field: str, prefix: str, errors: list[str]) -> None:
    value = loaded.get(field)
    if not isinstance(value, list):
        errors.append(f"{prefix} must be list")
        return
    for index, item in enumerate(value, start=1):
        if not isinstance(item, str):
            errors.append(f"{prefix} item {index}: item must be str")


def _validate_record_list(
    value: object, prefix: str, base_dir: Path | None, errors: list[str], attested_records: dict[str, str | None]
) -> None:
    if not isinstance(value, list):
        errors.append(f"{prefix} must be list")
        return
    for index, item in enumerate(value, start=1):
        item_prefix = f"{prefix} item {index}"
        if not isinstance(item, dict):
            errors.append(f"{item_prefix} must be object")
            continue
        path_value = item.get("path")
        status = item.get("status")
        if not isinstance(path_value, str) or not is_safe_round_relative_path(path_value):
            errors.append(f"{item_prefix}: path must be a safe relative path")
            continue
        if status not in RECORD_STATUSES:
            errors.append(f"{item_prefix}: status must be one of {sorted(RECORD_STATUSES)}")
        digest = item.get("sha256")
        if digest is not None and (not isinstance(digest, str) or not SHA256_RE.fullmatch(digest)):
            errors.append(f"{item_prefix}: sha256 must be a 64-character hex string when present")
        if path_value in attested_records:
            _check_record_against_attestation(item_prefix, path_value, status, digest, attested_records, errors)
        elif base_dir is not None:
            _check_record_against_disk(item_prefix, path_value, status, digest, base_dir, errors)


def _check_record_against_attestation(
    item_prefix: str,
    path_value: str,
    status: object,
    digest: object,
    attested_records: dict[str, str | None],
    errors: list[str],
) -> None:
    expected = attested_records[path_value]
    if digest != expected or (status == "missing") != (expected is None):
        errors.append(f"{item_prefix}: record differs from attested context for {path_value}")


def _check_record_against_disk(
    item_prefix: str, path_value: str, status: object, digest: object, base_dir: Path, errors: list[str]
) -> None:
    target = base_dir / path_value
    if status == "missing" and digest is not None:
        errors.append(f"{item_prefix}: missing records must not include sha256")
    elif status in {"present", "current"} and not target.is_file():
        errors.append(f"{item_prefix}: {status} records must point to an existing file")
    elif target.is_file():
        current = sha256_file(target)
        if digest is None:
            errors.append(f"{item_prefix}: existing file records must include sha256")
        elif current != digest:
            errors.append(f"{item_prefix}: sha256 is stale for {path_value}")


def _validate_report_calibration_source_records(
    value: object,
    rel_path: str,
    round_dir: Path | None,
    errors: list[str],
    *,
    attested_log: dict[str, str | None] | None,
) -> None:
    if not isinstance(value, list):
        return
    actual_paths: set[str] = set()
    log_path = OPERATION_LOG_REL.as_posix()
    for index, item in enumerate(value, start=1):
        if not isinstance(item, dict):
            continue
        path_value = item.get("path")
        if not isinstance(path_value, str):
            continue
        # The generated briefing includes a missing placeholder even when there was no log.
        if attested_log is not None and path_value == log_path and item.get("status") == "missing":
            continue
        actual_paths.add(path_value)
        if isinstance(path_value, str) and not is_report_calibration_source_path(path_value):
            errors.append(
                f"{rel_path}: report_calibration_sources item {index}: "
                "path is not a registered report calibration source"
            )
    if round_dir is None:
        return
    expected_paths = set(report_calibration_source_paths(round_dir))
    if attested_log is not None:
        # The log's presence is judged as attested at closeout, not as it is on disk now.
        if attested_log.get(log_path) is not None:
            expected_paths.add(log_path)
        else:
            expected_paths.discard(log_path)
    for path in sorted(expected_paths.difference(actual_paths)):
        errors.append(f"{rel_path}: report_calibration_sources missing current source {path}")
    for path in sorted(actual_paths.difference(expected_paths)):
        if is_report_calibration_source_path(path):
            errors.append(f"{rel_path}: report_calibration_sources includes stale or unavailable source {path}")


def _validate_report_calibration_absent(loaded: dict[str, object], rel_path: str, errors: list[str]) -> None:
    sources = loaded.get("report_calibration_sources")
    if isinstance(sources, list) and sources:
        errors.append(
            f"{rel_path}: report_calibration_sources must be empty when report_calibration_scope is not_applicable"
        )
    for field in ("report_calibration_sources", "snapshot_refs", "advisory_artifacts", "context_handoffs"):
        value = loaded.get(field)
        if not isinstance(value, list):
            continue
        for index, item in enumerate(value, start=1):
            if not isinstance(item, dict):
                continue
            if item.get("path") == REPORT_CALIBRATION_BASIS_REL:
                errors.append(
                    f"{rel_path}: {field} item {index}: "
                    f"{REPORT_CALIBRATION_BASIS_REL} is not applicable for this workflow"
                )


def current_evidence_snapshot_section(round_dir: Path, *, case_id: str, round_id: str) -> str:
    review_records = tuple(
        path.relative_to(round_dir).as_posix()
        for path in sorted((round_dir / "work" / "reviews").glob("*.json"))
        if path.is_file()
    )
    paths = SNAPSHOT_SOURCE_PATHS + review_records
    return "\n".join(
        [
            "## Current Evidence Snapshot",
            "",
            hash_status_list(round_dir, paths, case_id=case_id, round_id=round_id),
            "Markdown packets render this snapshot for orientation only. Readiness-critical hashes or freshness facts "
            "must come from `work/current_evidence_snapshot.json`, review records, manifests, traces, or other "
            "structured/hash-bound artifacts.",
            "",
        ]
    )


def omen_advisory_section(round_dir: Path) -> str:
    paths = (
        "work/current_evidence_snapshot.json",
        "work/code_quality_omen.md",
        "work/code_quality_omen.json",
    )
    return "\n".join(
        [
            "## Omen Advisory Static Analysis",
            "",
            "Omen advisory analysis can support code-quality reviewer confidence over prepared submitted-code roots, "
            "but it is not an operator prerequisite or a standalone verdict. Repo `pants run scripts:omen` "
            "deliberately ignores `cases/`; that privacy boundary does not forbid targeted case-local Omen "
            "CLI/MCP use.",
            status_list(round_dir, paths),
            "If Omen MCP returns zero files for a non-empty prepared code root, treat it as a tool/path limitation. "
            "If Omen was run, map its signals back to concrete code evidence and thesis defensibility before "
            "using them.",
            "",
        ]
    )


def report_calibration_basis_section(round_dir: Path, *, case_id: str, round_id: str) -> str:
    return "\n".join(
        [
            "## Report Calibration Basis",
            "",
            status_list(round_dir, (REPORT_CALIBRATION_BASIS_REL,), case_id=case_id, round_id=round_id),
            "Start from `work/report_calibration_basis.json` when present. If report calibration is applicable "
            "and the basis is missing, stale, or invalid, refresh it or record a typed limitation before "
            "downstream report trace, draft, export, or review work.",
            "",
            "Registered calibration source refs:",
            hash_status_list(round_dir, report_calibration_source_paths(round_dir), case_id=case_id, round_id=round_id),
            "These source refs are structural availability/hash inputs only. Do not infer reviewer preferences "
            "from free-form profile, note, or report prose in deterministic helpers.",
            "",
        ]
    )


def late_communications_section(round_dir: Path) -> str:
    return "\n".join(
        [
            "## Late Communications And Diagnostics",
            "",
            status_list(round_dir, LATE_COMMUNICATION_PATHS),
            "Use late-breaking notes only as references when they are case-local, registered, or registerable as "
            "supporting work artifacts.",
            "",
        ]
    )


def submission_bundle_visibility_section(round_dir: Path) -> str:
    rendered = render_submission_bundle_visibility_markdown(round_dir, include_absent=False)
    if not rendered:
        return ""
    return rendered + (
        "Use this inventory before opening raw submitted bundles. It distinguishes discovered nested candidates "
        "from direct round inputs that were materialized for the existing review-round workflow.\n"
    )


def materiality_next_actions_section(
    round_dir: Path,
    *,
    case_id: str,
    round_id: str,
    workflow_profile: str,
) -> str:
    actions, errors = unresolved_required_next_actions(
        round_dir,
        workflow_profile=workflow_profile,
        case_id=case_id,
        round_id=round_id,
    )
    lines = ["## Materiality Next Actions", ""]
    if errors:
        lines.extend(f"- invalid materiality index: {error}" for error in errors)
    elif not actions:
        lines.append("- none")
    else:
        for action in actions:
            role = action.get("role", "unknown")
            required = action.get("required_artifact_path", "unknown")
            command = action.get("command", "not recorded")
            reason = action.get("reason", "not recorded")
            state = action.get("state", "unknown")
            limitation = action.get("typed_limitation_scope", "not recorded")
            lines.append(f"- `{role}` [{state}] requires `{required}`: {reason}")
            lines.append(f"  Command/skill: {command}")
            lines.append(f"  Typed limitation scope if unavailable: `{limitation}`")
    lines.extend(
        [
            "",
            "Resolve required actions before synthesis/final readiness, or record a typed workflow limitation.",
            "",
        ]
    )
    return "\n".join(lines)


def _count_claim_values(claims: list[object], field: str) -> str:
    counts: dict[str, int] = {}
    for claim in claims:
        if not isinstance(claim, dict):
            continue
        value = claim.get(field)
        if isinstance(value, str) and value:
            counts[value] = counts.get(value, 0) + 1
    if not counts:
        return "none"
    return ", ".join(f"{key}={counts[key]}" for key in sorted(counts))


def quantitative_claims_handoff_section(
    round_dir: Path,
    *,
    case_id: str,
    round_id: str,
    limit: int = 8,
) -> str:
    lines = ["## Quantitative Claims Handoff", ""]
    path = round_dir / QUANTITATIVE_CLAIMS_REL
    if not path.is_file():
        lines.extend(
            [
                f"- `{QUANTITATIVE_CLAIMS_REL}` is missing.",
                "- If this packet belongs to the quantitative role, use it with the materiality next action to "
                "author the structured handoff.",
                "- If quantitative materiality is active, resolve the materiality next action before synthesis.",
                "",
            ]
        )
        return "\n".join(lines)

    errors = validate_structured_evidence_artifact(
        round_dir,
        QUANTITATIVE_CLAIMS_REL,
        case_id=case_id,
        round_id=round_id,
    )
    if errors:
        lines.extend(f"- invalid quantitative claims artifact: {error}" for error in errors)
        lines.append("")
        return "\n".join(lines)

    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        lines.extend([f"- cannot read `{QUANTITATIVE_CLAIMS_REL}`: {exc}", ""])
        return "\n".join(lines)
    claims = loaded.get("claims") if isinstance(loaded, dict) else None
    claim_list = claims if isinstance(claims, list) else []
    lines.extend(
        [
            f"- Artifact: `{QUANTITATIVE_CLAIMS_REL}` ({len(claim_list)} claim(s))",
            f"- Status counts: {_count_claim_values(claim_list, 'status')}",
            f"- Baseline counts: {_count_claim_values(claim_list, 'baseline_status')}",
            f"- Practical-context counts: {_count_claim_values(claim_list, 'practical_context')}",
            f"- Overclaim-risk counts: {_count_claim_values(claim_list, 'overclaim_risk')}",
            "",
        ]
    )
    if claim_list:
        lines.append("Claims:")
    for claim in claim_list[:limit]:
        if not isinstance(claim, dict):
            continue
        claim_id = str(claim.get("claim_id", "unknown")).strip() or "unknown"
        kind = str(claim.get("kind", "unknown")).strip() or "unknown"
        status = str(claim.get("status", "unknown")).strip() or "unknown"
        baseline = str(claim.get("baseline_status", "unknown")).strip() or "unknown"
        context = str(claim.get("practical_context", "unknown")).strip() or "unknown"
        overclaim = str(claim.get("overclaim_risk", "unknown")).strip() or "unknown"
        magnitude = str(claim.get("practical_magnitude", "")).strip()
        summary = str(claim.get("summary", "")).strip() or "No summary recorded."
        evidence_refs = claim.get("evidence_refs")
        if isinstance(evidence_refs, list):
            evidence = ", ".join(f"`{item}`" for item in evidence_refs if isinstance(item, str)) or "none"
        else:
            evidence = "none"
        lines.append(
            f"- `{claim_id}` {kind}/{status}, baseline={baseline}, practical_context={context}; "
            f"overclaim_risk={overclaim}; evidence: {evidence}; "
            f"magnitude: {magnitude or 'not recorded'}; summary: {summary}"
        )
    if len(claim_list) > limit:
        lines.append(f"- {len(claim_list) - limit} additional claim(s) omitted from packet.")
    lines.extend(
        [
            "",
            "Use this structured handoff first. Open raw result sections only to verify material claims, resolve "
            "contradictions, or calibrate wording.",
            "",
        ]
    )
    return "\n".join(lines)
