# Assignment Authoring

This document is the operator contract for turning an unstructured topic idea
into a publishable FIT IS assignment and a brief the student can start from.
Everything else in this repository measures a thesis *against* an assignment;
this is the one workflow that produces one.

Because `notes/assignment.md` is what `scripts/check-assignment-coverage`,
supervisor feedback, opponent materials, and the `Rozsah splneni pozadavku
zadani` rubric item in `docs/fit-is-rubric.md` all resolve against, the
governing question for a newly authored assignment is: *could this repository's
own opponent pipeline evaluate a finished thesis against it.* An assignment
point that is not verifiable returns a year later as an ungradable fulfillment
claim.

## The Topic Case

Assignment authoring happens in its own case under ignored `cases/`, marked by
`Case kind: topic-proposal` in `case.md`. `Case kind` defaults to
`thesis-review` when the field is absent, so existing cases are unaffected. A
topic-proposal case has no work type and no deadline, and no student until one
takes the topic: `Student:` in its `case.md` stays empty until then and is filled
once the student is known (the brief's hand-over PDF copy is then named by their
surname).
The thesis readiness gates do not apply to it and are not run against it.

The accepted values live once in
`thesis_review_workflow.metadata::CASE_KINDS`, read through
`thesis_review_workflow.metadata::case_kind`.

## Adopting An Issued Assignment

A supervisor who adopts this pipeline usually brings assignments that are already
issued in FIT IS, often with a student on them. Such an assignment takes the same
path as one authored here, so a student's starting brief has exactly one route:
a topic case, its draft check and bundle approval, `scripts/render-brief`, and
`scripts/promote-assignment` into the student's thesis case. A starting brief is
never authored inside a thesis case: there it has no structure check, no approval
and no renderer.

What changes for an adopted assignment:

