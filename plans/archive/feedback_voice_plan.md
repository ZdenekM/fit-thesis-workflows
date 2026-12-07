# Student feedback wording and attribution
Status: done
Created: 2026-12-07

## Start Here

Completed and independently checked against synthetic student feedback.

## Goal

A student can identify who checked the evidence, what the meeting settled and what to show next.

## Audit Base

The supervisor feedback skills already check priority counts, factual support and tone. The operator's review identified crowded instructions, summaries broader than the underlying finding, additional recommendations acquiring the weight of agreements, and delegated checks described in the supervisor's first person.

## Scope

Update the authoring and final-review instructions and the private supervisor's presentation preference. Preserve existing output headings, role ownership, validators and historical case artifacts.

## Slices

### Slice 1 - Attribute evidence and clarify the next step

Status: done
Proposed commit message: Attribute delegated checks and clarify consultation priorities
Why: Wording can misrepresent who performed a check or change what a student takes away from an accurate technical finding.
Expected paths: .agents/skills/thesis-supervisor-feedback/SKILL.md, .agents/skills/thesis-supervisor-feedback-review/SKILL.md, profiles/local/default.md (ignored).
Tasks: Ground personal and AI actions in the round evidence, preserve the strength of the findings in the summary, and make the next observable result clear. A new recommendation can take top priority on its merits. Attribute agreements and dates accurately.
Out of scope: Formal reports, new metadata, word lists, PDF rendering changes and redrafting delivered feedback.
Verification: Independent semantic read of synthetic examples, python3 tests/test_plan_contract.py, scripts/check-private, scripts/check-scripts and git diff --check.

## Progress

Updated both skills and the local supervisor preference. The independent reviewer rewrote a synthetic draft with a personal demonstration, a later static AI inspection, a confirmed meeting agreement and an urgent new recommendation. The rewrite preserved who did what, removed an invented deadline, qualified the finding and gave the student an observable next result.

## Decision Log

Use the existing writing and review steps. The operator clarified that early attribution of AI contributions applies to every supervisor. The shared feedback skills own this rule, and the duplicate in the private profile was removed. Written feedback should also cover consequential issues missed at the meeting, including those that need action first.

The independent design review asked for a mixed example that checks attribution early and leaves room for the supervisor's own advice. Accepted and verified, including drafting-only assistance and an unknown tester identified only through a test report.

## Final Audit

The synthetic review found no blocking issue. Clarified the introduction to its two-sentence example. Plan contract, privacy, script syntax and whitespace checks passed. This checks the instructions on fabricated material. The next consultation will provide the first real PDF produced under these rules.
