# MODULE COVERAGE (honest status)
> **DARUSSAHABA single-school edition:** school applications / multi-school routes are removed (see REMOVED.md). Older sections below that mention them are historical.

**Source note.** The 29 PAGE `.txt` specifications and the Master Source of Truth were referenced in the build prompt, but only the `.docx` conversation, the BACKEND prompt and the screenshots zip were available when this was built. Coverage below is mapped from the docx + prompt. Where a page's bullet list was not visible, the model/endpoint follows the docx description and is listed under "Needs review against the PAGE files".

**Verification status.** The build environment had no network and no Django, so: the Result engine, Hausa/English score parser, numbering and permission-resolution code were **executed and unit-tested (21 tests passing)**; every Python file was **compiled**; cross-references (FK targets, workflow hooks, permission resources) were **statically checked**. The Django/DRF layer, migrations, the pytest suite in `tests/` and `openapi.yaml` were **not run**. First step for you: follow DEPLOY_RENDER.md step 0 (makemigrations + pytest) and fix anything it reports.

Legend: **Full** = implemented incl. workflow/rules/audit | **Table** = generic engine (CRUD, stats, 360 tabs, workflow actions, permissions, audit, export, soft delete) | **Gap** = not implemented.

| # | Module | Status | What exists |
|---|---|---|---|
| 01 | Identity | Full | register/login/refresh/logout/change-password/me/sessions/reset-requests/home; Member Number; lockout; rotation + reuse detection; duplicate detection; Owner-only reset |
| 02 | Memberships | Full | roles (16 templates, editable), union permissions, `X-Active-Role`, invitations (code/claim/accept/decline/resend/revoke/expiry job) |
| 03 | School registration | Full | applications + docs + duplicate hints + statuses; Owner approve creates school/numbers/roles/formats/setup; Setup Wizard (14 steps) |
| 04 | Owner console | Full | overview, registry, applications, resets, merge/reverse, plans/flags/subscription/invoices(models), audit, health, tickets, announcements, support access, retention run |
| 05 | Teachers Center | Full | profile, visibility, search, shortlist, reveal-contact (quota + logs + notify), signed CV, invite, access log, moderation, vacancies, applicants, suggestions |
| 06 | Foundation | Table + Full | all setup entities; profile, numbering formats, migration pipeline (map/validate/preview/confirm/import for students) |
| 07 | Admissions | Table + Full | lifecycle workflow, public apply, duplicate hints, approval -> Student/enrolment/guardian contact |
| 08 | Students | Table + Full | Student + 360 tabs, auto IDs, QR, enrolment, transfer, suspension, duplicates scan, siblings, digital ID, bulk promotion (preview/confirm) |
| 09 | Family | Table + Full | platform Family/Members, link requests (phone match / school review), guardians + permissions, portal access levels, private suspension history + counters, previous-registration check, recycle bin |
| 10 | Staff/HR | Table | records, documents+expiry, leave, assignments, substitutes, reviews (encrypted), CPD; pending record from accepted invitation; offboarding hook |
| 11-12 | Classes, Curriculum | Table | classes, groups, subjects/books as data, chapters/topics, progress, import job |
| 13 | Lessons | Table | lessons, lesson audio (separate from Hifz), voice-entry draft model. **Gap:** voice-entry NLP for lessons is not implemented (client sends structured fields + transcript) |
| 14 | Hifz | Table | targets, sessions, records (surah/ayah/page/juz, errors, score, audio), progress, reviews, khatmah |
| 15 | Attendance | Full | bulk marking, 9 statuses, school rule-based %, today/week/month/term/session, trends, class comparison, absence notifications, 3-day alert, sync-enabled |
| 16 | Timetable | Table + Full | periods, versions, slots, substitutions, conflict detection (publish blocked) |
| 17 | Assignments | Table | assignments, targets, submissions (text/file/audio), marking states. **Gap:** plagiarism hint field only (no checker) |
| 18 | Assessment | Full | assessments, exams, scores; typed/voice/text/OCR-rows/Excel/CSV -> propose -> confirm; duplicate protection; lock protection |
| 19 | Results | **Full** | engine, rules, compile, validation, preview, workflow (submit/review/approve/lock/publish), corrections, term compile + ranking + GPA, broadsheet, explain, calculation history, versioning snapshots, publish + notify |
| 20 | Reports | Table + Full | templates (layout JSON), report card/transcript/certificate numbering + QR, PDF report card. **Gap:** drag-and-drop designer is data only; PDF styling basic |
| 21 | Fees | Full | structures, invoices, discounts, instalments, payments (manual/Paystack), verify -> receipt -> ledger, refunds, write-offs, disputes, double-entry ledger, statements, trial balance |
| 22-23 | Sales, Inventory | Full | stock engine (never negative), transfers, counts, purchases, POS completion -> stock + separate ledger, returns, cash-up |
| 24 | Payroll | Full | structures, calculation (allowances, overtime, advances, deductions), validation flags, variance, approval chain, payslips, ledger; sensitive-field gating |
| 25 | Communication | Full | announcements + audience targeting + ack tracking, threads/messages, requests (SLA, auto-assign, escalation job), appointments, emergency alerts + ack counts, templates |
| 26 | Documents | Full | types, versions, verification, expiry, shares (time-limited), QR public verify, digital forms/signatures, retention |
| 27 | Transport | Table + Full | vehicles, drivers, routes, trips, pickup logs + parent notices, wrong-bus alert, authorised pickup (PIN/QR). Live location model behind flag; **Gap:** no tracking ingest endpoint |
| 28 | Health | Table + Full | encrypted fields, need-to-know gating, every read logged, alert flag only for others, parent notification |
| 29 | Library | Table + Full | catalogue, copies, members, issue/return/renew, fines, reservations |
| 30 | Assets | Table | register, QR, assignment, transfer approval, maintenance, disposal, verification |
| 31 | Events | Table + Full | lifecycle, registration, QR check-in, consent, resource conflict detection, budget, feedback, summary |
| 32 | Discipline | Table | case workflow, support plans, follow-ups, evidence, appeals, points, awards; confidential notification text |
| 33 | LMS | Table + Full | courses/modules/lessons/versions, auto-enrol, quizzes auto-marked into Assessment engine, progress, live-class links. **Gap:** no video upload processing/live provider adapter |
| 34 | Community/PTA | Table + Full | communities, rules acceptance, official-only posts, moderation, polls, proposals + eligible one-vote, tally, PTA meetings, projects/contributions ledger model, KB articles |
| 35 | Command Center | Full | overview by role, action center, 22-type approval queue, exceptions, briefing, health (no fake overall score), drill-down, activity, tell |
| 36 | AI | **Full** | see DECISIONS.md #6; tools: find_students, student_summary, outstanding_fees, low_attendance, pending_results, missing_scores, class_result_status, count_records, search, KB answers, report-comment facts, events; confirmed writes: enter_scores, mark_attendance, announcement draft, comment draft, task. **Gap:** not exercised against the live API |
| 37 | Automation/Notifications | Full | rules + built-ins (fees overdue, doc expiry, maintenance, result deadline, SLA), preferences, digest flag, delivery log/retry, templates. **Gap:** daily/weekly digest sender not implemented (flag stored) |
| 38 | Analytics | Full | 16 domains, CSV export, scheduled-report model. **Gap:** scheduled report runner/PDF export not implemented |
| 39 | Integrations | Full | API keys (hashed), webhooks (signed, retries), outbox bus, OIDC stubs. **Gap:** API-key authentication class for external callers is not wired (keys are issued/stored) |
| 40 | Security | Full | audit (append-only + triggers), access logs, encryption, retention (Owner-only), person data export |
| 41 | Search | Full | permission-filtered across registry (icontains; no trigram ranking) |
| 42 | Offline sync | Full | push/pull, idempotency, version conflicts (both versions returned), device status |

## Needs review against the PAGE files
Per-page Quick Stats / 360 tab names / quick-action lists were derived from the docx. Field-level differences (extra columns, labels) should be added in `tools/spec_data.py` then `python tools/gen_modules.py` and a new migration.
## Not in scope of this package
Frontend, real SMS/WhatsApp/email providers (console + Termii SMS stub), biometric device drivers (attendance accepts `method=BIOMETRIC|DEVICE` events), speech-to-text, OCR engine, audio transcription, PDF designer UI.
