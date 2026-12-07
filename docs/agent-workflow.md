# Agent Workflow (Providers)

This document describes how this repository is meant to run under more than one
agent provider, and which parts of that model are already implemented.

It is a maintainer/architecture reference. Durable agent rules live in
`AGENTS.md`; Claude-specific entry notes live in `CLAUDE.md`; role routing lives
in `docs/agent-profile-matrix.md` and `src/thesis_review_workflow/agent_profiles.py`;
concurrency and wave rules live in `docs/agent-scheduling.md`.

## Two workflows

- **Developer workflow** — maintaining this repository (workflow code, skills,
  docs, helper scripts). The maintainer works primarily with Claude Code as the
  parent/writer and uses Codex as an independent read-only reviewer / plan
  critic at deliberate checkpoints.
- **End-user workflow** — supervisors and opponents using the repo to prepare
  thesis feedback, supervisor reports, and opponent materials. This is the
  multi-role review pipeline described in `README.md` and the `.agents/skills/`
  skills.

Both are intended to be *provider-pluggable*: runnable with Codex, with Claude,
or with both (one provider generates, the other independently reviews). The
`AGENTS.md` rules, the skills, and the role registry are provider-neutral; each
provider is a thin adapter over the same role contract.

## Design principles

- **The role is the durable unit.** A reviewer role (its goal, allowed writes,
  constraints, return contract) is provider-neutral. A provider adapter only
  adds provider-specific metadata (model, tools, permissions) and points at the
  shared role prompt body.
- **Privacy and independence do not depend on the provider.** The privacy guard,
  the generator/reviewer separation, and the review gates must hold identically
  no matter which provider runs.
- **Fail closed.** If a requested provider is unavailable, or a required hook is
  inactive, stop with a clear message. Never silently continue with no
  independent review.

## Provider execution matrix

These are the supported parent → reviewer directions; every other combination is
rejected by `agent_providers` with a clear message. The Codex → Codex path,
Claude reviewer adapters for 12 roles, and the provider-selection contract all
exist; provider *selection* is applied by the parent following this document
(automatic orchestration wiring is a further enhancement — see the status table):

| Parent (writer/orchestrator) | Reviewer roles | Launch protocol |
|---|---|---|
| Codex | Codex `.codex/agents/*` | existing multi-agent path |
| Claude | Claude `.claude/agents/*` | Claude parent spawns the named subagent |
| Claude | Codex | for supervisor feedback, one `codex exec` coordinator launches the named Codex reviewer as described below |
| both | generate with parent, review with the other | sequential; one coordinator owns both launches |

At most **two** spawned workflow agents will be live at any time, globally
across providers (excluding the single parent/orchestrator session). Reviewer
adapters will not receive the `Agent` tool.

### Claude hands a feedback draft to Codex

The Claude parent finishes the evidence and calibration waves, registers its
`work/feedback_student_draft.md` and passes the draft wave for the meeting's
case and round. It passes those same two IDs to the bridge. Start it after the
other agents finish so the coordinator and reviewer have both available slots.
Run this POSIX example from the repository root with this checkout's Codex
project configuration enabled. Set `case_id` and `round_id` from the briefing's
path, `cases/<case-id>/rounds/<round-id>/work/meeting_briefing.md`. The
ephemeral coordinator gives the reviewer a fresh context
because a full-history fork needs a persisted parent conversation.

```bash
codex exec --ephemeral --sandbox workspace-write -c approval_policy=never \
  "Coordinate the final supervisor-feedback review for case ${case_id:?set case_id}, round ${round_id:?set round_id}.
Use that explicit pair in every workflow command. Spawn the independent reviewer with
agent_type=thesis_supervisor_feedback_reviewer and fork_turns=none. Include
.agents/skills/thesis-supervisor-feedback-review/SKILL.md and the case and round IDs in its task.
If the spawn tool does not expose that argument or role, stop and report the blocker.
Give it the registered draft work/feedback_student_draft.md, the round evidence and its role's
write scope. Have it independently review the evidence, write outputs/feedback_student.md,
run its validators and hand back its verdict, checks, review basis and limitations.
If it approves, register the final under the draft's generator agent from the manifest
with --role thesis-supervisor-feedback --review-scope sendable_final and
--review-basis-path work/feedback_student_draft.md. As its coordinator, run
scripts/init-review-manifest --run-checks with the case and round. Resume the same
reviewer to verify its final and basis and write its own approval using
scripts/write-review-approval --profile supervisor-feedback --provider codex,
its actual --reviewer-agent ID, --review-basis, observed checks and limitations.
After the approval, stop and return the reviewer ID, verdict and paths of the
final and approval. Leave closeout and rendering to Claude. Report any blocker."
```

