# Consultation round continuity and reviewer handoff
Status: blocked
Created: 2026-12-07

## Start Here

Local changes, overlapping meetings and the live Codex review passed. The Claude session limit stopped the outer client before delegation. The outstanding check is to launch the documented handoff from Claude on an isolated synthetic round after its allowance resets. Use the draft-wave setup from `scripts/smoke-feedback-golden-path`, keep probe files outside the checkout, and check that Claude runs closeout after Codex returns. Previous feedback-provenance charters are outside scope.

## Goal

A supervisor can prepare one meeting in a separate chat, finish its reviewed feedback in the same round and establish which version the student received.

## Audit Base

At bec3c8e the consultation instructions infer reuse from a missing final Markdown, the scheduling table disagrees with the provider registry, and a synthetic direct Markdown send is recorded correctly but reported as unlinked by the next round's prior-feedback index.

## Scope

Use the existing round identity, notes, approval, render and delivery records. The preference for a PDF after each held meeting belongs to the local supervisor profile. Keep the general delivery commands and optional renderer. No new chat infrastructure, scheduling, student messages or case migrations.

## Acceptance Contract

Any live bridge trial uses only a fabricated case in a separate checkout with synthetic evidence. Success requires an independent Codex review and its approval in the named round, followed by a successful parent closeout. Report separately what the synthetic helper and the live clients exercised.

## Slices

### Slice 1 - Consultation and reviewer handoff

Status: blocked
Proposed commit message: Keep each consultation and its final review in the same round
Why: Another chat can advance the active round and the provider instructions disagree about who reviews.
Expected paths: README.md, .agents/skills/thesis-supervisor-feedback/SKILL.md, templates/meeting-briefing.md, docs/optional-connectors.md, docs/agent-scheduling.md, docs/agent-workflow.md and the ignored active supervisor profile.
Tasks: Bind one meeting to an explicit case and round through briefing, dictation, review and PDF. Describe the Claude-to-Codex handoff, check the installed client and exercise a synthetic bridge when available.
Out of scope: Automating chat creation or delivering the PDF.
Verification: scripts/smoke-feedback-golden-path, scripts/check-private, scripts/check-scripts, git diff --check and an independent walkthrough of two meetings with overlapping preparation.

### Slice 2 - Direct Markdown delivery in earlier feedback

Status: done
Proposed commit message: Link direct Markdown sends to the feedback version received
Why: The previous-feedback index can contradict the recorded artifact on an unchanged direct send.
Expected paths: src/thesis_review_workflow/delivery.py, tests/test_delivery.py.
Tasks: Reproduce at the summary boundary, check current and older Markdown bytes and preserve PDF and other artifact handling.
Out of scope: Changing delivery formats or inferring unconfirmed sends.
Verification: pants test tests/test_delivery.py tests/test_agent_providers.py tests/test_plan_contract.py, scripts/smoke-case-doctor, pants run scripts:omen -- complexity --focus src/thesis_review_workflow/delivery.py.

## Progress

The initial read-only review reproduced the index mismatch and identified the consultation and provider conflicts. The delivery regression failed on the old summary and passed after the repair, including direct sends, later edits, PDF precedence and unrelated same-content files. The consultation skill now carries explicit meeting identity and source versions through review. A synthetic overlapping pair advanced the active round before the older draft's final review. Closeout, actual PDF rendering and delivery for the older round succeeded and both briefings kept their original contents.

## Decision Log

The operator prefers separate chats and a reviewed feedback PDF from each held consultation. A render and a confirmed delivery remain separate facts.

The independent charter review accepted the scoped synthetic checkout and existing round identity. The consultation walkthrough found that fetching a live document again could mix source versions even with explicit IDs. Accepted: reuse the briefing's actual import and commit and label later operator-designated inputs. The walkthrough also identified the absent-renderer branch and overlapping earlier agreements. Accepted: report the pending PDF and refresh the agreement and delivery when revisiting advance preparation. The independent recheck found no remaining feedback/PDF blocker.

A temporary clone did not expose the named Codex role. A no-op capability trial in the normal project loaded it from the existing repository configuration. An ephemeral parent could start the named role with `fork_turns=none`; an inherited fork failed because it needed a persisted parent transcript. Use a fresh reviewer context with the explicit meeting and evidence handoff.

## Final Audit

Serena's shared HTTP bridge provided the delivery symbol overview, bodies and references. Omen MCP returned empty class data on both file and module scopes. The local Pants Omen runner analyzed the named module and both complexity ratchets passed. Targeted Pants delivery, provider and plan tests, the two-provider synthetic golden path, case-doctor smoke, script syntax and privacy checks passed.

The first standalone Codex CLI trial verified the artifact and approval mechanics. Its temporary project omitted named-role selection, and a probe script in the checkout initially interfered with the hygiene check. The second trial loaded the named role from the normal checkout and kept the synthetic case and all case operations in a separate clone. The reviewer wrote the final, resumed after the manifest check, and wrote approval. Its handback reported the named role and fresh context. The approval named a different reviewer from the draft author, recorded zero blockers and matched both hashes. No PDF existed at handback. The external caller then ran full closeout and rendering successfully, producing the dated attachment. Claude Code reported its session limit before it could launch Codex. Only initiation and post-return coordination by the live Claude client remain unverified. Keep the plan active for that trial.
