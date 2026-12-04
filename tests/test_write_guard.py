"""Contract tests for the Claude reviewer write-boundary PreToolUse guard."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
GUARD = REPO_ROOT / ".claude" / "hooks" / "pre_tool_use_write_guard.py"
CANARY = "thesis-code-quality-reviewer"
OWNED = "cases/demo/rounds/r1/outputs/code_quality_review.md"

# The first case-scoped role: a `Case kind: topic-proposal` case has no rounds.
CASE_SCOPED = "thesis-assignment-reviewer"
CASE_OWNED = "cases/demo/work/reviews/assignment_review_bp.md"
# A spawned subagent's hook payload carries its parent session's id.
SESSION = "sess-1"


def _denies(payload: dict | str, root: Path = REPO_ROOT, extra_env: dict | None = None, scope: bool = True) -> bool:
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    env = {"CLAUDE_PROJECT_DIR": str(root), "PATH": ""}
    if scope:
        # The parent exports the active case/round when launching a reviewer;
        # the guard fails closed without it. Tests supply demo/r1 by default.
        env["CLAUDE_REVIEW_CASE"] = "demo"
        env["CLAUDE_REVIEW_ROUND"] = "r1"
    if extra_env:
        env.update(extra_env)
    result = subprocess.run(
        [sys.executable, str(GUARD)],
        input=raw,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert result.returncode == 0
    return '"permissionDecision": "deny"' in result.stdout


def _reviewer(tool: str, path: str | None = None, agent_type: str = CANARY) -> dict:
    payload: dict = {
        "agent_type": agent_type,
        "agent_id": "abc",
        "session_id": SESSION,
        "tool_name": tool,
        "tool_input": {},
    }
    if path is not None:
        field = "notebook_path" if tool == "NotebookEdit" else "file_path"
        payload["tool_input"][field] = path
    return payload


def _abs(rel: str) -> str:
    return str(REPO_ROOT / rel)


def _scope_file(root: Path, payload: object, session: str = SESSION) -> Path:
    path = root / ".claude" / "hooks" / "review_scopes" / f"{session}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(payload if isinstance(payload, str) else json.dumps(payload), encoding="utf-8")
    return path


def _guard_root(tmp_path: Path) -> Path:
    """A repo root carrying the real policy, so only the scope source varies."""

    root = tmp_path / "repo"
    (root / ".claude" / "hooks").mkdir(parents=True)
    (root / ".claude" / "hooks" / "reviewer_write_policy.json").write_text(
        (REPO_ROOT / ".claude" / "hooks" / "reviewer_write_policy.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    return root


def test_parent_is_never_constrained() -> None:
    # No agent_id => main/parent session, even if agent_type is present
    # (claude --agent gives the main thread an agent_type).
    assert not _denies({"tool_name": "Edit", "tool_input": {"file_path": _abs("AGENTS.md")}})
    assert not _denies({"agent_type": CANARY, "tool_name": "Edit", "tool_input": {"file_path": _abs("AGENTS.md")}})


def test_non_reviewer_subagent_is_not_constrained() -> None:
    assert not _denies(
        {
            "agent_type": "general-purpose",
            "agent_id": "abc",
            "tool_name": "Edit",
            "tool_input": {"file_path": _abs("src/thesis_review_workflow/x.py")},
        }
    )


def test_reviewer_may_write_only_its_owned_output() -> None:
    assert not _denies(_reviewer("Write", _abs(OWNED)))


def test_reviewer_may_not_write_sibling_or_other_role_outputs() -> None:
    assert _denies(_reviewer("Write", _abs("cases/demo/rounds/r1/outputs/feedback_student.md")))
    assert _denies(_reviewer("Write", _abs("cases/demo/rounds/r1/work/reviews/x_review.json")))


def test_reviewer_may_not_write_tracked_or_outside_paths() -> None:
    assert _denies(_reviewer("Edit", _abs("AGENTS.md")))
    assert _denies(_reviewer("Write", _abs("src/thesis_review_workflow/x.py")))
    assert _denies(_reviewer("Write", "/tmp/evil.txt"))
    assert _denies(_reviewer("NotebookEdit", _abs("docs/x.ipynb")))


def test_reviewer_cannot_escape_via_parent_refs() -> None:
    assert _denies(_reviewer("Write", _abs("cases/demo/rounds/r1/outputs/../../../../AGENTS.md")))


def test_reviewer_may_not_use_shell_spawn_network_or_mcp_tools() -> None:
    for tool in ("Bash", "Agent", "WebFetch", "WebSearch", "mcp__filesystem__write_file"):
        assert _denies({"agent_type": CANARY, "agent_id": "abc", "tool_name": tool, "tool_input": {}}), tool


def test_reviewer_may_hand_its_report_back_to_the_parent() -> None:
    """Denying the handback looped the reviewer and left the parent with no report."""

    for agent_type in (CANARY, CASE_SCOPED, "thesis-text-reviewer"):
        payload = _reviewer("SubagentHandback", agent_type=agent_type)
        payload["tool_input"] = {"message": "findings written to the owned output"}
        assert not _denies(payload), agent_type


def test_other_harness_tools_still_fail_closed_for_a_reviewer() -> None:
    # Only the handback is admitted; anything else, including look-alike names,
    # stays on the deny path until it is shown to write nothing.
    for tool in ("TodoWrite", "ToolSearch", "Skill", "SubagentHandbackX", "subagenthandback"):
        assert _denies(_reviewer(tool)), tool


def test_write_guard_is_wired_as_catch_all() -> None:
    # The guard must be dispatched for every tool (so Agent/MCP writes cannot
    # bypass it); a narrow matcher would silently let them through.
    settings = json.loads((REPO_ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    entries = settings["hooks"]["PreToolUse"]
    guard_entries = [
        e for e in entries if any("pre_tool_use_write_guard.py" in h.get("command", "") for h in e.get("hooks", []))
    ]
    assert len(guard_entries) == 1, "expected exactly one write-guard PreToolUse entry"
    assert guard_entries[0].get("matcher", "") in {"*", ""}, "write guard must use a catch-all matcher"


def test_reviewer_read_tools_are_allowed() -> None:
    for tool in ("Read", "Grep", "Glob"):
        assert not _denies({"agent_type": CANARY, "agent_id": "abc", "tool_name": tool, "tool_input": {}}), tool


def test_reviewer_write_without_path_fails_closed() -> None:
    assert _denies(_reviewer("Write", None))


def test_active_case_round_scope_confines_cross_case_writes() -> None:
    # When the parent exports the active case/round (as B3 will), a reviewer may
    # write only within that case and round, not another student's case.
    scope = {"CLAUDE_REVIEW_CASE": "demo", "CLAUDE_REVIEW_ROUND": "r1"}
    assert not _denies(_reviewer("Write", _abs(OWNED)), extra_env=scope)
    assert _denies(
        _reviewer("Write", _abs("cases/other-student/rounds/r1/outputs/code_quality_review.md")), extra_env=scope
    )
    assert _denies(_reviewer("Write", _abs("cases/demo/rounds/r9/outputs/code_quality_review.md")), extra_env=scope)


def test_final_reviewer_may_write_output_but_not_parent_mediated_approval() -> None:
    # Under the parent-mediated protocol a Claude final reviewer writes only its
    # analysis output; the hash-bound approval record is written by the parent,
    # so the reviewer's own attempt to write it is denied.
    reviewer = "thesis-supervisor-feedback-reviewer"

    def payload(rel: str) -> dict:
        return {"agent_type": reviewer, "agent_id": "x", "tool_name": "Write", "tool_input": {"file_path": _abs(rel)}}

    assert not _denies(payload("cases/demo/rounds/r1/outputs/feedback_student.md"))
    assert _denies(payload("cases/demo/rounds/r1/work/reviews/supervisor_feedback_review.json"))


def test_reviewer_write_without_active_scope_fails_closed(tmp_path: Path) -> None:
    # No CLAUDE_REVIEW_CASE/ROUND exported and no declared scope file -> the guard
    # cannot confine the write to the active student's round, so even an
    # owned-output write is denied. An isolated root is required rather than
    # REPO_ROOT: a developer's own `.claude/hooks/review_scopes/` file would
    # otherwise decide whether this test tests anything.
    root = _guard_root(tmp_path)
    assert _denies(_reviewer("Write", str(root / OWNED)), root=root, scope=False)


def test_malformed_input_fails_closed() -> None:
    assert _denies("this is not json")


def test_orphan_adapter_absent_from_policy_fails_closed(tmp_path: Path) -> None:
    # A Claude adapter that exists on disk but is not covered by the policy must
    # not run unconstrained: the guard denies rather than treating it as a
    # non-reviewer.
    (tmp_path / ".claude" / "agents").mkdir(parents=True)
    (tmp_path / ".claude" / "agents" / "orphan.md").write_text("---\nname: orphan\n---\nbody\n", encoding="utf-8")
    (tmp_path / ".claude" / "hooks").mkdir(parents=True)
    (tmp_path / ".claude" / "hooks" / "reviewer_write_policy.json").write_text("{}\n", encoding="utf-8")
    payload = {
        "agent_type": "orphan",
        "agent_id": "x",
        "tool_name": "Write",
        "tool_input": {"file_path": str(tmp_path / "AGENTS.md")},
    }
    assert _denies(payload, root=tmp_path)


def test_missing_policy_fails_closed_for_reviewer_writes(tmp_path: Path) -> None:
    # Point the guard at a project dir with no policy file: a subagent write
    # must be denied rather than silently allowed.
    assert _denies(
        _reviewer("Write", str(tmp_path / "cases/demo/rounds/r1/outputs/code_quality_review.md")), root=tmp_path
    )


def _case_reviewer(path: str) -> dict:
    return _reviewer("Write", path, agent_type=CASE_SCOPED)


def test_a_case_scoped_reviewer_may_write_its_owned_case_path() -> None:
    assert not _denies(_case_reviewer(_abs(CASE_OWNED)))


def test_a_case_scoped_reviewer_is_confined_to_the_active_case() -> None:
    assert _denies(_case_reviewer(_abs("cases/other/work/reviews/assignment_review_bp.md")))


def test_a_case_scoped_reviewer_may_not_write_outside_its_policy() -> None:
    assert _denies(_case_reviewer(_abs("cases/demo/work/reviews/assignment_approval_bp.json")))
    assert _denies(_case_reviewer(_abs("cases/demo/outputs/assignment_formal_bp.md")))


def test_a_case_scoped_reviewer_may_not_write_tracked_paths() -> None:
    assert _denies(_case_reviewer(_abs("AGENTS.md")))
    assert _denies(_case_reviewer(_abs("docs/assignment-authoring.md")))


def test_a_case_scoped_reviewer_needs_no_round_but_still_needs_a_case(tmp_path: Path) -> None:
    assert not _denies(_case_reviewer(_abs(CASE_OWNED)), extra_env={"CLAUDE_REVIEW_ROUND": ""})
    # Isolated, for the same reason as above: no environment AND no scope file.
    root = _guard_root(tmp_path)
    assert _denies(_case_reviewer(str(root / CASE_OWNED)), root=root, scope=False)


def test_a_round_scoped_reviewer_is_not_widened_by_a_missing_round() -> None:
    """Inferring case scope from an unset round variable would widen every round reviewer."""

    assert _denies(_reviewer("Write", _abs("cases/demo/outputs/code_quality_review.md")))
    assert _denies(
        _reviewer("Write", _abs("cases/demo/outputs/code_quality_review.md")),
        extra_env={"CLAUDE_REVIEW_ROUND": ""},
    )
    assert _denies(_reviewer("Write", _abs(OWNED)), extra_env={"CLAUDE_REVIEW_ROUND": ""})


def _symlink_or_skip(link: Path, target: Path, *, is_dir: bool = False) -> None:
    try:
        link.symlink_to(target, target_is_directory=is_dir)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"Cannot create test symlink: {exc}")


def test_a_case_scoped_reviewer_cannot_escape_through_a_redirected_root(tmp_path: Path) -> None:
    """A reviewer creates NEW files, so a tracked-path check would never see this."""

    root = tmp_path / "repo"
    (root / ".claude" / "hooks").mkdir(parents=True)
    (root / ".claude" / "hooks" / "reviewer_write_policy.json").write_text(
        json.dumps({CASE_SCOPED: {"scope": "case", "writes": ["work/reviews/assignment_review_*.md"]}}),
        encoding="utf-8",
    )
    (root / ".claude" / "agents").mkdir(parents=True)
    (root / ".claude" / "agents" / f"{CASE_SCOPED}.md").write_text("adapter\n", encoding="utf-8")
    outside = root / "docs" / "demo"
    (outside / "work" / "reviews").mkdir(parents=True)
    _symlink_or_skip(root / "cases", root / "docs", is_dir=True)

    target = root / "cases" / "demo" / "work" / "reviews" / "assignment_review_bp.md"
    assert _denies(_case_reviewer(str(target)), root=root)


def test_a_case_scoped_reviewer_cannot_escape_through_a_redirected_case(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    (root / ".claude" / "hooks").mkdir(parents=True)
    (root / ".claude" / "hooks" / "reviewer_write_policy.json").write_text(
        json.dumps({CASE_SCOPED: {"scope": "case", "writes": ["work/reviews/assignment_review_*.md"]}}),
        encoding="utf-8",
    )
    (root / ".claude" / "agents").mkdir(parents=True)
    (root / ".claude" / "agents" / f"{CASE_SCOPED}.md").write_text("adapter\n", encoding="utf-8")
    (root / "cases").mkdir()
    outside = root / "docs" / "demo"
    (outside / "work" / "reviews").mkdir(parents=True)
    _symlink_or_skip(root / "cases" / "demo", outside, is_dir=True)

    target = root / "cases" / "demo" / "work" / "reviews" / "assignment_review_bp.md"
    assert _denies(_case_reviewer(str(target)), root=root)


def test_a_policy_entry_in_the_old_flat_shape_fails_closed(tmp_path: Path) -> None:
    """The scope is required, so a pre-migration policy denies rather than defaulting."""

    root = tmp_path / "repo"
    (root / ".claude" / "hooks").mkdir(parents=True)
    (root / ".claude" / "hooks" / "reviewer_write_policy.json").write_text(
        json.dumps({CANARY: ["outputs/code_quality_review.md"]}), encoding="utf-8"
    )
    assert _denies(_reviewer("Write", str(root / OWNED)), root=root)


def test_a_case_scoped_reviewer_cannot_escape_through_a_dangling_link(tmp_path: Path) -> None:
    """A destination that does not exist yet still resolves through its link."""

    root = tmp_path / "repo"
    (root / ".claude" / "hooks").mkdir(parents=True)
    (root / ".claude" / "hooks" / "reviewer_write_policy.json").write_text(
        json.dumps({CASE_SCOPED: {"scope": "case", "writes": ["work/reviews/assignment_review_*.md"]}}),
        encoding="utf-8",
    )
    (root / ".claude" / "agents").mkdir(parents=True)
    (root / ".claude" / "agents" / f"{CASE_SCOPED}.md").write_text("adapter\n", encoding="utf-8")
    reviews = root / "cases" / "demo" / "work" / "reviews"
    reviews.mkdir(parents=True)
    (root / "docs").mkdir()
    target = reviews / "assignment_review_bp.md"
    _symlink_or_skip(target, root / "docs" / "leak.md")

    assert _denies(_case_reviewer(str(target)), root=root)
    assert not (root / "docs" / "leak.md").exists()


def test_a_declared_scope_file_grants_the_same_boundary_as_the_environment(tmp_path: Path) -> None:
    """A session cannot set its own env, so the parent declares the scope in a file.

    Without this the reviewer completed a whole review and only then discovered
    it could not save its findings.
    """

    root = _guard_root(tmp_path)
    _scope_file(root, {"case": "demo", "round": "r1"})
    assert not _denies(_reviewer("Write", str(root / OWNED)), root=root, scope=False)
    assert not _denies(_reviewer("Write", str(root / CASE_OWNED), agent_type=CASE_SCOPED), root=root, scope=False)


def test_a_declared_scope_confines_to_its_case_exactly_like_the_environment(tmp_path: Path) -> None:
    root = _guard_root(tmp_path)
    _scope_file(root, {"case": "demo", "round": "r1"})
    other = "cases/other/rounds/r1/outputs/code_quality_review.md"
    assert _denies(_reviewer("Write", str(root / other)), root=root, scope=False)


def test_the_environment_wins_over_a_declared_scope(tmp_path: Path) -> None:
    """A session launched with the variables keeps behaving exactly as before."""

    root = _guard_root(tmp_path)
    _scope_file(root, {"case": "other", "round": "r1"})
    assert not _denies(
        _reviewer("Write", str(root / OWNED)),
        root=root,
        extra_env={"CLAUDE_REVIEW_CASE": "demo", "CLAUDE_REVIEW_ROUND": "r1"},
        scope=False,
    )


def test_a_reviewer_may_not_write_the_scope_file_that_bounds_it(tmp_path: Path) -> None:
    """Self-widening is the one thing the fallback must not make possible."""

    root = _guard_root(tmp_path)
    scope_path = str(_scope_file(root, {"case": "demo", "round": "r1"}))
    assert _denies(_reviewer("Write", scope_path), root=root, scope=False)
    assert _denies(_reviewer("Edit", scope_path, agent_type=CASE_SCOPED), root=root, scope=False)


def test_a_malformed_or_empty_declared_scope_fails_closed(tmp_path: Path) -> None:
    for payload in ("{not json", {}, {"case": ""}, {"case": 7}, [], {"round": "r1"}):
        root = _guard_root(tmp_path / f"c{abs(hash(str(payload)))}")
        _scope_file(root, payload)
        assert _denies(_reviewer("Write", str(root / OWNED)), root=root, scope=False), payload


def test_a_declared_scope_may_not_carry_a_path_separator(tmp_path: Path) -> None:
    """`../other` in a declared segment would reach into another case."""

    for payload in (
        {"case": "demo/rounds/r1", "round": "r1"},
        {"case": "demo", "round": "../other"},
        {"case": "..", "round": "r1"},
    ):
        root = _guard_root(tmp_path / f"s{abs(hash(str(payload)))}")
        _scope_file(root, payload)
        assert _denies(_reviewer("Write", str(root / OWNED)), root=root, scope=False), payload


def test_a_round_scoped_reviewer_still_needs_a_round_in_the_declared_scope(tmp_path: Path) -> None:
    root = _guard_root(tmp_path)
    _scope_file(root, {"case": "demo", "round": ""})
    assert _denies(_reviewer("Write", str(root / OWNED)), root=root, scope=False)
    # ... while a case-scoped role needs no round, the same asymmetry as the env path.
    assert not _denies(_reviewer("Write", str(root / CASE_OWNED), agent_type=CASE_SCOPED), root=root, scope=False)


def test_a_declared_scope_belongs_to_the_session_that_declared_it(tmp_path: Path) -> None:
    """A parallel session on another case must not grant, replace or clear this one's scope."""

    root = _guard_root(tmp_path)
    _scope_file(root, {"case": "demo", "round": "r1"}, session="other-session")
    assert _denies(_reviewer("Write", str(root / OWNED)), root=root, scope=False)

    _scope_file(root, {"case": "demo", "round": "r1"})
    _scope_file(root, {"case": "other", "round": "r1"}, session="other-session")
    assert not _denies(_reviewer("Write", str(root / OWNED)), root=root, scope=False)


