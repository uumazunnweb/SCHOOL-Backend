# Umazun School System - API CONTRACT (binding for the frontend)
> **DARUSSAHABA single-school edition:** school applications / multi-school routes are removed (see REMOVED.md). Older sections below that mention them are historical.

Base `/api/v1/`. JSON, UTF-8. Dates ISO-8601, timestamps UTC `Z`. Money = integer **kobo** + `currency` (NGN). IDs = UUID.
Auth: `Authorization: Bearer <access>` (access 15 min, refresh rotating 30 days). Language: `Accept-Language: en|ha` or `?lang=`.
School routes: `/api/v1/s/{school_id}/...` (caller needs an ACTIVE membership + permission; school must be ACTIVE).

**Lists** `{ "results": [...], "page": 1, "page_size": 25, "total": 123 }` - params `page`, `page_size`(<=100), `q`, `ordering`, `status`, module filters, `?export=csv` (needs `.export`).
**Errors** always `{ "error": { "code", "message", "fields", "request_id" } }`. Codes: validation_error, unauthenticated, forbidden, not_found, conflict, rate_limited, locked, must_change_password, membership_suspended, school_not_active. Extra keys may appear inside `error` (e.g. `code_detail: "possible_duplicate"`, `matches`, `allowed`, `server_version`).
**Idempotency**: send `X-Client-Mutation-Id` on POST/PUT/PATCH/DELETE; replays return the stored response with `X-Idempotent-Replay: true`.
**Optimistic concurrency**: PATCH/PUT may include `base_version`; mismatch -> 409 `conflict` with `server_version`.
**Soft delete**: `DELETE` archives (status ARCHIVED); `POST .../{id}/restore` restores.

## Generic resource routes (every table-driven module)
`/s/{id}/{module}/{resource}` - e.g. `/students/students`, `/fees/invoices`, `/attendance/attendance-records`.
- `GET` list, `POST` create, `GET/PATCH/DELETE {pk}`, `POST {pk}/restore`
- `GET stats` (Quick Stats), `GET meta` (fields, workflow, actions, tabs)
- `GET {pk}/360` (header + latest per tab) and `GET {pk}/tabs/{tab}` (full paginated tab)
- `POST {pk}/actions/{name}` (workflow quick actions) and `POST {pk}/transition {to, reason}`
Exact resource list and fields: `DATA_MODEL.md`. Permission per resource/action: `PERMISSIONS_MATRIX.md`. Status machines: `WORKFLOWS.md`.

## Platform (no school)
| Method | Path | Notes |
|---|---|---|
| POST | /auth/register | `full_name,email?,phone?,password,account_type(person|teacher),confirm_not_duplicate?` -> tokens + user. 409 `conflict` + `code_detail: possible_duplicate` + masked `matches[]` |
| POST | /auth/login | `identifier,password` -> `access,refresh,user,memberships[],must_change_password`. 5 failures -> 423 `locked` |
| POST | /auth/refresh, /auth/logout, /auth/change-password | |
| GET/PATCH | /auth/me | includes memberships and available role views (`X-Active-Role` header selects one) |
| GET/DELETE | /auth/sessions, /auth/sessions/{id} | |
| POST | /auth/password-reset-requests | always 202 (does not reveal accounts). **Only the Owner executes resets** |
| GET | /home | Personal Home |
| GET | /invitations/mine | |
| POST | /invitations/claim {code} ; /invitations/{id}/accept|decline | |
| POST/GET/PATCH | /school-applications ... `/mine`, `/{id}/submit`, `/{id}/respond`, `/{id}/documents` | |
| GET/PUT | /teacher-profile (+ `/cv`, `/documents`, `/access-log`) | |
| GET | /vacancies ; POST /vacancies/{id}/apply, /withdraw | |
| GET/PUT | /family, POST /family/members, /family/link-requests, GET /family/link-requests/mine | |
| GET | /notifications, POST /notifications/read, GET/PUT /notifications/preferences | |
| GET | /public/verify/{token} | QR verification (certificates, transcripts, report cards, documents) |
| POST | /public/schools/{code}/apply | public admission form (rate limited) |
| POST | /webhooks/paystack | signed + idempotent |
| GET | /.well-known/openid-configuration, /.well-known/jwks.json | OIDC-ready stubs |

