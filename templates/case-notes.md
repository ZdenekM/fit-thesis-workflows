# Case Notes

Case ID:
Case kind: thesis-review / topic-proposal
Work type: BP / DP / unknown
Academic year:
Deadline mode: standard / deferred
Deadline override:
Semestral defence:
Semestral credit earned:
Thesis language: auto
Student feedback language: cs
Reviewer profile: default
Student:
Working document:
Topic:
Supervisor / opponent role:
Assignment summary:
Important constraints:

`Case kind` defaults to `thesis-review` when the field is absent. A
`topic-proposal` case authors assignments instead of reviewing a thesis, so its
`Work type` and deadline fields stay empty, and `Student` stays empty until a
student takes the topic; see `docs/assignment-authoring.md`. `Working document` is
the link to the student's shared working document (optional); an agent with a
Google Drive connector fetches it from there, see
`docs/optional-connectors.md`. `Semestral defence` is the date (YYYY-MM-DD) of the
student's committee defence of the semestral part (optional); it depends on
the committee the student is assigned to, so it is set per case; for a DP it lets
`scripts/check-supervisor-ready` compute the date the semestral text is due in
IS VUT. `Semestral credit earned` is the academic year (`YYYY/YYYY`) in which
the student already passed the semestral part, an earlier one than the case's;
fill it only when the supervisor confirms it, and the deadline context then
drops this year's semestral milestones (with a `Semestral defence` also
recorded it warns and keeps them).

## Standing Context

-

## Running Notes

-
