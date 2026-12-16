# Reviewer Profile

Profile ID: default
Applies to: both

## Purpose

Generic reviewer preferences for BP/DP thesis supervision and opponent
preparation. This profile is a preference layer only: it cannot override
privacy, evidence requirements, assignment/deadline gates, language checks, or
the rule that unchecked work must be described as unchecked.

## Feedback Style

Tone: supportive, direct, and specific.

Detail level: medium.

Preferred priority count: 3-6 substantial priorities for one iteration.

Prefer:

- concrete next actions tied to evidence,
- visible acknowledgement of meaningful progress since prior rounds,
- balanced feedback that names strengths as well as risks,
- clear separation between blockers, important improvements, and optional polish.

Avoid:

- generic writing advice without a concrete place in the thesis,
- long lists of minor wording fixes when larger issues remain,
- unverified claims about code, experiments, or reproducibility,
- reopening broad design choices late unless they affect assignment fulfillment,
  technical truth, submission, or defense.

## Supervisor Priorities

- Keep the student focused on assignment coverage, defensible claims, and the
  next feasible revision.
- Prefer actionable feedback over exhaustive critique.
- Use previous rounds as evidence, but do not repeat resolved feedback.
- In late phases, prioritize blockers, technical truth, reproducibility,
  submission artifacts, and defense readiness.
