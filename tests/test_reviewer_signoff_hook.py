"""Exercise the advisory Claude sign-off hook with synthetic handbacks."""

import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest
from thesis_review_workflow.review_approvals import APPROVAL_PROFILES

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


def run_hook(root: Path, payload: object, *, env_scope: bool = True, round_id: str = "r1") -> None:
    env = {"CLAUDE_PROJECT_DIR": str(root), "PYTHONPATH": str(REPO_ROOT / "src")}
    if env_scope:
        env.update(CLAUDE_REVIEW_CASE="demo", CLAUDE_REVIEW_ROUND=round_id)
    raw = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    result = subprocess.run([sys.executable, str(HOOK)], input=raw, capture_output=True, env=env, check=False)
    assert (result.returncode, result.stdout, result.stderr) == (0, b"", b"")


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
        b"bad json",
        [],
    ],
)
def test_unrelated_or_malformed_payload_writes_nothing(tmp_path: Path, payload: object) -> None:
    (tmp_path / ROUND).mkdir(parents=True)
    run_hook(tmp_path, payload)
    assert list((tmp_path / ROUND).iterdir()) == []


@pytest.mark.parametrize(("env_scope", "round_id"), [(False, "r1"), (True, ""), (True, "../r1")])
def test_absent_or_invalid_round_scope_writes_nothing(tmp_path: Path, env_scope: bool, round_id: str) -> None:
    (tmp_path / ROUND).mkdir(parents=True)
    run_hook(tmp_path, handback(), env_scope=env_scope, round_id=round_id)
    assert list(tmp_path.rglob("*.json")) == []


@pytest.mark.parametrize("redirect", [ROUND, ROUND / SIGNOFF.parent, ROUND / SIGNOFF])
def test_destination_confined_to_declared_round(tmp_path: Path, redirect: Path) -> None:
    outside = tmp_path / "docs" / redirect.name
    outside.parent.mkdir()
    link = tmp_path / redirect
    link.parent.mkdir(parents=True)
    is_dir = redirect != ROUND / SIGNOFF
    if is_dir:
        outside.mkdir()
    link.symlink_to(outside, target_is_directory=is_dir)
    run_hook(tmp_path, handback())
    assert list((tmp_path / "docs").rglob("*.json")) == []


def test_failed_registry_import_allows_handback(tmp_path: Path) -> None:
    (tmp_path / ROUND).mkdir(parents=True)
    package = tmp_path / "src/thesis_review_workflow"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    run_hook(tmp_path, handback())
    assert list((tmp_path / ROUND).iterdir()) == []


def test_settings_register_signoff_for_handback() -> None:
    settings = json.loads((REPO_ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    commands = [
        (entry["matcher"], hook["command"])
        for entry in settings["hooks"]["PreToolUse"]
        for hook in entry["hooks"]
        if HOOK.name in hook["command"]
    ]
    assert commands == [("SubagentHandback", f'python3 "${{CLAUDE_PROJECT_DIR}}/.claude/hooks/{HOOK.name}"')]
