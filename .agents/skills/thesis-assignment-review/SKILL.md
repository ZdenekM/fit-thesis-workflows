---
name: thesis-assignment-review
description: Independent review of one authored assignment variant together with its student brief, checking assessability, the open-solution-space boundary, byte-identical shared material across variants, and unresolved values, and recording a bundle-binding approval.
---

# Thesis Assignment Review

Command routing: treat `scripts/<tool>` examples below as logical workflow
command names. On Windows, use the packaged
`dist\workflow-tools\bin\<tool>.cmd` or `.ps1` launcher from `README.md`; do
not run or click extensionless `scripts/<tool>` files.

Use this skill as the required independent review of one variant bundle before
that variant's assignment may be published to FIT IS or its brief sent to a
student. `docs/assignment-authoring.md` is the contract; do not re-decide the
rules it owns.

You must be a different agent than the one that authored the bundle.

## Scope: One Variant, Both Artifacts

One role holds the assignment AND its brief. The brief restates its variant's
point count and semestral obligation, so adding a point to the assignment
stales the brief silently, and only a reader of both catches it. Do not split
this into two reviews.

## Inputs

Case-relative; a topic case has no rounds.

```text
case.md
notes/topic_intake.md
notes/student_brief.md
outputs/assignment_formal_<variant>.md
outputs/student_brief_<variant>.md
inputs/<issued assignment PDF>          adopted assignment only, named in case.md
```

Tracked, repository-relative:

```text
profiles/default.md                    ## Assignment Authoring Style, layer 2
profiles/local/<profile-id>.md         layer 3: the one case.md selects (it replaces local/default.md), else local/default.md when present
docs/assignment-authoring.md
templates/assignment-formal.md
```

Read the style layers before reviewing, not after: layer 2 is the standard this
review applies, and layer 3 tells you which of the author's choices are that
supervisor's declared preference rather than a defect. If the selected profile
is missing or unreadable, say so and review against layer 2 alone.

Also read every OTHER variant's `outputs/assignment_formal_*.md` in the same
case: shared material is checked across variants, not within one.

## What To Check

1. **The layer-2 base, item by item.** Walk
   `profiles/default.md` `## Assignment Authoring Style` and check each
   institutional-norm item against this variant: imperative second-person
   plural, a survey or familiarization point first, a presentation deliverable
   last, the semestral-requirement field filled, real literature entries with
   verifiable identifiers, and a point count read as a loose bound that says
   nothing about work type or scope adequacy. Then walk the rules the head of
   department checks before approving: the assignment language follows the
   thesis language and is never Slovak, nothing in any field is unfinished, the
   points carry no explanation that belongs in `Komentář k zadání (netiskne
   se)`, and no point is conditional or leaves its scope to a later agreement.
   Walk the rest of that list too: the title carries no evaluative adjective
   and says what the work does; every literature entry names authors, title,
   venue or publisher and year, or gives an arXiv link with authors and title;
   and the same assignment is never given twice (item 12). The filing rules
   there (lists, one page, the switch language, `Zobrazit studentům`, the
   semestral field in IS) concern the assignment as FIT IS stores it: from the
   Markdown, flag only an assignment that plainly cannot fit one printed page,
   and list the rest in your findings as manual checks for the operator at
   filing, where `scripts/check-assignment-export` decides them on the IS
   export except `Zobrazit studentům`, which the export does not show
   (`docs/assignment-authoring.md` `## Filing In FIT IS`).
   Do not treat this list as satisfied because the points read well.
   Also assess the bibliography against `docs/assignment-authoring.md`
   `## Literature Selection And Currency`, including the head of department's
   calibration there: verify the role of retained older
   sources and whether the list covers relevant current approaches. Verified
   identifiers alone do not satisfy this semantic check. A negative finding
   about currency must name the communities and domains searched; flag one that
   generalizes from a single research community. For a topic built on an
   existing platform, check that the intake records the operator's answer about
   publications on the platform and its upstream components.
2. **Assessability.** Could this repository's own opponent pipeline evaluate a
   finished thesis against each point a year from now? An activity with no
   success criterion is the recurring corpus weakness.
3. **Open solution space.** A point may leave the method, algorithm, dataset or
   application domain to the student, and that is institutional norm. Do NOT
   push an open point toward specifying the solution. Flag only openness with
   no stated criterion the choice can be judged against.
4. **Shared material is byte-identical.** Literature entries and any other
   material the intake authors once must appear character for character the
   same in every variant that uses them, and the brief projections must carry
   the shared body verbatim.
5. **The intake reached the bundle where it was meant to.** Byte-identical
   projections and matching point counts can both pass while a criterion was
   simply dropped, so check the intake's three-way split by hand: every
   criterion under `### Interpretation For The Student` appears in the brief,
   every one under `### Assessable As An Assignment Point` is covered by a
   point of this variant or is explicitly deferred to the other variant, and
   nothing under `### Rationale Only` became an obligation in either artifact.
6. **Coupling.** The brief's point count, milestones and semestral obligation
   match its own variant's assignment.
7. **Form.** One language rendering per document, the FIT IS field set and
   order from `templates/assignment-formal.md`, the semestral-requirement field
   filled. The rendering is `cs` or `en` and matches `Thesis language:` in
   `case.md`, with `cs` or `en` for a Slovak thesis. When the thesis language is
   `auto` or empty, list the language as a manual check: the operator confirms
   the CZ/EN switch at the end of the FIT IS form.