- **Source.** The IS PDF of the issued assignment goes into the topic case's
  `inputs/`, and `outputs/assignment_formal_<variant>.md` carries its field values
  verbatim inside the `templates/assignment-formal.md` structure, except fields
  the operator decided to change; a label or section that does not fit that
  structure is a transcription defect to fix. Only fields the operator can still
  edit in IS are authored, typically `Literatura:`. Which fields those are is the
  operator's answer, not an assumption: an assignment not yet approved in FIT IS
  may still be editable as a whole, so ask before treating the points as frozen.
  `Important constraints:` in `case.md` states that the assignment is issued in
  FIT IS, names the PDF in `inputs/`, lists the fields still editable, and names
  each issued point the operator changed; that statement is what tells the
  reviewer the variant is adopted and which differences from the PDF are
  deliberate. A changed point is authored text and is reviewed as authoring.
  Opening a topic case is still manual (see `TODO.md`, "Give a topic-proposal
  case real tooling.").
- **Intake minimum.** `Variants:` names only the issued variant. The issued
  points go under `### Assessable As An Assignment Point`, the supervisor's
  reading of them under `### Interpretation For The Student`, and every
  literature entry the assignment will carry, issued or newly authored, under
  `## Citable Artifacts`. `## Motivation` and `## Context And Starting Point` come
  from the issued text and the operator.
- **Brief.** Written for the student who has the topic, and after a first meeting
  it may carry what was agreed there, as `####` subsections of the content
  sections (`## Brief Language`). It uses the same contract as any brief.
- **Issued content the operator cannot edit is not re-authored.** A transcription or brief defect is
  fixed. A weakness of an issued field the operator cannot edit is reported as a
  limitation, never as a blocking finding. If such a field fails a deterministic
  check of `scripts/check-assignment-draft` (for example an empty semestral
  requirement), stop and ask the operator; there is no override.
- **Two separate end points.** Rendering the approved brief ends the preparation.
  Promotion with `--issued` asserts more, that the student received the brief and
  that the IS assignment now matches the approved variant, so it runs only after
  the operator confirms both; record the date and IS state with `--issued-note`.
- **An existing assignment context.** Every thesis round already has a
  `notes/assignment.md`, and `--replace` overwrites all of it. Before replacing,
  copy it in that round to
  `work/assignment_source/<topic-case-id>__<variant>__prior_assignment.md`, beside
  the approval copy promotion retains there. Pass `--replace` only once the
  operator confirms the promoted variant supersedes it (an unfilled template
  does), and afterwards carry over any private notes or coverage hints the new
  file lacks.

## The Variant Bundle

A topic carries N assignment variants — today `bp` and `dp`. The variant is a
first-class identifier, not a filename suffix. Per topic there is one intake;
per variant there is one assignment, one brief, one approval record, and one
promotion.

```text
cases/<topic-case-id>/
  case.md                                  Case kind: topic-proposal
  notes/topic_intake.md                    source, from templates/topic-intake.md
  notes/student_brief.md                   source, from templates/student-brief.md
  outputs/assignment_formal_<variant>.md   from templates/assignment-formal.md
  outputs/student_brief_<variant>.md       projection of notes/student_brief.md
```

The projection has a fixed shape, so a checker can compare it exactly instead
of inferring which text belongs to which variant:

```text
<title> - <variant>

<the ## Shared Brief body of notes/student_brief.md, verbatim>

<delta heading> - <variant>

<that variant's ### <variant> delta body, verbatim>
```

Both wrappers are language-bound, because the student reads them: `cs` uses
`# Úvodní podklad k tématu` and `## Specifika varianty`, `en` uses
`# Thesis Topic Brief` and `## For This Variant`. Neither is spelled like a
neutral source wrapper, so a wrong-language heading can be forbidden anywhere in
the document rather than only at the positions a wrapper may occupy.

Nothing else belongs in the file, the title line included: the checker compares
the WHOLE projection against that document, because an obligation written into
the title survived a comparison of the two bodies alone. One variant's delta may
also legitimately contain another's as a prefix, so the boundaries are marked
rather than guessed.

Two of these are per-topic SOURCES and are never sent anywhere: the intake and
the brief source. The outputs are per-variant. An assignment is authored
directly as an output, one file per variant, because the whole document differs.
A brief is not: `outputs/student_brief_<variant>.md` is a **projection** of
`notes/student_brief.md` — its shared body verbatim, plus that one variant's
delta, and nothing of the other variant. Authoring two whole briefs is the
drift this shape exists to prevent; in the probe roughly 85% of two briefs for
one topic was identical text.

Artifact names are language-neutral because both artifacts have a configurable
output language, so a Czech filename would misname the English case.

Shared material is authored once in the intake and must appear byte-identically
in every variant that uses it — literature entries above all. In the corpus, one
BP/DP pair sharing three literature entries cited two of them differently
between the variants; a variant-aware structure is what makes that mechanically
checkable.

`Depends on topic:` in the intake means another topic must exist or be taken
first. It is *not* the same as sibling exclusion: two topics offered in the same
round that a student must not take together are recorded under
`### Sibling Topics This One Excludes`. The distinction matters because a
dependency is a supervision risk while an exclusion is an offering rule.

## Literature Selection And Currency

Apply this semantic check when recommending literature, revising an assignment bibliography, or reviewing material citations. A chat-only request for recommended literature needs the same source judgment, without implying authoring a whole assignment bundle or creating a thesis case.

- Identify each recommended source's role: foundational concepts, research methodology, empirical evidence from a particular period, or coverage of technologies and current capabilities. Assess currency against that role, the assignment or claim, and the pace of the relevant field.
- For time-sensitive topics, compare relevant recent research, reviews, and primary tool documentation before choosing sources. Assess the balance of the whole list; a collection of individually useful older works can still leave current approaches uncovered. Do not require replacement candidates for every foundational or methodological source, exhaustive acquisition, an age quota, or a fixed publication-year cutoff.
- Verify bibliographic dates from authoritative records. When a review's currency matters, inspect its search cutoff or period covered where available; a recent publication year does not establish recent coverage. If the coverage could not be established, say so. Document tool versions or access dates when the recommendation depends on current software behavior.
- Retain older foundational or methodological works when their specific contribution remains useful, and state that role. Treat older empirical findings as evidence about the studied sample, setting, and period; they do not by themselves establish present-day adoption, prevalence of problems, or technology limitations. Compare newer evidence when those present-day claims matter.
- For an assignment's literature, the head of department's approval check at ÚPGM gives the calibration (`profiles/default.md` `## Assignment Authoring Style`): a theoretical book from 1998 keeps its place, twenty-year-old computer-vision or speech papers do not. That is the role-and-pace rule above, not an age cutoff: the book stays because its role is foundational theory, the papers go because their role would be the current methods of a field that has moved on.
- Prefer relevance and evidence quality over novelty alone. Neither a familiar classic nor a newer article earns a place solely through its age. Explain material retention, replacement, or supplementation decisions and any remaining gap in current coverage.
- When the topic builds on an existing platform, system, dataset, or model, ask the operator which publications describe it and the upstream components it reuses (for example a model or library taken from another project). The answer can also live in the platform's own files, such as a citation file or the references in its README, but those need not exist; do not conclude that there is no such publication because none was found there. Record what the operator said, or that the operator knows of none.
- Search where the technique is used, not only where it is studied. A technique may still be used and published in application domains even when its originating research community has moved on, and those sources matter for the survey and the recommendations an assignment asks for. A negative finding about currency names the venues and domains searched; a claim scoped to one community is worded as such.
- Bound conclusions by what was actually read: metadata verifies bibliographic facts; an abstract may support candidate relevance, but it does not establish detailed coverage or present-day superiority. Record partial access and unknown coverage without treating inaccessibility as irrelevance. Citation-review source-acquisition obligations remain in `.agents/skills/thesis-literature-citation-review/SKILL.md`.
- Keep every source read in full in the shared literature library (`cases/README.md` `## Literature Library`), and look there before fetching one again. The brief's sources come back in the student's later rounds.

In a topic bundle, keep the concise role and currency rationale in the intake's existing relevance notes; the formal IS literature field contains the references. Reviewers record material currency findings in their existing review artifact. For chat-only recommendations, state material selection reasons and limitations in the response. Currency remains agent judgment, not a deterministic age or free-text gate.

## Three Style Layers

Only the first layer is fixed.

1. **School form** — the FIT IS field set and its order, in both the Czech and
   the English rendering. Tracked in `templates/assignment-formal.md`. Not a
   preference.
2. **Generic quality base** — `## Assignment Authoring Style` in
   `profiles/default.md`. Derived from what a cross-supervisor corpus attests
   as institutional norm plus documented FIT rules, never from one supervisor.
3. **Personal style** — the same section in an ignored
   `profiles/local/<profile-id>.md`: wording, literature-entry conventions,
   semester-requirement phrasing, BP/DP variant construction, preferred
   categories, and the supervision conventions rendered into a brief. Absent
   section means the generic base applies unchanged.

`profiles/README.md` `## Assignment Authoring Boundary` owns the rule for what
may enter the tracked default. Factual field values are case data, never
profile content.

## Brief Language

A brief is the only student-facing artifact this workflow produces, so it
follows `Student feedback language` in `case.md` — never the thesis language,
and never the assignment's `Rendering:`. The field defaults to `cs`, and an
unsupported value is refused rather than defaulted.

That field selects the brief's heading set, and
`scripts/check-assignment-draft` applies the same three rules
`scripts/check-feedback-language` applies to student feedback: the required
headings of the declared language are present, no ASCII-folded spelling of a
Czech heading appears, and no heading of the other language appears. The third
rule is the one that catches a Czech brief carrying an English section copied
verbatim into its projection — the other two, and the whole-document comparison
above, all pass such a file.

The source and a projection have different required sets on purpose. The
source's `## Shared Brief`, `## Variant Delta` and `### <variant>` are neutral
authoring structure the student never sees; a projection carries the
language-bound title and delta heading instead.

The outline is fixed, but a brief may carry its own subsections: `####`
headings under a content section or inside a variant's delta, which the PDF
layout prints one level below their section. Material a first meeting produced,
further reading, or scenarios belong there. `###` is reserved for the fixed,
checked outline: a `###` heading in the brief that is not one of its content
headings (or, under `## Variant Delta` of the source, the `### <variant>` wrapper
of a declared variant) is a finding of `scripts/check-assignment-draft`. Inside
a delta it would also end the delta body, so the text after it would reach no
projection.

## The Brief As A Text For The Student

The student reads a brief once, from start to end, to get going. Every rule
below serves that reader. They are measured on a seven-page brief whose student
asked for three things: no flattery, no repetition, and an explanation of the
abbreviations they did not know.

- **The student's experience and ideas are content; evaluating them is not.**
  Build on what the student has seen and proposed, and say concretely where
  each idea leads: to the core of the work, to a supporting feature, or out of
  scope. Do not grade it. Sentences such as "a good start", "valuable for your
  work", "interesting, but", or "your idea matches a real problem" carry no
  information, and the student reads them as flattery. When evidence supports
  an idea, state the evidence and leave the conclusion to the student.
- **One home per fact.** Own `####` subsections easily overlap the fixed
  sections. An idea triage restates the boundary that `What Is Out Of Scope`
  owns. Lessons from earlier evidence restate how the evaluation point should
  be read. A reading-list annotation restates a suggested direction. Choose one
  home for each fact; elsewhere, name that section or leave the fact out.
- **Every abbreviation and specialist term is explained on first use, or it is
  left out.** The test is the student's expected background, not the author's.
  Names of the platform and project the work builds on count too: spell out an
  acronym name even when the student has used that platform, because using a
  system does not mean knowing what its acronym stands for. In the measured
  brief, the platform's own acronym was the one the student could not decode.
  Questionnaire names, standards, and field acronyms come next. If the student
  does not need a term at the start, leave it for the meeting where it matters.
- **The brief offers insight; the decisions stay the student's.** Where a question is
  the student's to answer (which classes of problems to cover, which method, where a
  borderline problem belongs), name the question and the considerations and leave the
  choice open. When sibling topics share a border zone, mention the overlapping problem
  in both briefs and let each student take what fits their angle; keep hard exclusions
  only for another topic's core, and do not ask the supervisor to arbitrate borders in
  advance.
