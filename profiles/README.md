# Reviewer Profiles

Reviewer profiles capture stable preferences for a supervisor or opponent:
feedback style, typical priorities, strictness calibration, domain preferences,
assignment authoring style, and topics that should not be reopened by default.

Profiles are a preference layer only. They cannot override repository hard
rules such as privacy, evidence requirements, assignment/deadline gates,
student feedback language checks, or the rule that unchecked work must be
described as unchecked.

## Report Calibration Boundary

`work/report_calibration_basis.json` is currently the structured application
contract for opponent reports only. Its payload must declare
`calibration_scope: opponent_report`; it is not a supervisor-report input and
does not mean supervisor-report support has landed.

Supervisor reports keep their separate trace, confirmation, review, and
optional supervisor-report calibration contracts. Revisit convergence only
after both workflows have been exercised enough to justify one shared contract.

For opponent reports, distinguish four states:

- the reviewer profile file exists and passes `scripts/check-reviewer-profile`;
- the profile is listed in `work/common_briefing.json`, which makes it context
  for agents but does not prove application;
- `work/report_calibration_basis.json` records which profile or operator
  preferences were applied, with hashes, `calibration_scope:
  opponent_report`, and structured expected report controls;
- report text passed the calibration-aware checks, including
  `scripts/check-report-calibration`, canonical/clean opponent-report checks,
  and the independent review gate when the report basis is calibration-bound.

The tracked default profile may contain only generic opponent-report
preferences: cautious wording for unchecked evidence, assignment traceability,
rubric-specific comments, balanced strengths and limitations, explicit
point/grade calibration, platform-difficulty calibration as one evidence
factor, compact IS prose, and focused defense questions. Personal strictness,
grade tendencies, recurring reviewer phrasings, or case-derived preferences
belong in `profiles/local/*` or in ignored round calibration artifacts, not in
`profiles/default.md`.

## Assignment Authoring Boundary

`profiles/default.md` may carry an `## Assignment Authoring Style` section with
generic assignment-authoring preferences only: properties the cross-supervisor
evidence attests as institutional norm. A property attested by a single
supervisor is personal style and belongs in `profiles/local/<profile-id>.md`,
together with literature-entry conventions, semester-requirement wording,
BP/DP variant construction, preferred categories, point-phrasing habits, and
the supervision conventions rendered into a student brief.

Factual field values are not profile content. An institute name, a programme, a
category, an academic year, a supervisor name, or a deadline is case data and
belongs in the topic case, never in a profile. Absence of the section in a
local profile means the generic base applies unchanged.

## Public And Private Profiles

The public repository tracks only:

- `profiles/default.md`
- `profiles/README.md`

Personal profiles and local overrides are private by default and must stay out
of git:

```text
profiles/local/default.md
profiles/local/<profile-id>.md
```

`profiles/local/default.md` refines the generic default profile for your local
machine: a case whose `Reviewer profile` is `default`, empty, or absent gets it
automatically whenever the file exists. A case that selects `local/<profile-id>` gets
that file instead of `local/default.md`, and a selected file that does not exist is an
error. `scripts/check-reviewer-profile` lists the effective files.

Where a supervisor's correction goes depends on what it describes (`AGENTS.md`): a rule
about the artifact goes into its skill, template, or doc; the supervisor's own
parameters go into their private profile; this default takes only what several
supervisors or institutional rules attest. Use `Reviewer profile: local/<profile-id>` in an ignored case
`case.md` to select a specific private profile.

Do not force-add `profiles/local/*` or other personal profile files. Other
`profiles/*` files are ignored as a privacy guard, but they are not selectable
through `Reviewer profile`; use `profiles/local/<profile-id>.md` for selectable
private profiles.

## Local Profile Audit Boundary

Auditing or updating a local profile is private, opt-in work. Keep local profile
notes, diffs, and proposals under the ignored case or round workspace. A
review-delta record may point to a redacted proposal with `profile_proposal_ref`
and `private-reviewer-profile:local/<profile-id>`, but that pointer is not a
profile update command and does not copy private profile text into tracked
files. Local profile checks are never a tracked-plan, case closeout, or CI
prerequisite.

## Checking A Case

Validate the selected profile with:

```bash
scripts/check-reviewer-profile <case-id>
```

Supervisor and opponent readiness checks run this profile check automatically.