8. **Unresolved values.** Any unresolved marker in the value position is a
   publication blocker; name each one.
9. **Adopted assignment.** When `Important constraints:` in `case.md` states
   that the assignment is issued in FIT IS (see `docs/assignment-authoring.md`
   `## Adopting An Issued Assignment`), check the issued fields against the IS
   PDF it names for verbatim transcription instead of reviewing them as
   authoring; items 1 to 3 then apply only to the fields still editable,
   including any issued point the operator decided to change, which `case.md`
   records and which is reviewed as authored text. A
   weakness of an issued field the operator cannot edit is a limitation, never a
   blocking finding: write it in your findings artifact under limitations, for
   the parent to carry into the record's `limitations`. Only a transcription
   error, an editable field, or the brief can block. The IS PDF is not bound by
   the approval record, so state the transcription check as a reading you made.
10. **Layer discipline.** No supervision convention or personal phrasing in
    `notes/topic_intake.md`, and no factual field value taken from a profile.
    Provenance of a value cannot be read off the finished bundle: report a
    suspicious value as unverified provenance for the operator to confirm, never
    as a passed check.
11. **The brief as a text for the student.** Items 4 to 6 can all pass on a
    brief its student finds hard to read. So read the projection once, as a
    student who knows only the assignment, against
    `docs/assignment-authoring.md` `## The Brief As A Text For The Student`.
    List:
    - every sentence that grades the student's experience or ideas without
      informing;
    - every fact stated in more than one place, with both locations;
    - every abbreviation or term left unexplained at first use, including the
      platform's and the project's own acronym names;
    - every source shown as an identifier rather than a title;
    - every passage the student does not need at the start, unless the
      effective profile asks for that material up front.

    The rules also cover any length budget in the effective profile. These are
    findings like any other, and they block approval of the brief until
    resolved.
12. **Never the same assignment twice.** Every BP and DP is independent work.
    Compare this variant with the supervisor's other active assignments the
    case store holds: the `outputs/assignment_formal_*.md` of other topic cases
    (`Case kind: topic-proposal`) for the current or the coming academic year,
    the `notes/assignment.md` of the round named in `current-round.txt` of each
    thesis case whose `Supervisor / opponent role:` is supervisor, and any FIT
    IS exports the operator supplied. The other variants of this topic are not
    compared: they are alternatives for one student and share material by
    design (item 4). The intake's `### Sibling Topics This One Excludes` is an
    offering rule for topics offered together, not this check.
    Flag two assignments a reader could not tell apart by title and points;
    for team work, check that each assignment's points delimit the student's
    own part. A duplicate in an editable field blocks; in an issued field the
    operator cannot edit it is a limitation (item 9). Name what you compared,
    state the comparison as limited to what the case store holds, and report a
    case whose status you could not tell as a limitation.

## Outputs

```text
work/reviews/assignment_review_<variant>.md
work/reviews/assignment_approval_<variant>.json
```

The findings artifact is internal operator evidence, never sent.

This role does NOT write a revised assignment. A human transcribes the
assignment into FIT IS, and a machine-revised second copy would leave two
candidate texts for one IS entry. Report findings; the authoring parent applies
them.

The approval record binds the whole bundle, because the outward-facing action
is publishing a bundle rather than a file. Build it with
`thesis_review_workflow.assignment_bundle::build_bundle_approval_payload`
rather than by hand; it is `assignment-bundle-approval-v1` and carries:

```text
schema_version, case_id, variant
files[]                    one {path, sha256} per bundle file, all four
author_agent               who authored the bundle
reviewer_agent             you; must differ from author_agent
reviewer_role, human_reviewer
verdict                    approved/pass only
blocking_findings_count    0; a record with blockers is not an approval
checks_observed, limitations, timestamp, notes
```

Records are pass-only. A review with blocking findings produces the findings
artifact and NO approval; do not write a record with a negative verdict or a
nonzero blocking count, and note that
`scripts/check-assignment-bundle` rejects both on read regardless of how the
record was produced.

Under Claude you do NOT write the record: it is hash-bound, so the parent
writes it under the parent-mediated protocol while you write only your findings.
That makes your findings artifact the sole reviewer-authored evidence, so it
must state your verdict, your blocking-findings count, and the four-file hash
basis you were handed. Without the basis, a bundle edited after your review
could still be recorded as approved against files you never read; the parent
must re-check that basis before writing the record. Under Codex you write both.

Independence is judged on this record: `author_agent` must differ from
`reviewer_agent`. There is no round manifest behind a topic case, so the record
is self-attesting about its author — traceability, not authentication. Take the
author identity from the parent's handover as recorded in your findings
artifact, and if it was not supplied, say so as a limitation instead of
inventing one.

`scripts/check-assignment-bundle <case-id> <variant>` validates the record, and
refuses to consider it at all until `scripts/check-assignment-draft` passes.

## Stop Conditions

- You authored or materially edited any artifact in the bundle: stop, say so.
- Approving is not publishing. Publication to FIT IS and sending the brief stay
  with the operator.

## Return Contract

- paths written, or the concrete reason nothing was written,
- verdict per variant,
- blocking findings, separated from improvements,
- unresolved values found,
- which style layers were actually read, and layer 2 applied item by item,
- limitations and manual checks, including any provenance you could not verify.
