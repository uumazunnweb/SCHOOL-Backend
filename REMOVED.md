# REMOVED / CHANGED for the single-school DARUSSAHABA app

Removed (routes only; the code stays dormant so migrations stay consistent):
- School registration and applications ("Register my school"): `m03` application routes, and the Owner-console routes for approving / rejecting school applications (`m04`).
- Multi-school switching in the frontend; owner console page; teacher-center/vacancy pages (`m05`) are not linked from the app.
- Self-chosen account type at registration: nobody can pick or promote their own role.

Changed:
- Registration: phone and address required, email optional, no account type.
- New `seed_school` (single school from `SCHOOL_NAME`) and public `GET /public/school`.
- New People endpoints: `GET people`, `POST people/<account_id>/assign-role`, `POST people/<account_id>/revoke` (audited).
- Teacher role template trimmed to Classes, Curriculum, Lessons, Hifz, Attendance, Timetable, Assignments, Exams/scores, Results (own classes) and Messages/Announcements.
- Account serializer now returns `is_platform_owner` (used to show the GM-only Security icon).

Bugs fixed on the way:
- Permission patterns with a middle wildcard (`curriculum.*.view`) never matched, so many roles lost access. Fixed with tests.
- Result-sheet workflow used the wrong status field and could not be submitted.
- AI (`m36`) and Search (`m41`) routes were never mounted.
- Circular import of the DRF exception handler made lazy; migrations generated and committed.