- **Do not explain what this student already knows.** Routine terms of the student's
  study level (for a DP student, a pull request or CI) and how to use a platform they
  have worked with need no explanation; the platform's own acronym is still spelled
  out, as the abbreviation rule says. For a returning student, keep the platform introduction to the common
  ground the brief's requirements rest on.
- **Sources follow the short-link form of student feedback** (see
  `.agents/skills/thesis-supervisor-feedback/SKILL.md`
  `## Priority And Wording Rules`). The title is the link label. An identifier
  such as `doi: 10....` never appears as visible text, not even inside a link
  label. Each source gets about one sentence on what the student will take
  from it. A source the author knows only from its abstract is not recommended
  reading.
- **Carry what the start of the work needs**, plus the interpretation the
  assignment cannot carry. By default, material for a later phase, such as the
  design of the final study, waits for the consultation that reaches it. The
  effective reviewer profile may ask for some of it up front, and then it
  belongs in the brief.

These rules are a reading made by the authoring agent and its reviewer, not a
deterministic check. A lexical gate over free-running prose is what `AGENTS.md`
forbids. A supervisor's length budget is layer 3 and lives in their profile.

## Where A Success Criterion Lands

A criterion for what would make the finished work good has three possible
homes, and choosing between them is the authoring decision this workflow exists
to make explicit.

