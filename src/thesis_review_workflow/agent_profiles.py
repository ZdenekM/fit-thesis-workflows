"""Registry for repo-local thesis workflow Codex agent role profiles."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

RouteStatus = Literal["profile", "parent-owned", "deferred"]
Provider = Literal["codex", "claude"]
# Providers that can incarnate a spawnable reviewer role. A role's ``providers``
# tuple is declarative capability, not execution: it says which provider adapters
# exist for the role, not which one a given run uses. Every spawnable ``profile``
# role ships a Codex adapter (`.codex/agents/*.toml`); a role opts in to
# ``"claude"`` when it can run within the Claude reviewer sandbox
# (Read/Grep/Glob/Write, no shell/network/MCP). Roles that need shell/network
# (GitHub import, literature acquisition) or a hash-bound approval record (final
# reviewers) run under the parent-mediated protocol: the parent performs those
# steps and the Claude reviewer writes only its own analysis output, expressed
# as the narrower ``claude_writes`` scope. A drift-guard test requires a
# `.claude/agents/<role>.md` adapter for any role advertising ``"claude"``.
SUPPORTED_PROVIDERS: tuple[Provider, ...] = ("codex", "claude")
RoleKind = Literal[
    "generator",
    "evidence-producer",
    "standalone-evidence-reviewer",
    "final-reviewer",
    "calibrator",
    "parent-orchestration",
]
SandboxMode = Literal["read-only", "workspace-write", "parent-orchestration", "not-spawned"]
# Where a role's owned paths are rooted. Round-relative is the norm; a
# `Case kind: topic-proposal` case has no rounds, so its roles are case-relative.
WriteScope = Literal["round", "case"]


@dataclass(frozen=True, slots=True)
class AgentProfileRoute:
    """Case-neutral routing contract for one workflow role or skill."""

    role_source: str
    status: RouteStatus
    role_kind: RoleKind
    sandbox_mode: SandboxMode
    skill_id: str | None = None
    profile_id: str | None = None
    providers: tuple[str, ...] = ("codex",)
    # Claude write scope: the round-relative paths a Claude reviewer subagent may
    # write (its own analysis outputs). None means "same as allowed_writes". It
    # is a subset for roles where the parent performs import/acquisition/approval
    # on the reviewer's behalf (parent-mediated protocol; see
    # docs/agent-workflow.md), so those parent-written artifacts are excluded.
    claude_writes: tuple[str, ...] | None = None
    write_scope: WriteScope = "round"
    owned_outputs: tuple[str, ...] = ()
    allowed_writes: tuple[str, ...] = ()
    standalone_review_profile: str | None = None
    downstream_synthesis_review_allowed: bool = False
    independent_review_profile: str | None = None
    required_validators: tuple[str, ...] = ()
    rationale: str = ""


def _route(
    *,
    role_source: str,
    status: RouteStatus,
    role_kind: RoleKind,
    sandbox_mode: SandboxMode,
    skill_id: str | None = None,
    profile_id: str | None = None,
    providers: tuple[str, ...] = ("codex",),
    claude_writes: tuple[str, ...] | None = None,
    write_scope: WriteScope = "round",
    owned_outputs: tuple[str, ...] = (),
    allowed_writes: tuple[str, ...] | None = None,
    standalone_review_profile: str | None = None,
    downstream_synthesis_review_allowed: bool = False,
    independent_review_profile: str | None = None,
    required_validators: tuple[str, ...] = (),
    rationale: str = "",
) -> AgentProfileRoute:
    writes = owned_outputs if allowed_writes is None else allowed_writes
    # Only spawnable `profile` roles have provider adapters. `parent-owned` and
    # `deferred` routes are not spawned, so they advertise no providers.
    normalized_providers = providers if status == "profile" else ()
    return AgentProfileRoute(
        role_source=role_source,
        status=status,
        role_kind=role_kind,
        sandbox_mode=sandbox_mode,
        skill_id=skill_id,
        profile_id=profile_id,
        providers=normalized_providers,
        claude_writes=claude_writes,
        write_scope=write_scope,
        owned_outputs=owned_outputs,
        allowed_writes=writes,
        standalone_review_profile=standalone_review_profile,
        downstream_synthesis_review_allowed=downstream_synthesis_review_allowed,
        independent_review_profile=independent_review_profile,
        required_validators=required_validators,
        rationale=rationale,
    )


AGENT_PROFILE_ROUTES: tuple[AgentProfileRoute, ...] = (
    _route(
        role_source="AGENTS.md:text-structure-assignment-coverage",
        status="profile",
        profile_id="thesis_text_reviewer",
        providers=("codex", "claude"),
        role_kind="evidence-producer",
        sandbox_mode="workspace-write",
        owned_outputs=(
            "work/supervisor_packets/text_assignment_findings.md",
            "work/opponent_packets/text_structure_assignment_findings.md",
        ),
        rationale=(
            "Text and assignment review is a durable role without a dedicated repo-local skill; when active, "
            "it writes packet-scoped sidecar findings rather than parent-authored filler."
        ),
    ),
    _route(
        role_source=".agents/skills/thesis-code-consistency/SKILL.md",
        skill_id="thesis-code-consistency",
        status="profile",
        profile_id="thesis_code_consistency_reviewer",
        providers=("codex", "claude"),
        role_kind="evidence-producer",
        sandbox_mode="workspace-write",
        owned_outputs=("outputs/code_consistency.md",),
        standalone_review_profile="thesis_evidence_calibrator",
        downstream_synthesis_review_allowed=True,
        required_validators=("scripts/check-code-consistency",),
    ),
    _route(
        role_source=".agents/skills/thesis-code-quality-review/SKILL.md",
        skill_id="thesis-code-quality-review",
        status="profile",
        profile_id="thesis_code_quality_reviewer",
        providers=("codex", "claude"),
        role_kind="evidence-producer",
        sandbox_mode="workspace-write",
        owned_outputs=("outputs/code_quality_review.md",),
        standalone_review_profile="thesis_evidence_calibrator",
        downstream_synthesis_review_allowed=True,
        required_validators=("scripts/check-code-quality-review",),
    ),
    _route(
        role_source=".agents/skills/thesis-quantitative-claims-review/SKILL.md",
        skill_id="thesis-quantitative-claims-review",
        status="profile",
        profile_id="thesis_quantitative_claims_reviewer",
        providers=("codex", "claude"),
        role_kind="evidence-producer",
        sandbox_mode="workspace-write",
        owned_outputs=("work/quantitative_claims.json",),
        standalone_review_profile="thesis_evidence_calibrator",
        downstream_synthesis_review_allowed=True,
        required_validators=("scripts/check-evaluation-claims",),
    ),
    _route(
        role_source=".agents/skills/thesis-github-code-intake/SKILL.md",
        skill_id="thesis-github-code-intake",
        status="profile",
        profile_id="thesis_github_code_intake_reviewer",
        # Codex-only: import writes structured work/github-intake and work/code
        # artifacts entangled with the role; needs a tested two-phase handoff.
        role_kind="evidence-producer",
        sandbox_mode="workspace-write",
        owned_outputs=("outputs/github_code_intake.md",),
        allowed_writes=(
            "inputs/github/**",
            "work/github/**",
            "work/review_artifacts/github_code_intake.json",
            "outputs/github_code_intake.md",
        ),
        standalone_review_profile="thesis_evidence_calibrator",
        downstream_synthesis_review_allowed=True,
        required_validators=("scripts/import-github-code",),
    ),
    _route(
        role_source=".agents/skills/thesis-revision-diff/SKILL.md",
        skill_id="thesis-revision-diff",
        status="profile",
        profile_id="thesis_revision_diff_reviewer",
        providers=("codex", "claude"),
        role_kind="evidence-producer",
        sandbox_mode="workspace-write",
        owned_outputs=("outputs/revision_diff.md",),
        standalone_review_profile="thesis_evidence_calibrator",
        downstream_synthesis_review_allowed=True,
        required_validators=("scripts/check-revision-diff",),
    ),
    _route(
        role_source=".agents/skills/thesis-figure-media-review/SKILL.md",
        skill_id="thesis-figure-media-review",
        status="profile",
        profile_id="thesis_figure_media_reviewer",
        providers=("codex", "claude"),
        role_kind="evidence-producer",
        sandbox_mode="workspace-write",
        owned_outputs=(
            "work/figure_media/visual_inventory.jsonl",
            "outputs/figure_media_review.md",
        ),
        standalone_review_profile="thesis_evidence_calibrator",
        downstream_synthesis_review_allowed=True,
        required_validators=("scripts/check-figure-media-review",),
    ),
    _route(
        role_source=".agents/skills/thesis-literature-citation-review/SKILL.md",
        skill_id="thesis-literature-citation-review",
        status="profile",
        profile_id="thesis_literature_citation_reviewer",
        # Codex-only: requires a reviewer-owned work/literature/source_acquisition.json
        # (semantic citation decisions + hashes) beyond the Markdown review.
        role_kind="evidence-producer",
        sandbox_mode="workspace-write",
        owned_outputs=("outputs/literature_citation_review.md",),
        standalone_review_profile="thesis_evidence_calibrator",
        downstream_synthesis_review_allowed=True,
        rationale="No dedicated structural checker exists yet; review is bound through manifest evidence.",
    ),
    _route(
        role_source=".agents/skills/thesis-typography-formal-review/SKILL.md",
        skill_id="thesis-typography-formal-review",
        status="profile",
        profile_id="thesis_typography_formal_reviewer",
        providers=("codex", "claude"),
        role_kind="evidence-producer",
        sandbox_mode="workspace-write",
        owned_outputs=("outputs/typography_formal_review.md",),
        standalone_review_profile="thesis_evidence_calibrator",
        downstream_synthesis_review_allowed=True,
        required_validators=("scripts/check-typography-formal",),
    ),
    _route(
        role_source=".agents/skills/thesis-theses-similarity-review/SKILL.md",
        skill_id="thesis-theses-similarity-review",
        status="profile",
        profile_id="thesis_theses_similarity_reviewer",
        providers=("codex", "claude"),
        role_kind="evidence-producer",
        sandbox_mode="workspace-write",
        owned_outputs=(
            "work/theses_similarity/intake.json",
            "work/theses_similarity/assessment.json",
            "work/theses_similarity/review_draft.md",
            "outputs/theses_similarity_review.md",
        ),
        standalone_review_profile="thesis_evidence_calibrator",
        downstream_synthesis_review_allowed=True,
        required_validators=("scripts/check-theses-similarity-report",),
    ),
    _route(
        role_source=".agents/skills/thesis-supervisor-feedback/SKILL.md",
        skill_id="thesis-supervisor-feedback",
        status="parent-owned",
        role_kind="parent-orchestration",
        sandbox_mode="parent-orchestration",
        owned_outputs=("work/feedback_student_draft.md",),
        independent_review_profile="thesis_supervisor_feedback_reviewer",
        required_validators=(
            "scripts/check-review-wave --workflow supervisor_feedback --wave draft",
            "scripts/check-feedback-output",
            "scripts/check-feedback-language",
        ),
        rationale="The main agent owns synthesis; a separate profile owns the sendable feedback review.",
    ),
    _route(
        role_source=".agents/skills/thesis-supervisor-feedback-review/SKILL.md",
        skill_id="thesis-supervisor-feedback-review",
        status="profile",
        profile_id="thesis_supervisor_feedback_reviewer",
        providers=("codex", "claude"),
        claude_writes=("outputs/feedback_student.md",),
        role_kind="final-reviewer",
        sandbox_mode="workspace-write",
        owned_outputs=("outputs/feedback_student.md", "work/reviews/supervisor_feedback_review.json"),
        required_validators=("scripts/check-feedback-output", "scripts/check-feedback-language"),
    ),
    _route(
        role_source=".agents/skills/thesis-supervisor-report/SKILL.md",
        skill_id="thesis-supervisor-report",
        status="parent-owned",
        role_kind="parent-orchestration",
        sandbox_mode="parent-orchestration",
        owned_outputs=("work/supervisor_report_trace.json", "work/vedouci_posudek_draft.md"),
        independent_review_profile="thesis_supervisor_report_reviewer",
        required_validators=(
            "scripts/check-supervisor-report-ready",
            "scripts/check-review-wave --workflow supervisor_report --wave draft",
        ),
        rationale="The main agent owns trace and draft synthesis; a separate profile owns the formal review.",
    ),
    _route(
        role_source=".agents/skills/thesis-supervisor-report-review/SKILL.md",
        skill_id="thesis-supervisor-report-review",
        status="profile",
        profile_id="thesis_supervisor_report_reviewer",
        providers=("codex", "claude"),
        claude_writes=("outputs/vedouci_posudek_revidovany.md",),
        role_kind="final-reviewer",
        sandbox_mode="workspace-write",
        owned_outputs=(
            "outputs/vedouci_posudek_revidovany.md",
            "work/reviews/supervisor_report_review.json",
        ),
        required_validators=("scripts/check-supervisor-report-ready", "scripts/check-supervisor-report"),
    ),
    _route(
        role_source=".agents/skills/thesis-supervisor-opponent-feedback-learning/SKILL.md",
        skill_id="thesis-supervisor-opponent-feedback-learning",
        status="parent-owned",
        role_kind="parent-orchestration",
        sandbox_mode="parent-orchestration",
        owned_outputs=(
            "work/external_opponent_report_intake.json",
            "work/external_opponent_feedback_findings.json",
            "work/supervisor_learning_candidates.json",
            "outputs/external_opponent_feedback_analysis.md",
        ),
        independent_review_profile="thesis_evidence_calibrator",
        required_validators=("scripts/check-external-opponent-feedback --require-analysis",),
        rationale=(
            "The main agent owns the supervised-case postmortem synthesis; existing specialist roles and "
            "the evidence calibrator provide review separation without adding a new stable spawned role."
        ),
    ),
    _route(
        role_source=".agents/skills/thesis-opponent-materials/SKILL.md",
        skill_id="thesis-opponent-materials",
        status="parent-owned",
        role_kind="parent-orchestration",
        sandbox_mode="parent-orchestration",
        owned_outputs=("work/oponent_podklady_draft.md", "outputs/oponent_podklady.md"),
        independent_review_profile="thesis_opponent_materials_reviewer",
        required_validators=("scripts/check-review-wave --workflow opponent_materials --wave draft",),
        rationale="The main agent owns synthesis; reviewed materials and trace readiness use a dedicated profile.",
    ),
    _route(
        role_source=".agents/skills/thesis-opponent-materials-review/SKILL.md",
        skill_id="thesis-opponent-materials-review",
        status="profile",
        profile_id="thesis_opponent_materials_reviewer",
        # Codex-only: this role must write a report trace containing the final
        # file's SHA-256 and (in calibration rounds) a calibration basis, which a
        # read-only-plus-output Claude reviewer cannot finalize. Revisit with a
        # two-phase parent-finalized handoff.
        role_kind="final-reviewer",
        sandbox_mode="workspace-write",
        owned_outputs=(
            "outputs/oponent_podklady_revidovane.md",
            "work/opponent_report_trace.json",
            "work/reviews/opponent_materials_review.json",
        ),
        required_validators=("scripts/check-opponent-materials", "scripts/check-opponent-report --mode canonical"),
    ),
    _route(
        role_source=".agents/skills/thesis-opponent-report-review/SKILL.md",
        skill_id="thesis-opponent-report-review",
        status="profile",
        profile_id="thesis_opponent_report_reviewer",
        providers=("codex", "claude"),
        claude_writes=("outputs/feedback_k_posudku.md",),
        role_kind="final-reviewer",
        sandbox_mode="workspace-write",
        owned_outputs=("outputs/feedback_k_posudku.md", "work/reviews/opponent_report_review.json"),
        required_validators=(
            "scripts/check-review-wave --workflow opponent_report --wave draft",
            "scripts/check-opponent-report --mode canonical",
            "scripts/check-opponent-report --mode clean --path outputs/oponent_posudek_navrh.md",
            "scripts/check-report-calibration when basis is bound or typed not-applicable limitation exists",
        ),
    ),
    _route(
        role_source="AGENTS.md:standalone-evidence-calibration",
        status="profile",
        profile_id="thesis_evidence_calibrator",
        providers=("codex", "claude"),
        claude_writes=(
            "work/supervisor_packets/evidence_calibration_findings.md",
            "work/opponent_packets/evidence_calibration_findings.md",
        ),
        role_kind="calibrator",
        sandbox_mode="workspace-write",
        owned_outputs=(
            "work/supervisor_packets/evidence_calibration_findings.md",
            "work/opponent_packets/evidence_calibration_findings.md",
            "work/reviews/external_opponent_feedback_review.json",
        ),
        rationale=(
            "Generic independent calibration role for standalone evidence without a specific final-review profile; "
            "packet-scoped evidence-calibration sidecars and external opponent-feedback approval records are "
            "role-owned when the workflow activates them."
        ),
    ),
    _route(
        role_source=".agents/skills/thesis-assignment-authoring/SKILL.md",
        skill_id="thesis-assignment-authoring",
        status="parent-owned",
        role_kind="parent-orchestration",
        sandbox_mode="parent-orchestration",
        # CASE-relative, not round-relative: a `topic-proposal` case has no rounds.
        owned_outputs=(
            "notes/topic_intake.md",
            "notes/student_brief.md",
            "outputs/assignment_formal_*.md",
            "outputs/student_brief_*.md",
        ),
        independent_review_profile="thesis_assignment_reviewer",
        required_validators=("scripts/check-assignment-draft", "scripts/check-assignment-bundle"),
        rationale=(
            "The main agent owns the operator dialogue that produces the intake; a separate profile "
            "owns the independent review the acceptance of a variant bundle requires."
        ),
    ),
    _route(
        role_source=".agents/skills/thesis-assignment-review/SKILL.md",
        skill_id="thesis-assignment-review",
        status="profile",
        profile_id="thesis_assignment_reviewer",
        providers=("codex", "claude"),
        # The approval record stays out: it is hash-bound, so the parent persists it under the
        # parent-mediated protocol and the Claude reviewer writes only its own findings.
        claude_writes=("work/reviews/assignment_review_*.md",),
        # CASE-scoped, the first role that is: a `topic-proposal` case has no rounds.
        write_scope="case",
        role_kind="final-reviewer",
        sandbox_mode="workspace-write",
        # CASE-relative. No revised assignment: a human transcribes the assignment into FIT IS,
        # and a machine-revised copy would leave two candidate texts for one IS entry.
        owned_outputs=(
            "work/reviews/assignment_review_*.md",
            "work/reviews/assignment_approval_*.json",
        ),
        required_validators=("scripts/check-assignment-draft", "scripts/check-assignment-bundle"),
        rationale=(
            "One role holds a variant's assignment and its brief together, because the brief "
            "restates the point count and semestral obligation and would stale silently."
        ),
    ),
    _route(
        role_source=".agents/skills/historical-opponent-calibration/SKILL.md",
        skill_id="historical-opponent-calibration",
        status="deferred",
        role_kind="generator",
        sandbox_mode="not-spawned",
        rationale=(
            "Private calibration workflow; no durable spawned role until repeat use proves a stable output boundary."
        ),
    ),
    _route(
        role_source=".agents/skills/historical-supervisor-report-calibration/SKILL.md",
        skill_id="historical-supervisor-report-calibration",
        status="deferred",
        role_kind="generator",
        sandbox_mode="not-spawned",
        rationale=(
            "Private calibration workflow; no durable spawned role until repeat use proves a stable output boundary."
        ),
    ),
)


def agent_profile_routes() -> tuple[AgentProfileRoute, ...]:
    return AGENT_PROFILE_ROUTES


def profile_routes() -> tuple[AgentProfileRoute, ...]:
    return tuple(route for route in AGENT_PROFILE_ROUTES if route.status == "profile")


def routes_by_skill_id() -> dict[str, AgentProfileRoute]:
    return {route.skill_id: route for route in AGENT_PROFILE_ROUTES if route.skill_id is not None}


def providers_for_profile(profile_id: str) -> tuple[str, ...]:
    for route in AGENT_PROFILE_ROUTES:
        if route.profile_id == profile_id:
            return route.providers
    return ()


def write_scope_for_profile(profile_id: str) -> str:
    for route in AGENT_PROFILE_ROUTES:
        if route.profile_id == profile_id:
            return route.write_scope
    return "round"


def claude_writes_for_profile(profile_id: str) -> tuple[str, ...]:
    """Paths a Claude reviewer for this role may write, relative to its write scope.

    Defaults to the role's full ``allowed_writes``; a role that opts into a
    narrower Claude scope (because the parent writes its import/acquisition/
    approval artifacts) returns that subset.
    """
    for route in AGENT_PROFILE_ROUTES:
        if route.profile_id == profile_id:
            return route.allowed_writes if route.claude_writes is None else route.claude_writes
    return ()


def claude_capable_profile_ids() -> set[str]:
    """Profile ids that currently ship a Claude adapter (declared in the registry)."""
    return {route.profile_id for route in profile_routes() if route.profile_id and "claude" in route.providers}


def repo_local_skill_ids(root: Path) -> set[str]:
    skills_dir = root / ".agents" / "skills"
    if not skills_dir.is_dir():
        return set()
    return {path.parent.name for path in skills_dir.glob("*/SKILL.md")}