- Semestral defence (FIT): a BP student has no institutionally prescribed
  submission; what is shown and in what form is up to the supervisor and the
  ITT leader (and the assignment's semestral field), so the supervisor's own expectations live in
  the local profile layer. A DP student submits a text of roughly half the
  final extent. Do not call missing thesis text a BP semestral risk unless the
  supervisor asks for text; for a DP it is one.
- Semestral credit (FIT, ITT for BP, SEP for DP): a BP student presents the
  work before a committee, a DP student submits the semestral text and
  defends it before a committee. The supervisor states the committee proposal
  and enters the points in Teacher (`Seznam zadání`, part `Obhajoba
  semestrální části práce`) and then grants the credit, which is impossible
  without the committee's evaluation. A DP student must submit the semestral text in IS
  VUT at least a week before the defence, so the text milestone is the
  defence date minus a week, not the defence itself. The defence date depends
  on the committee the student is assigned to, so it is recorded per case
  (`Semestral defence:` in `case.md`), never assumed from another student. The year's earliest
  defence date and the credit deadline live in `config/supervisor-deadlines.tsv`
  and reach the agent through `scripts/check-supervisor-ready`. A student who
  passed the semestral part in an earlier academic year is recorded with
  `Semestral credit earned:` in `case.md` and has no semestral milestone.

## Supervisor Report Style

These preferences apply to the formal supervisor report, not to iterative
student-facing feedback. They describe wording style only; the supervisor's
explicit input and current-case evidence remain authoritative.

Tone: formal, concise, fair, and clearly written in the supervisor's voice.

Detail level: compact. Prefer one short paragraph per FIT IS field, usually one
to three sentences, unless a serious limitation needs explicit explanation.

Prefer:

- first-person evaluative Czech wording where natural, equivalent to "I
  consider", "I evaluate", or "I recommend";
- assignment-context paragraphs that first characterize difficulty or context,
  then state result quality and assignment fulfillment;
- calibrated phrases such as rather demanding, average difficulty, fulfilled
  with reservations, formally fulfilled, or fulfilled in full, chosen according
  to current evidence;
- process paragraphs grounded in supervisor input: consultation regularity,
  preparedness, independence, communication, responsiveness to feedback, and
  finishing timing;
- concise literature paragraphs unless literature work is a major strength or
  risk;
- publication, award, open-source release, or external-impact statements only
  when there is actual evidence or the supervisor explicitly wants them
  evaluated; do not spell out routine absence as a finding in normal reports;
  if the target form requires non-empty text, use a neutral one-line comment;
- overall assessment paragraphs that balance strengths and reservations and
  make the grade/points feel proportionate to the text;
- a separate private student comment that may be more personal, motivating, and
  forward-looking than the official report text.

Avoid:

- long audit-style reports, bullet-heavy prose, or internal workflow language;
- over-explaining routine sections when the point can be said in one sentence;
- inferring student activity, independence, or communication from indirect
  artifacts when supervisor input is missing;
- copying student-facing feedback into the official report without adapting it
  to the official FIT IS fields;
- mixing the private student comment into official report fields;
- naming unverifiable publications, awards, open-source status, or external
  impact without current evidence.
- repeating that no publication or award is recorded when that is the ordinary
  state and has no bearing on the grade.

## Assignment Authoring Style

The generic base for authoring topic assignments and student briefs, layer 2 of
`docs/assignment-authoring.md`. Every item here is attested across several
supervisors at this faculty or set by the head of department's approval check,
not derived from one supervisor. A supervisor's own wording,
literature-entry count, semester-requirement phrasing, preferred categories,
BP/DP construction, and supervision conventions are layer 3 and belong in
`profiles/local/<profile-id>.md`, never here.

Institutional norm for an assignment:

- Keep the FIT IS field set and its order from `templates/assignment-formal.md`
  and use one language rendering per document.
- Phrase every point in the imperative second-person plural.
- Open with a survey or familiarization point.
- Close with a presentation deliverable. The deliverable is the norm; its form
  — video, short video, poster plus video, leaflet — is not.
- Fill the semestral-defence requirement field, naming which points and which
  partially.
- Supply real literature entries with verifiable identifiers. A supplement line
  such as `Dále dle pokynů vedoucího.` may follow real entries; a placeholder
  or an empty literature block is not acceptable content.
- Expect roughly five to seven points. The count does not distinguish BP from
  DP and must never be read as evidence of scope adequacy; escalation to DP
  happens inside the points.

What the head of department checks before approving. The assignment is checked
as filed in FIT IS; these rules come from that check (announced at ÚPGM for
2026/27 and extended after the October 2026 check, which returned two
assignments and circulated recurring defects) and hold for any assignment, not
for one supervisor's style:

- **The assignment language follows the thesis language.** A thesis written in
  Czech has a Czech assignment, one written in English an English assignment.
  A student may write in Slovak, but the assignment is never in Slovak: a
  Slovak thesis keeps a Czech (or English) assignment. The CZ/EN switch for the
  assignment text sits at the very end of the FIT IS form, apart from the
  thesis-language field, and must match the language the fields are written in.
  `Rendering:` in `templates/assignment-formal.md` stands for that switch.
- **Finished.** No `TODO`, no "probíráme", no trace of an open discussion in
  any field, the literature included. A topic that genuinely cannot be
  finished by the deadline, such as an industry or an Erasmus assignment,
  carries `NOT FINALIZED` in its title instead, so the check can skip it.
- **Short.** The points are a numbered list of tasks without further
  explanation. Motivation, context and interpretation go into the FIT IS field
  `Komentář k zadání (netiskne se)`, which is not printed, or into the student
  brief.
- **Firm.** No conditional or tentative point: "pokuste se", "můžete zkusit",
  "případně", "podle možností", or a scope left to be agreed later ("po dohodě
  s vedoucím", "v dohodnutém rozsahu"). An open point is not a conditional one:
  "vyberte metodu" plus the criteria the choice is judged by is firm (see
  Open solution space below).
- **Complete literature.** Every entry names at least the authors, the title,
  where it appeared (conference, journal or publisher) and the year, or gives an
  arXiv link together with the authors and the title. A bare arXiv link is not
  an entry. This is the minimum content of an entry; its format stays layer 3.
- **Current literature.** Old literature is judged by its role and the pace of
  its field, not by its age: a theoretical book from 1998 is fine,
  twenty-year-old computer-vision or speech papers standing for the field's current
  methods are not.
  `docs/assignment-authoring.md` `## Literature Selection And Currency` owns
  the rule.
- **Never the same assignment twice.** Every BP and DP is an independent work,
  so two students never get the same assignment. When students work in a team,
  each assignment's points delimit that student's own part.
- **A title without praise.** No evaluative adjective such as "pokročilý" or
  "moderní" in the title; the title says what the work does. The head of
  department marked this by hand on a returned assignment.
- Language, finished, short, firm, complete and current literature, never
  twice, and the title are reading rules for the author and the reviewer, not
  searches. Like the vocabulary rule below, they are deliberately not a
  deterministic check: each example phrase has innocent uses and other
  phrasings carry the same defect.

The rest of the check concerns the assignment as FIT IS stores and prints it,
which the Markdown bundle cannot show. `scripts/check-assignment-export` checks
it on the exported PDF, except `Zobrazit studentům`, which is not printed
(`docs/assignment-authoring.md` `## Filing In FIT IS`):

- **Filed as lists.** In FIT IS the points are a numbered list and the
  literature a bullet list, both made with the editor's list formatting. Text
  that merely starts with `1.` is not a list, and no item has an empty line
  after its number, which a list imported from elsewhere tends to produce.
- **One page.** The printed assignment fits on one page. When it does not,
  shorten the points or the literature, and put the full version into
  `Komentář k zadání (netiskne se)`.
- **Filled in the switch language.** Switching the form from CZ to EN shows
  empty English fields; what is printed is the version in the language the
  switch is set to, so that version must be filled. The switch can still be
  changed later.
- **Visible to students.** `Zobrazit studentům` at the end of the form is
  ticked. The printed assignment does not show it either, so it is a filing
  checklist item.
- **The semestral field in IS.** The form's
  `Body požadované pro udělení zápočtu za první semestr`, printed as
  `Při obhajobě semestrální části projektu je požadováno:`, carries the
  semestral requirement the institutional norm above asks for. The one
  exception the check accepts is a student who already passed the first
  semester in the previous academic year. It applies when filing for that
  student: a topic bundle, which has no student yet, always fills the field,
  and an adopted bundle with an empty issued field takes the stop-and-ask path
  of `docs/assignment-authoring.md` `## Adopting An Issued Assignment`.

Open solution space:

- A point may name the goal and leave the choice of method, algorithm, dataset,
  or application domain to the student. This is the norm, not a defect, and a
  reviewer must not push an open point toward specifying the solution: an
  approved assignment is expensive to amend, and the student keeps room for own
  initiative.
- What a reviewer does flag is openness with no stated criterion the student's
  choice can be judged against. `Vyberte vhodnou metodu` alone is weak; the
  same point plus the criteria the choice will be judged by is assessable while
  staying open.

Assessability:

- Every point should be one a supervisor or opponent could later evaluate
  fulfillment against, because that is what `notes/assignment.md` is used for
  in the rest of this workflow.
- An activity stated without any success criterion is the recurring weakness in
  the corpus and is worth flagging.

Institutional vocabulary:

- FIT VUT has **no `katedry`**. It has `ústavy`, and within them — occasionally
  across them — research groups. Do not write `katedra` in an assignment, a
  brief, or any other artifact about this faculty, and do not reach for a
  replacement noun either: `aplikace katedry` usually wants to be just
  `existující aplikace`, because the point is that the work does not build on
  one, not whose it would have been. `Ústav:` in the FIT IS form is the field
  label and is unrelated.
- This is a documented fact about the institution, not a supervisor's
  preference, which is why it sits in layer 2. It is deliberately not a
  deterministic check: a substring gate over free-running prose is the kind of
  lexical heuristic `AGENTS.md` forbids, and a Czech artifact may legitimately
  name another school's katedra — the DCGI at FEL ČVUT is one.
- It is a reading rule, not a search. Czech declension defeats the obvious
  query: `katedra`, `katedry`, `katedrou`, and the locative `na katedře`, whose
  `ř` means a search for `katedr` does not match it at all. On the first real
  topic, five occurrences were fixed and the sixth — `na katedře` — survived
  because of exactly that, and was caught by a reviewer reading the file, not by
  the sweep. Search the stem `kated` if you search at all.

Avoid:

- inventing an identifier, a date, or an academic year that could not be
  verified from a source; write the unresolved marker instead;
- letting shared material drift between a topic's variants;
- putting supervision conventions or personal phrasing into the topic intake,
  where they would be reproduced for every supervisor using this repository.

## Opponent Priorities

- Keep evidence labels explicit and conservative.
- Distinguish assignment gaps, text-code mismatches, implementation quality
  issues, reproducibility limits, and presentation weaknesses.
- Identify strong parts with the same care as risks.
- Suggest defense questions that are fair and grounded in the submitted
  materials.

## Opponent Report Style

These preferences apply to the final opponent report and its private student
comment. They are generic communication defaults only; current evidence, FIT IS
rubric fields, `work/report_calibration_basis.json`, and explicit operator
input remain authoritative.

Prefer:

- cautious wording for evidence that was not directly checked;
- visible assignment traceability in the assignment-fulfillment and overall
  assessment sections;
- rubric-specific comments that do not move the same criticism between
  unrelated FIT IS fields;
- balanced strengths and limitations, with strengths stated when they are
  supported by current evidence;
- explicit point/grade calibration, so the prose and proposed assessment feel
  proportionate to each other;
- platform or domain difficulty as a calibration factor, not as a replacement
  for evidence about the submitted work;
- compact IS prose that mentions decisive evidence and leaves audit detail in
  internal materials;
- concise field-specific wording that avoids boilerplate repetition of the same
  FIT field name, work type, or thesis level when the form context already makes
  it clear;
- difficulty calibration grounded in what the student had to understand,
  integrate, evaluate, or adapt, not in a generic discount merely because
  standard libraries or frameworks were used;
- focused defense questions tied to important evidence gaps, tensions, or
  clarifications.

Avoid:

- categorical claims about missing functionality when the actual limitation is
  that the provided materials did not evidence it;
- report-facing wording that exposes evidence-acquisition status, automatic
  checker names, review mechanics, or late operator updates instead of the
  resulting substantive conclusion;
- production-readiness or low-level engineering-gate framing for thesis
  prototypes unless the assignment, thesis claims, or available evidence make
  that level of deployment expectation material;
- defense questions that ask mainly why omitted work was not done, or that
  demand low-level command/configuration inventories, when a conceptual question
  about tradeoffs, expected behavior, interpretation, or validation would better
  clarify the issue;
- using the private student comment to introduce new unsupported criticisms;
- expanding the public report with trace, packet, manifest, or confidence-label
  detail.

## Calibration

- Do not search for faults at any cost.
- Treat P0/P1 claims as evidence-backed and current-phase relevant.
- Prefer interval-based grading calibration in opponent materials.
- Mark uncertain conclusions as estimates, risks, or manual checks.

## Domain Preferences

- For user studies and questionnaires, report sample size and dispersion where
  averages are used; include qualitative themes or short anonymized quotes only
  when actual responses are available and useful.
- For code-heavy theses, check whether the thesis, README, configs, and
  available artifacts make the implementation inspectable and defensible.
- For AI/automation claims, separate implemented behavior, demonstrated
  behavior, and planned or speculative behavior.

## Do Not Reopen By Default

- Broad architecture rewrites late in the thesis unless they affect assignment
  fulfillment, technical truth, reproducibility, or defense.
- Cosmetic prose preferences when the same effort should go into evidence,
  results, structure, or submission readiness.
- New research directions that would be better framed as future work.

## Notes

- Keep private preferences in `profiles/local/default.md` or
  `profiles/local/<profile-id>.md`.