- **An assignment point.** The criterion can be phrased so that a supervisor or
  opponent could later evaluate fulfillment against it.
- **Intake rationale.** The criterion explains why the topic is worth doing but
  is not assessable as written. It stays in the intake as the author's
  reasoning and becomes an obligation nowhere.
- **Brief interpretation.** The criterion is something the student must
  understand to read the assignment correctly, but no assignment point can
  carry it in the form the school form allows.

The third home is why **a brief is not derived from its assignment**. In the
probe that produced this contract, the criterion "a zero count of out-of-seam
edits is not the success condition; a complete and justified enumeration is"
fit the intake as rationale and the brief as interpretation, and fit no
assignment point's style at all. A workflow that generated the brief from the
assignment would have lost it.

The brief is nonetheless coupled to its variant's assignment: it restates the
point count and the semestral obligation, so adding a point to an assignment
stales its brief. That coupling is why one reviewer role holds both artifacts.

## Open Solution Space Versus Assessability

These two pull against each other and the resolution is fixed in layer 2.

A point may name the goal and leave the choice of method, algorithm, dataset or
application domain to the student. That is institutional norm, attested across
supervisors, and it has a cost reason that holds for anyone at this faculty: an
approved assignment is expensive to amend, so an open point survives a change of
direction that a specified one would not. It also leaves the student room for
own initiative.