Claude reads the approval at `work/reviews/supervisor_feedback_review.json`
in the named round and checks its provider, reviewer, verdict and reviewed paths
against the handback. On approval, Claude runs
`scripts/review-round-closeout --profile supervisor_feedback "$case_id" "$round_id"`
and follows the feedback skill's rendering step. On a blocker or missing approval,
keep the feedback in draft and report what prevented closeout.

## Developer-track Codex review

The review *contract* is mandatory; `scripts/agent-review` is its POSIX
implementation (a Linux/dev maintainer tool; not part of the operator workflow
command surface and not packaged for Windows). On native Windows, a maintainer
uses the Codex plugin or invokes `codex exec` directly with the same posture.
The script runs Codex non-interactively with that fixed posture — repository
root, an explicit working-tree/base target, `--ephemeral`, `--sandbox
read-only`, `approval_policy = never`, a prompt-template version
(`agent-review/v1`), an optional `--output` artifact, a `--timeout`, and
nonzero-exit propagation (it exits non-zero rather than silently skipping if
`codex` is missing).

```bash
scripts/agent-review --staged                 # review staged changes
scripts/agent-review --base main               # review this branch vs main
scripts/agent-review --profile plan-critic plans/foo_plan.md   # extra focus text
scripts/agent-review --base main --effort xhigh \
  --output-schema <findings-schema.json> --output <ignored-path>.json   # structured findings
```