## Owner console `/owner/...` (platform_owner only)
overview, schools (+ suspend|restore|archive, audit, subscription, support-access), members (+ status, notes, merge, merges/{id}/reverse, reset-password), applications (+ approve|reject|request-info), password-resets, plans, audit, health, support-tickets, announcements, teachers (+ verify|unverify|hide|restore), retention/run.
Owner does **not** see school internals unless a time-limited, reasoned, read-only `support-access` exists (recorded in the school's private audit; Principal notified).

## School routes (hand-written, beyond generic)
- Memberships: `me/permissions`, `invitations`(+resend/revoke), `members`, `members/{id}`, `members/{id}/password-reset-requests` (files a request only), `roles`
- Setup: `setup` (GET/PUT step), `setup/activate`; `foundation/profile`, `foundation/numbering`, `foundation/migration-jobs/{id}/map|validate|preview|import`
- Teachers Center: `teachers`, `teachers/{member_id}`, `shortlist`, `reveal-contact`, `cv` (signed URL, logged), `invite`; `vacancies`, `applicants`, `applicants/{id}/shortlist|invite|reject`, `suggestions`
- **Assessment scores**: `assessment/assessments/{id}/scores` (GET/PUT), `/scores/missing`, `/scores/propose` (voice|text|ocr|rows -> PROPOSAL only), `/scores/excel`, `/scores/confirm`, `/scores/discard`
- **Results**: `results/rules/validate`, `results/sheets`, `results/sheets/{id}` + `preview|compile|submit|review|approve|lock|publish|issues|results|rule-change-preview`, `results/results/{id}` + `/explain` + `/correction-requests`, `results/corrections` + `/{id}/approve|reject`, `results/compilation` (GET status, POST action=compile|approve-all|lock-all|publish), `results/term-results`, `results/broadsheet`, `results/calculations`
- Reports: `reports/generate-report-cards`, `reports/report-cards/{id}/document`; Documents: `documents/documents/{id}/new-version|share`, `documents/expiring|missing`
- Attendance: `attendance/mark`, `attendance/register`, `attendance/students/{id}/summary`, `attendance/classes/comparison`
- Family: `family/portal-access/{id}/suspend|restrict|restore|archive`, `/history`, `family/previous-registration`, `recycle-bin`
- Fees: `fees/generate-invoices`, `fees/pay/manual|online`, `fees/pay/online/{id}/verify`, `fees/statements/{student}`, `fees/trial-balance`
- Sales `sales/sales/{id}/complete`; Library `library/issue`, `loans/{id}/return|renew`; Events `register`, `check-in`, `book-resource`, `summary`; LMS `auto-enrol`, `quizzes/{id}/submit`; Community `join`, `posts/create`, `moderate`, `vote`, `tally`; Transport `trips/{id}/log`, `pickups`, `pickups/{student}/verify`
- Communication: `communication/my-announcements`, `announcements/{id}/read|ack|stats`, `emergency-alerts/{id}/ack`, `requests/{id}/satisfaction`, `dashboard`
- Command Center: `command-center/overview|action-center|approvals|exceptions-live|briefing|health|drilldown|activity|tell`
- AI: `ai/command`, `ai/confirm`, `ai/tools`, `ai/history`
- Search `search?q=`; Analytics `analytics/{domain}`; Security `security/audit|access-logs|retention|data-exports/{id}/run`; Integrations `integrations/api-keys`, `webhooks/{id}/test`
- Offline: `sync/push`, `sync/pull?since=&device_id=`, `sync/status`

## AI command response types
`answer` | `clarification` | `confirmation {action_id, summary}` | `score_proposal` | `ai_unavailable`. Writes happen only after `POST ai/confirm {action_id, approve}`.
