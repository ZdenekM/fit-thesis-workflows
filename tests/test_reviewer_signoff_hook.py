"""Exercise the advisory Claude sign-off hook with synthetic handbacks."""

import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest
from thesis_review_workflow.cli import write_review_approval
from thesis_review_workflow.review_approvals import APPROVAL_PROFILES
from thesis_review_workflow.review_manifest import MANIFEST_REL, minimal_manifest

REPO_ROOT = Path(__file__).resolve().parents[1]
HOOK = REPO_ROOT / ".claude/hooks/pre_tool_use_reviewer_signoff.py"
ROUND = Path("cases/demo/rounds/r1")
SIGNOFF = Path("work/reviews/signoffs/agent-1.json")
MESSAGE = "Reviewed the Czech draft. Příloha.\n"
FEEDBACK_AGENT = "thesis-supervisor-feedback-reviewer"


def handback(**overrides: object) -> dict:
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "SubagentHandback",
        "agent_id": "agent-1",
        "agent_type": FEEDBACK_AGENT,
        "session_id": "session-1",
        "tool_input": {"message": MESSAGE},
        **overrides,
    }


def run_hook(
    root: Path, payload: object, *, env_scope: bool = True, round_id: str = "r1", expected_error: bytes | None = None
) -> None:
    env = {"CLAUDE_PROJECT_DIR": str(root), "PYTHONPATH": str(REPO_ROOT / "src")}
    if env_scope:
        env.update(CLAUDE_REVIEW_CASE="demo", CLAUDE_REVIEW_ROUND=round_id)
    raw = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    result = subprocess.run([sys.executable, str(HOOK)], input=raw, capture_output=True, env=env, check=False)
    assert result.returncode == 0
    assert result.stdout == b""
    if expected_error is None:
        assert result.stderr == b""
    else:
        assert len(result.stderr.splitlines()) == 1
        assert expected_error in result.stderr


@pytest.mark.parametrize(
    ("name", "agent"),
    [
        ("supervisor-feedback", FEEDBACK_AGENT),
        ("supervisor-report", "thesis-supervisor-report-reviewer"),
        ("opponent-report-review", "thesis-opponent-report-reviewer"),
    ],
)
def test_handback_freezes_existing_files_and_message(tmp_path: Path, name: str, agent: str) -> None:
    profile = APPROVAL_PROFILES[name]
    round_dir = tmp_path / ROUND
    expected_hashes = {}
    for rel in (profile.reviewed_artifact_path, *profile.review_basis_candidates):
        source = round_dir / rel
        source.parent.mkdir(parents=True, exist_ok=True)
        body = f"{rel}\r\nNávrh.\r\n".encode("utf-8")
        source.write_bytes(body)
        expected_hashes[rel] = hashlib.sha256(body).hexdigest()

    run_hook(tmp_path, handback(agent_type=f"plugin:{agent}"))
    record = json.loads((round_dir / SIGNOFF).read_text(encoding="utf-8"))
    signed_at = record.pop("signed_at")
    assert datetime.strptime(signed_at, "%Y-%m-%dT%H:%M:%SZ").strftime("%Y-%m-%dT%H:%M:%SZ") == signed_at
    assert record == {
        "schema_version": "reviewer-signoff-v1",
        "agent_id": "agent-1",
        "agent_type": agent,
        "profile": name,
        "handback_sha256": hashlib.sha256(MESSAGE.encode("utf-8")).hexdigest(),
        "files": expected_hashes,
    }


def test_session_scope_selects_round_and_omits_absent_candidates(tmp_path: Path) -> None:
    scope = tmp_path / ".claude/hooks/review_scopes/session-1.json"
    scope.parent.mkdir(parents=True)
    scope.write_text(json.dumps({"case": "demo", "round": "r1"}), encoding="utf-8")
    (tmp_path / ROUND).mkdir(parents=True)
    run_hook(tmp_path, handback(), env_scope=False)
    record = json.loads((tmp_path / ROUND / SIGNOFF).read_text(encoding="utf-8"))
    assert record["files"] == {}


@pytest.mark.parametrize(
    "payload",
    [
        {key: value for key, value in handback().items() if key != "agent_id"},
        handback(agent_type="thesis-code-quality-reviewer"),
        handback(agent_type=""),
        handback(agent_id="../escape"),
        handback(tool_name="Read"),
        handback(tool_input={"message": None}),
    ],
)
def test_unrelated_or_malformed_payload_writes_nothing(tmp_path: Path, payload: object) -> None:
    (tmp_path / ROUND).mkdir(parents=True)
    run_hook(tmp_path, payload)
    assert list((tmp_path / ROUND).iterdir()) == []