So openness is never flagged as a defect, and a reviewer must not push an open
point toward specifying the solution. What is flagged is openness with **no
stated criterion the choice can be judged against**. `Vyberte vhodnou metodu`
alone is weak; the same point plus the criteria the selection will be judged by
is assessable while staying open.

## Unresolved Values

An agent must never invent a factual value — an identifier, a date, an academic
year. Where a value could not be verified from a source, write the literal token
`UNRESOLVED:` followed by what is missing, **in the value position**.

The value position is what makes the marker mechanically detectable, and it is
the whole rule: a line counts as unresolved when, after an optional `- ` bullet
and an optional `Label: ` prefix, its content begins with `UNRESOLVED:`. A
mention of the token anywhere else on a line — in instructions, in a code span,
mid-sentence — is prose about the marker and is not one.

```text
Identifier: 10.1109/RO-MAN.2019.8956307      resolved
Identifier: UNRESOLVED: no DOI on the publisher page      unresolved
- UNRESOLVED: academic year not confirmed by the operator      unresolved
Use `UNRESOLVED:` when a value cannot be verified.      prose, not a marker
```

That rule is `thesis_review_workflow.metadata::UNRESOLVED_VALUE_RE`, read
through `thesis_review_workflow.metadata::unresolved_values`. The templates
therefore keep their own instructions about the marker without ever tripping it,
and the checker in the later slice consumes the same rule rather than
re-deriving one.

The marker is a **publication blocker**: an unresolved value anywhere in a
variant's bundle means that bundle may not be published to FIT IS and its brief
may not be sent.

`UNRESOLVED:` is distinct from the `TODO:` markers used elsewhere in
`templates/`. `TODO:` marks a slot the operator has still to fill in; only
`UNRESOLVED:` records that a specific fact was looked for, not found, and must
not be guessed.

## What Is Checked Deterministically

`scripts/check-assignment-draft <case-id> [variant]` decides everything about a
bundle that needs no judgment, so a review round is not spent counting fields:
the case kind, exactly one rendering block with its full FIT IS label sequence
in order, a numbered point inside the points section, a filled
semestral-requirement field, unresolved values, a usable variant identifier, and
each brief projection matching the canonical shape above exactly.

It also requires each **structural heading to occur exactly once** — the brief
source's and each projection's required headings, and the assignment's six
sections. Every other rule reads a document through its first match: the section
readers stop at the next heading, and the language check collects headings into a
set. So a file carrying its whole body twice satisfied the required set, the
forbidden set and the canonical projection comparison, because the projection was
generated from the first copy. That is not hypothetical — an edit anchored on a
string that also appeared in the operator note above `## Shared Brief` spliced the
body in twice and the whole check passed. Counting enumerated headings is
structural, not lexical: it never reads prose.

There is deliberately no separate cross-variant equality check. Every literature
bullet must equal an intake entry exactly, so two variants citing one work
necessarily cite it identically; requiring identical membership instead would
reject a DP that legitimately cites one more work than its BP.

Literature is checked by **provenance, not by wording**. Every literature
bullet must equal an entry the intake's `## Citable Artifacts` authored, every
such entry must carry an identifier that is not an unresolved value, and at
least one must exist. The one line allowed not to come from an entry is the one
declared in the intake's `Supplement line:` field — recognised because it was
declared, never because a checker matched its text. This matters because the
corpus placeholders (`Bude doplněno.`, `Dle doporučení vedoucího.`) are ordinary
Czech sentences, and `AGENTS.md` forbids a free-text heuristic from becoming a
gate.

Structural provenance proves an entry came from the intake. It never proves the
identifier resolves to a real work; that stays with the reviewer and the
operator.

What the checker deliberately does NOT decide: assessability, whether an open
point states a criterion the choice can be judged against, tone, topic quality,
anything derived from point count, and the reading rules the head of
department checks before approving (language, finished, short, firm, complete
and current literature, never the same assignment twice, a title without
praise; `profiles/default.md` `## Assignment Authoring Style`). Those belong to
`.agents/skills/thesis-assignment-review/SKILL.md`.

Nor does it decide how FIT IS stores the filed assignment. That half of the
head of department's check is decided on the exported PDF by
`scripts/check-assignment-export`; see `## Filing In FIT IS`.

