#!/usr/bin/env python3
"""Freeze a Claude reviewer's artifact and basis hashes at SubagentHandback."""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone


def record_signoff() -> None:
    from pre_tool_use_write_guard import active_scope, normalize_agent_type, repo_root

    payload = json.load(sys.stdin.buffer)
    if payload.get("tool_name") != "SubagentHandback" or not payload.get("agent_id"):
        return
    root = repo_root()
    sys.path.insert(0, str(root / "src"))
    from thesis_review_workflow.ids import is_valid_id
    from thesis_review_workflow.review_approvals import (
        APPROVAL_PROFILES,
        REVIEWER_AGENT_ID_RE,
        REVIEWER_SIGNOFF_SCHEMA,
        sha256_file,
    )

    agent_id = payload["agent_id"]
    agent_type = normalize_agent_type(payload.get("agent_type", ""))
    if not REVIEWER_AGENT_ID_RE.fullmatch(agent_id) or not agent_type:
        return
    profile = next((p for p in APPROVAL_PROFILES.values() if p.claude_agent_type == agent_type), None)
    if profile is None:
        return
    message = payload["tool_input"]["message"]
    if not isinstance(message, str):
        return
    case, round_id = active_scope(root, payload.get("session_id", ""))
    if not is_valid_id(case) or not is_valid_id(round_id):
        return
    round_dir = root / "cases" / case / "rounds" / round_id
    destination = round_dir / "work" / "reviews" / "signoffs" / f"{agent_id}.json"
    # Compare against the declared directory, so redirecting the round itself
    # to another round or a tracked path also fails the containment check.
    if not round_dir.is_dir() or not destination.resolve().is_relative_to(round_dir):
        return

    record = {
        "schema_version": REVIEWER_SIGNOFF_SCHEMA,
        "agent_id": agent_id,
        "agent_type": agent_type,
        "profile": profile.profile,
        "signed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "handback_sha256": hashlib.sha256(message.encode("utf-8")).hexdigest(),
        "files": {
            rel: sha256_file(round_dir / rel)
            for rel in (profile.reviewed_artifact_path, *profile.review_basis_candidates)
            if (round_dir / rel).is_file()
        },
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        record_signoff()
    except Exception:
        # A missing or unreadable record is handled by the approval writer.
        # Even a failed workflow import must let the reviewer hand back.
        pass
