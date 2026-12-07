# Optional Connectors

Supervisors commonly keep each student's working document as a shared Google Doc,
let students book consultations through a Google Calendar booking page, and get
UI designs as Figma files. When the operator's agent client has Google Drive,
Google Docs, Google Calendar, or Figma connectors, the agent can fetch these
itself instead of asking the operator to download files, recall dates, or take
screenshots.

The connectors are **optional**. Nothing in the workflow may depend on them:
without them the operator downloads the document as `.docx` and states dates in
chat, exactly as before. No workflow script calls a Google API; only the agent
uses a connector, and every result goes through the same commands.

## Recommend Them Once

When a connector would have saved the operator a step in this session (they
attached a downloaded working document, or you had to ask when the next
consultation is) and the matching connector is not available, say once, in one
or two sentences, what enabling it would bring and that it is optional. Do not
repeat the recommendation in the same session and never block work on it.

## Working Document (Drive)

- Find the document from the `Working document:` link in `case.md` (the Doc ID
  is the part of the URL after `/d/`), or by a title search when the field is
  empty; then ask the operator to add the link to `case.md`.
- Before importing, read the file's metadata with rich metadata requested. The
  Drive connector reports `modifiedTime`, the last modifying user and
  `lastCommentedTime` (observed 2026-12-03). They show whether the document or
  its comments changed since the case's last import, not who did what: the last
  modifying user is only the latest editor, possibly the supervisor, and
  `lastCommentedTime` names no author. Take comment authors and dates from the
  import's extract, and state only the activity this evidence establishes.
- Export it as Word (`application/vnd.openxmlformats-officedocument.wordprocessingml.document`)
  and pass the saved file to `scripts/import-working-doc <case-id> <file.docx> <round-id>` for the meeting being prepared. When resuming that meeting, use the import named in its briefing.
  The export carries the comment threads and images, and it is content-identical
  to the operator's manual download. Never import a plain-text export or a Docs
  API text dump: both lose comments and images. A Docs read is fine for a quick
  look, not as round evidence.
- Never edit, comment on, share, move, or trash the student's document.

## Consultation Bookings (Calendar)

- Read events in a bounded window around the task (for example the coming two
  weeks for "when is the next consultation", or the day of a consultation being
  prepared). Match a booking to the case by the student's name from the
  `Student:` field of `case.md` in the event title or attendee name; when the
  match is ambiguous, ask the operator.
- Use what a booking settles: the date of the next consultation, whether the
  student booked one at all, and duplicate or unusual bookings worth mentioning
  to the operator. Record only the agreed consultation date in the round notes.
- The calendar also holds the operator's unrelated meetings. Do not copy any
  other event, attendee, or link into case files or outputs.
- Never create, change, delete, or respond to events.

## Figma Designs

- The Figma connector reads a file only when the operator's Figma account may
  edit it: on a file shared "can view", even reading fails with "you don't have
  edit access" (every attempt on view-shared student files failed this way,
  measured 2026-12). The agent never writes to the file either way.
- Its read calls are rationed by the operator's Figma seat: Figma documents up to
  20 calls a month for View and Collab seats, and 200 a day for Full and Dev
  seats on paid and Education plans. Reviewing one design takes several calls
  (structure, then screenshots of the frames that matter), so a View seat lasts
  for about one review a month. `whoami` on the connector shows the seat.
- Edit access is necessary; whether it is enough for a file that lives in the
  student's own Figma plan is not verified (Figma also requires the account to
  belong to the plan that owns the file). A supervisor who wants the agent to
  read students' designs first tries edit access with one student and checks
  the seat; a standing request to students belongs in that supervisor's
  reviewer profile, never in every brief.
- Without edit access or calls left, use the browser fallback below, and say in
  the briefing that annotations and the frame structure were not read.

## Browser Fallback

For a source no connector can open (a Figma file without edit access, a page
behind the operator's login, a prototype link), the agent may read it in the
operator's browser when the client offers one: page text first, screenshots for
what only the picture shows. It is slower, costs more context, and sees only what
is rendered, so prefer a connector or a file the operator exports. Use it read
only: no typing into, commenting on, or changing anything, and stop at any
sign-in or permission prompt for the operator.

## Privacy

- Connector traffic reaches the agent provider the same way the rest of the
  case already does; no new party is involved.
- Do not store students' e-mail addresses in `case.md`: it is mirrored into the
  optional local RAG index. The student's name and the document link are enough
  to find both the document and the bookings.
- The connector saves the exported `.docx` in the agent client's own storage;
  `import-working-doc` copies it into the case, which is the only copy the
  workflow uses.