## The Bundle Approval

`scripts/check-assignment-bundle <case-id> <variant>` is the gate before
publishing a variant to FIT IS or sending its brief. It refuses to look at an
approval until `scripts/check-assignment-draft` passes — an approval over a
structurally broken bundle reads as reviewed, which is worse than none — and
then validates `work/reviews/assignment_approval_<variant>.json` as
`assignment-bundle-approval-v1`. The reviewer's findings live beside it in
`work/reviews/assignment_review_<variant>.md`. The record requires:

- every one of the four bundle files bound by path and content hash, and no
  file outside the bundle;
- an approved verdict with `blocking_findings_count` zero, checked when the
  record is read and not only when it is built, because a record is a file
  anyone can write;
- `author_agent` different from `reviewer_agent`.

A hash mismatch is how "material edits after review reopen draft state" is
enforced: change any bound file and the check names it.

`scripts/render-brief <case-id> <variant>` renders the approved projection to
`outputs/student_brief_<variant>.pdf` for handing to the student, with the
student-feedback PDF's template. Its gate is this check, re-run on the exact bytes
it renders; without it the command refuses and removes any earlier PDF, and
`--draft` writes a stamped preview to `work/` instead. Everything printed comes
from bound files: the projection, and the masthead's official title from the
variant's formal assignment (`Název:`/`Title:`), never `Topic:` in `case.md`. The
layout drops the projection title into the PDF masthead, sets the content headings
level with the delta heading, and drops the ` - <variant>` suffix the masthead
already states; it matches only the headings of the declared brief language, so
the Markdown contract above is unchanged. The projection is read without Pandoc's
front-matter and citation extensions, so a `---` fenced field block or an `@name`
in the body prints as written. Because a topic case has no operation log, each
approved render writes `work/student_brief_<variant>_pdf.json` with the approval
record's hash, and a later `--draft` removes an `outputs/` PDF that record does not
tie to the current approval. Beside the PDF the command places an identical copy
named for handing over, `outputs/<date>_<surname>_<work type>_<kind>.pdf`
(`podklad-k-tematu` or `topic-brief`), dated by the render and named by the case
ID while `Student:` in `case.md` is empty; it is removed and replaced with the
variant's PDF. Rendering is not sending.

Two limits, stated rather than implied. Independence here rests on the record's
own `author_agent`: unlike a review round, a topic case has no
`work/review_manifest.json` recording who generated what, so the field is
traceability, not authentication. And `checks_observed`, `limitations` and
`timestamp` are audit metadata — they record what a reviewer said it did and
establish nothing about whether a semantic review happened. That is why the
operator reading stays part of the gate.

## Filing In FIT IS

The head of department approves the assignment as FIT IS prints it, and the
bundle cannot show how IS stores it: points pasted as plain text `1. …` and the
same points formatted as a numbered list read alike in Markdown and differently
in the printed assignment. Filing an approved variant therefore ends with a
check of the export.

- File the approved variant as `templates/assignment-formal.md` describes:
  points without their numbers, formatted as a numbered list; literature
  formatted as a bullet list; the CZ/EN switch set to `Rendering:`; the
  semestral field filled; `Zobrazit studentům` ticked.
- Export the assignment PDF from FIT IS into the case's `inputs/`, for example
  `inputs/is_export_<date>/`, and run
  `scripts/check-assignment-export <pdf>... [--language cs|en] [--allow-empty-semestral]`.
  It reads the `pdftotext -layout` text of each PDF and fails on more than one
  page; a header that is not a FIT IS assignment header, or another rendering
  than `--language`; an empty title; points that are not a numbered list (a
  number at the label column, a number alone on its line with the text below
  it, lines that do not hang under the point's text, numbering not consecutive
  from 1); literature that is not a bullet list or whose lines do not hang
  under the entry's text; an item that carries a typed marker of its own
  inside the list (`1. 1. …`, `• - …`), which is what pasting the Markdown with
  its markers and then applying the list button prints; and an empty semestral
  field.
- `--language` is optional so a batch of mixed exports can be checked at once;
  without it the command says that the rendering was not compared with the
  thesis language. `--allow-empty-semestral` is for a student who already
  passed the first semester in the previous academic year. It applies to every
  PDF of the run, so pass it with that student's export only; each empty field
  it accepts is printed as a note.