def test_a_missing_or_unsafe_session_id_finds_no_declared_scope(tmp_path: Path) -> None:
    root = _guard_root(tmp_path)
    _scope_file(root, {"case": "demo", "round": "r1"})
    _scope_file(root, {"case": "demo", "round": "r1"}, session="None")
    for session_id in (None, "", "../sess-1", "sess-1/../sess-1", "sess 1", "sess-1\n"):
        payload = _reviewer("Write", str(root / OWNED))
        if session_id is None:
            del payload["session_id"]
        else:
            payload["session_id"] = session_id
        assert _denies(payload, root=root, scope=False), session_id
    # A JSON null must not turn into the literal session id "None".
    payload = _reviewer("Write", str(root / OWNED))
    payload["session_id"] = None
    assert _denies(payload, root=root, scope=False)


def test_a_missing_scope_names_the_session_in_the_denial(tmp_path: Path) -> None:
    root = _guard_root(tmp_path)
    raw = json.dumps(_reviewer("Write", str(root / OWNED)))
    result = subprocess.run(
        [sys.executable, str(GUARD)],
        input=raw,
        capture_output=True,
        text=True,
        env={"CLAUDE_PROJECT_DIR": str(root), "PATH": ""},
        check=False,
    )
    assert "no review scope" in result.stdout and f"{SESSION}.json" in result.stdout


def test_the_scope_command_and_the_guard_agree_on_the_file(tmp_path: Path, monkeypatch) -> None:
    """Drift between the two would bring back a review denied only at its last write."""

    from thesis_review_workflow.cli import set_review_scope

    root = _guard_root(tmp_path)
    (root / "cases" / "demo" / "rounds" / "r1").mkdir(parents=True)
    monkeypatch.setattr(set_review_scope, "repo_root", lambda: root)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SESSION)
    assert set_review_scope.main(["demo", "r1"]) == 0
    assert not _denies(_reviewer("Write", str(root / OWNED)), root=root, scope=False)
    assert set_review_scope.main(["--clear"]) == 0
    assert _denies(_reviewer("Write", str(root / OWNED)), root=root, scope=False)