`--output-schema` hands a JSON Schema to `codex exec --output-schema`, so the
final message is a JSON object (instead of the `Verdict:` line the wrapper then
requires the schema's top-level `required` fields and a `verdict` from the
schema's `enum` when it lists one; this is not full JSON Schema validation); use it when the findings feed a tool that
checks citations, such as a maintainer's review ledger. `--effort` sets the
Codex reasoning effort for the run; without it the repo/user default applies.

Prefer this over ad-hoc `codex exec` so reviews share one target/sandbox/approval
contract. A plugin or IDE integration should call this surface rather than
becoming a second implementation.

Adjudicate each material finding and record the outcome as one of: `accepted`
(reproduced from code, then fixed), `accepted_test_only` (addressed with a
discriminating test), `false_positive` (rejected with evidence),
`already_covered` (existing test/requirement cited), `deferred` (real but out of
scope, with residual risk), or `needs_human` (product/safety/policy decision).
Keep review/fix cycles bounded; a Codex finding is evidence, not an instruction.

## Privacy/session hooks under Claude

`.claude/settings.json` reuses the existing Codex hook scripts
(`.codex/hooks/session_start_context.py` and `pre_tool_use_privacy_guard.py`)
verbatim — the hook-output JSON is the same contract Claude Code consumes. The
command path uses `${CLAUDE_PROJECT_DIR}` (expanded by Claude Code) rather than a
`git rev-parse` shell substitution.

The PreToolUse privacy guard **fails closed**: the wired command ends with
`|| exit 2`, so if `python3` is missing or the guard script raises, Claude Code
receives exit code 2 and blocks the Bash call instead of silently allowing it
(Claude Code treats PreToolUse exit codes other than 2 as non-blocking). Normal
allow and deny both exit 0 and are unaffected.

Known limitations (tracked in the plan, not yet closed):

- The command invokes `python3` and assumes a POSIX shell. Native-Windows
  operators (the end-user track, dráha B) need a packaged launcher, consistent
  with the Windows command-surface convention in `AGENTS.md`. Wiring the guard
  for native-Windows Claude is deferred to the end-user track.
- Claude project hooks require the user to trust/approve them, and a policy may
  disable them. Capability detection that *fails closed* when a required hook is
  inactive is part of slice B3, not this slice. Do not assume the guard is
  active in a session without confirming.
- This slice wires the existing Bash-`git add` guard for parity. The broader
  write-boundary guard for reviewer subagents (F3) lands with the canary (B1),
  below.

### Reviewer write boundary (B1)

`.claude/hooks/pre_tool_use_write_guard.py` enforces the reviewer write boundary for Claude when the hook is active, even if a shadowing same-name adapter granted extra tools. Codex subagents instead inherit the parent's actual permissions; the role's allowed writes are instructions, not a role-scoped sandbox. The registry's `sandbox_mode` describes the access the workflow needs and does not establish runtime isolation. The Claude guard:

- acts **only** on spawned subagents, detected by the presence of `agent_id`
  (not `agent_type`, which `claude --agent` also sets on the main session), so
  the parent/main session and its normal edits are never constrained;
- applies only when the subagent's `agent_type` matches a reviewer role in
  `.claude/hooks/reviewer_write_policy.json`, which a contract test keeps in sync
  with the profile registry's `allowed_writes`;
- for a matched reviewer: allows `Read`/`Grep`/`Glob` and `SubagentHandback`; allows
  `Write`/`Edit`/`NotebookEdit` **only** to that role's exact owned outputs under
  `cases/<id>/rounds/<round>/` (siblings, other roles' outputs, `work/` records,
  tracked files, out-of-repo paths, and `..`/symlink escapes are denied); and
  denies every other tool (`Bash`, `Task`, `WebFetch`, ...) as a backstop to the
  adapter's own `tools` allowlist;
- fails closed: unparseable input, an unreadable policy, or a path-less write all
  deny, and the wiring adds `|| exit 2`.

**Platform:** these hooks call `python3` under a POSIX shell, so the Claude
reviewer path is Linux/macOS-only for now. On native Windows the `|| exit 2`
fail-closed rule would block the parent's own writes when `python3` is absent, so
Windows operators use the Codex path until the packaged native launcher lands
(end-user track / B3). Do not wire these hooks on native Windows yet.

**Model:** reviewer adapters set a strong model and high effort as their
*default* (`model: opus`, `effort: xhigh`) rather than `inherit`, mirroring the
Codex `gpt-6.2-astra`/`xhigh` pin. Note this is the frontmatter default only —
environment (`CLAUDE_CODE_SUBAGENT_MODEL`) or per-invocation selection can
override it. The parent checks the effective model and effort when launching a
semantic review. Automatic validation of the effective launch remains open.

## Parent-mediated protocol (Claude reviewers)

A Claude reviewer subagent is read-only-plus-its-own-output: it uses
`Read`/`Grep`/`Glob` and writes only its **analysis output** (its `claude_writes`
scope in the registry). Anything that needs shell, network, or a hash-bound
record is performed by the **parent** on the reviewer's behalf for the roles
with a Claude adapter:

| Role(s) | Claude reviewer writes | Parent performs (excluded from the reviewer's write scope) |
|---|---|---|
| Supervisor feedback / report review, opponent report review | the reviewed `outputs/*.md` | the hash-bound approval record (`write-review-approval --provider claude --run-id <agent_id>` → `work/reviews/*_review.json`) |
| Evidence calibrator | the packet `evidence_calibration_findings.md` files | the approval sidecar `work/reviews/*_review.json` |
| Assignment review | `work/reviews/assignment_review_<variant>.md` | the bundle approval `work/reviews/assignment_approval_<variant>.json` |

Three roles stay **Codex-only** for now because their reviewer deliverable is
entangled with structured/hashed artifacts a read-only-plus-output Claude
reviewer cannot finalize; each needs a tested two-phase parent-finalized handoff
first:

- **opponent-materials review** — a report trace with the finalized file's
  SHA-256 (and, in calibration rounds, a calibration basis);
- **literature/citation review** — a reviewer-owned `work/literature/source_acquisition.json`
  with citation decisions, acquisition status, and hashes;
- **GitHub intake** — the import produces structured `work/github-intake/**` /
  `work/code/**` artifacts entangled with the role.

The write guard enforces this: a Claude reviewer that tries to write a
parent-mediated artifact (an import path or a `*_review.json` approval) is
denied, because those paths are not in its `claude_writes` policy. The parent
runs the corresponding helper itself; the approval still records the reviewer's
identity, so generator/reviewer independence is unaffected.

**Sign-off at handback.** For supervisor feedback, supervisor report and
opponent report review, the `SubagentHandback` hook records the reviewer’s
agent ID, role, approval profile, UTC time and SHA-256 of its message in the
active round’s `work/reviews/signoffs/<agent_id>.json`. For the reviewed
output and each review-basis candidate present at handback, it stores the
round-relative path and SHA-256. The sign-off binds file versions only. The
parent reads the handback message for the reviewer’s verdict, blocking
findings count and choice of review basis.

The parent runs the validators and `init-review-manifest --run-checks`, then
passes the agent ID returned by the Agent call as `--run-id` to
`write-review-approval --provider claude`. The output and chosen basis must
match the sign-off, and any delta for that output dated at or after sign-off
requires a fresh review. The caller supplies each delta’s `generated_at`, so
this check orders honest records and cannot authenticate them. The handback
itself still reaches the parent if the hook cannot write its record. Approval
then requires a new review in the active round.

A Codex reviewer for any of these three profiles runs
`write-review-approval --provider codex`.

**Write scope.** Each role's policy entry carries its scope explicitly —
`round` for a write under `cases/<id>/rounds/<round>/`, `case` for one under
`cases/<id>/` — and the guard never infers it from an unset
`CLAUDE_REVIEW_ROUND`, which would widen every round reviewer to case-level
writes the first time a parent forgot to export the variable. Assignment review
is the only case-scoped role, because a `Case kind: topic-proposal` case has no
rounds at all.

**What a parent-written record cannot attest.** For assignment review the
asymmetry has a cost worth naming: under Codex the reviewer writes its own
approval, under Claude the bundle's AUTHOR writes it. A verdict alone would then
be unfalsifiable, because the author could edit the bundle after the review and
still record pass. So the parent hands the reviewer a frozen four-file hash
basis, the reviewer records that basis with its verdict and blocking count in
its own findings artifact, and the parent re-checks the basis before writing the
record. That is traceability against a reviewer-authored source, not
authentication; the parent is still trusted.

This is a documented parent-followed contract: orchestration still produces a
provider-neutral role plan, and the parent performs the launches and the
mediated steps. Wiring the plan to auto-annotate the selected provider and the
mediated steps is a further enhancement, not required for the roles to run.

## Implementation status

This model is being rolled out incrementally under
`plans/multi_provider_agent_workflow_plan.md`.

| Capability | Status |
|---|---|
| `CLAUDE.md` importing `AGENTS.md` | files landed; live fresh-session import smoke to be confirmed by the maintainer |
| This document | landed |
| Provider-neutral privacy/session hooks wired for Claude (`.claude/settings.json`) | landed on POSIX; live-session confirmation + native-Windows launcher pending |
| Single mandatory Codex-review command surface (`scripts/agent-review`) | landed |
| Provider *dimension* in the role registry (declarative) | landed (slice B0) |
| First Claude reviewer adapter + write-boundary guard (canary: `thesis-code-quality-reviewer`) | landed; live subagent write-boundary smoke pending maintainer |
| 8 evidence-producer roles have Claude adapters; skill model notes generalized | landed (slice B2) |
| 12 reviewer roles Claude-capable via the parent-mediated protocol (3 stay Codex-only) | landed (slice B3c) |
| Live end-to-end Claude review (parent declares the scope via `CLAUDE_REVIEW_CASE`/`ROUND` or `scripts/set-review-scope`; readiness/model at launch) | exercised once end to end on a topic-proposal case (assignment review, four rounds); whole-pipeline validation on a thesis round still pending |
| Claude → Codex supervisor-feedback handoff | A live Codex coordinator using the normal checkout's role configuration ran the named reviewer on an isolated synthetic round. The reviewer wrote the approval, both file hashes matched, and the caller passed full closeout and rendered the PDF. Launch from a live Claude parent remains unverified because its account reached its session limit before dispatch. |
| Provider selection + capability detection (`agent_providers.py`) + scheduling docs | landed (slice B3a) |
| Provider provenance recorded as metadata in review records | landed (slice B3b) |
| Provider-aware / substituted-provider independence gate (needs verified actual provider) | planned (future — currently name-only) |

Until a capability is marked landed, the repository runs on the existing
Codex-native path. Do not assume a planned capability is active.