- The labels come from `assignment_draft.RENDERINGS`, the one source
  `scripts/check-assignment-draft` and `templates/assignment-formal.md` share,
  which carries the title label and the line that opens the footer for this
  check. A field ends only at a label that comes after it in the form, so plain
  text inside the semestral field that starts like another label stays
  content.
- It reads geometry and list markers, never wording. The title rule, complete
  and current literature, and never twice stay with the reviewer.
  `Zobrazit studentům` is not printed, so the command only reminds the
  operator of it. List columns are compared with a tolerance of one, because
  `pdftotext` rounds positions to character columns; the label column is
  exact. Two limits follow from geometry: indented typed text that never wraps,
  or wraps within a column of the item's text, cannot be told from a list; and
  a sub-list inside a point is not modelled, so a nested item under the point's
  text reads as part of the point and one indented deeper as a line that does
  not hang under it.
- It takes PDF paths rather than a case id: an export is checked wherever it
  lies, including an assignment that never had a topic case.
- A failure is fixed in FIT IS and the PDF exported again; there is no
  override. When a fix changes the text, as a shortening for the one-page rule
  does, the bundle changes with it and goes back through review.

## Promotion Into A Thesis Case

`scripts/promote-assignment <topic-case-id> <variant> <target-case-id>
[round-id]` writes the approved variant into the target round's
`notes/assignment.md`, the artifact every other workflow measures the thesis
against. It refuses on four independent grounds, and passing three is not
enough:

- **Approval.** `scripts/check-assignment-bundle` must pass for that variant.
- **Issuance.** `--issued` is required, and it asserts something the approval
  does NOT: that this variant is the student's effective assignment and its
  brief was supplied. An approval says a variant may be published. Promoting on
  approval alone would have every later round grade the student against
  requirements they never received, and no readiness check can see the
  difference, because `check_round_ready` reads section content.
- **Target fitness.** The target must be a `thesis-review` case with a real
  round and a `Work type` matching the variant. `unknown` is refused too:
  promotion is the moment the work type is knowable.
- **Containment.** The resolved case must sit under the resolved `cases/` root.
  `.gitignore` protects the lexical path, so a `cases/<id>` linked to somewhere
  else would carry private content out of the protected tree while every other
  check passed.

`--replace` lifts exactly one refusal — an existing `notes/assignment.md`, which
a case may already have been reviewed against — and no other.

The generated file records `Assignment source:` with the topic, the variant and
the approval record's sha256, plus `Assignment source record:` naming the copy
of that record retained in the target round. The copy matters because there is
one approval path per variant: a later re-approval overwrites the record the
hash refers to, and a hash with nothing behind it is an identity, not an
archive. The promotion is also appended to the target round's operation log; the
topic case has no round and therefore no log of its own.

Promotion is once per case, not once per round. `scripts/import-round` carries
the newest earlier round's `notes/assignment.md` into a follow-up round, together
with the retained record its `Assignment source record:` line names and the
round-relative artifacts its two formal sections name, and adds an
`Assignment carried from:` line naming the source round and the source file's
sha256 (`docs/operator-reference.md`, `## Druh Roundu A Import Vstupů`). The
`Assignment source:` line therefore stays true in every later round, and
`--replace` is needed only when a different variant supersedes the carried one.

The brief projection becomes `## Private Assignment Notes For Student`, which is
what that section already means. Its headings are demoted on the way in:
`check_round_ready` ends a section at the next H2, and the projection carries
one, so a verbatim copy would cut the section in half.

## Case Doctor On A Topic Case

`scripts/case-doctor <topic-case-id>` reports the intake, the variants and each
variant's draft and bundle status, and runs no thesis gate. It branches before
the round resolution that otherwise fails immediately on a case with no
`current-round.txt`. It replaces no gate; it is a read-only snapshot.

## What This Workflow Does Not Decide

- It does not score topic quality, novelty, or difficulty. No deterministic
  check in this repository judges whether a topic is a good topic.
- It does not infer work type or scope adequacy from point count. The corpus
  shows five to seven points for both BP and DP.
- It does not modify any thesis readiness gate. `scripts/check-supervisor-ready`
  and `scripts/check-round-ready` are not part of authoring.