@pytest.mark.parametrize(("payload", "error"), [(b"bad json", b"JSONDecodeError"), ([], b"AttributeError")])
def test_invalid_input_reports_error_and_allows_handback(tmp_path: Path, payload: object, error: bytes) -> None:
    (tmp_path / ROUND).mkdir(parents=True)
    run_hook(tmp_path, payload, expected_error=error)
    assert list((tmp_path / ROUND).iterdir()) == []


@pytest.mark.parametrize(("env_scope", "round_id"), [(False, "r1"), (True, ""), (True, "../r1")])
def test_absent_or_invalid_round_scope_writes_nothing(tmp_path: Path, env_scope: bool, round_id: str) -> None:
    (tmp_path / ROUND).mkdir(parents=True)
    run_hook(tmp_path, handback(), env_scope=env_scope, round_id=round_id)
    assert list(tmp_path.rglob("*.json")) == []


def symlink_or_skip(link: Path, target: Path, *, is_dir: bool) -> None:
    try:
        link.symlink_to(target, target_is_directory=is_dir)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"Cannot create test symlink: {exc}")


def test_cases_redirected_inside_repo_writes_nothing(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    symlink_or_skip(tmp_path / "cases", docs, is_dir=True)
    (tmp_path / ROUND).mkdir(parents=True)
    before = set(tmp_path.rglob("*"))

    run_hook(tmp_path, handback())

    assert set(tmp_path.rglob("*")) == before


def test_signoff_under_symlinked_cases_passes_approval_gate(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    cases = tmp_path / "external-cases"
    cases.mkdir()
    symlink_or_skip(repo / "cases", cases, is_dir=True)
    round_dir = repo / ROUND
    profile = APPROVAL_PROFILES["supervisor-feedback"]
    reviewed = profile.reviewed_artifact_path
    for rel in (reviewed, profile.review_basis_candidates[0]):
        source = round_dir / rel
        source.parent.mkdir(parents=True)
        source.write_text(rel, encoding="utf-8")

    run_hook(repo, handback())
    record = json.loads((round_dir / SIGNOFF).read_text(encoding="utf-8"))
    manifest = minimal_manifest("demo", "r1")
    manifest["helper_checks"] = [
        {
            "check": name,
            "status": "passed",
            "exit_code": 0,
            "checked_at": record["signed_at"],
            "target_artifacts": [reviewed],
            "target_sha256": {reviewed: record["files"][reviewed]},
        }
        for name in profile.required_checks
    ]
    (round_dir / MANIFEST_REL).write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(write_review_approval, "repo_root", lambda: repo)
    args = [
        "demo",
        "r1",
        "--profile",
        profile.profile,
        "--provider",
        "claude",
        "--run-id",
        "agent-1",
    ]
    for name in profile.required_checks:
        args.extend(["--check", name])
    assert write_review_approval.main(args) == 0
    approval = json.loads((round_dir / profile.approval_path).read_text(encoding="utf-8"))
    assert approval["reviewer_agent"] == record["agent_type"]
    assert approval["reviewed_artifact_sha256"] == record["files"][reviewed]


@pytest.mark.parametrize("redirect", [ROUND, ROUND / SIGNOFF.parent, ROUND / SIGNOFF])
def test_destination_confined_to_declared_round(tmp_path: Path, redirect: Path) -> None:
    outside = tmp_path / "docs" / redirect.name
    outside.parent.mkdir()
    link = tmp_path / redirect
    link.parent.mkdir(parents=True)
    is_dir = redirect != ROUND / SIGNOFF
    if is_dir:
        outside.mkdir()
    symlink_or_skip(link, outside, is_dir=is_dir)
    run_hook(tmp_path, handback())
    assert list((tmp_path / "docs").rglob("*.json")) == []


def test_failed_registry_import_allows_handback(tmp_path: Path) -> None:
    (tmp_path / ROUND).mkdir(parents=True)
    package = tmp_path / "src/thesis_review_workflow"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    run_hook(tmp_path, handback(), expected_error=b"ModuleNotFoundError")
    assert list((tmp_path / ROUND).iterdir()) == []


def test_failed_replacement_reports_error_and_cleans_up_temp_file(tmp_path: Path) -> None:
    destination = tmp_path / ROUND / SIGNOFF
    destination.mkdir(parents=True)
    run_hook(tmp_path, handback(), expected_error=b"Error")
    assert list(destination.parent.iterdir()) == [destination]
    assert destination.is_dir()


def test_settings_register_signoff_for_handback() -> None:
    settings = json.loads((REPO_ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    commands = [
        (entry["matcher"], hook["command"])
        for entry in settings["hooks"]["PreToolUse"]
        for hook in entry["hooks"]
        if HOOK.name in hook["command"]
    ]
    assert commands == [("SubagentHandback", f'python3 "${{CLAUDE_PROJECT_DIR}}/.claude/hooks/{HOOK.name}"')]
