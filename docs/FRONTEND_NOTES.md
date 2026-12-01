# NOTES FOR THE FRONTEND
- Hide what is not allowed using `GET /s/{id}/me/permissions` (`allow` patterns + `deny` + `view_only`); the backend enforces anyway. Send `X-Active-Role` to act as one role.
- Parents/students use the same `/s/{school_id}` routes with their `parent`/`student` membership; scopes limit them to own children / own records and **published** results only.
- Score entry UI: typed -> `PUT scores`; voice/camera/Excel -> `scores/propose` -> show the entries, issues, `candidates` (ambiguous names) and `replaces` -> user fixes via `overrides` -> `scores/confirm`. Show `confirmation_text_en/ha`. Never auto-confirm.
- Result Compilation Center = `results/compilation` (GET status + issues, POST actions). Publishing needs `confirm: true`.
- Locked data returns 423 `locked`; show the correction-request flow.
- AI box: `ai/command`; render `confirmation` as a confirm/cancel card; `ai_unavailable` -> hide AI affordances.
- Money is kobo. Show `NGN` formatting client-side. Offline: queue mutations with `X-Client-Mutation-Id`, `sync/push`, handle `CONFLICT` results (both versions returned).
- Sensitive fields may be absent from responses (health, discipline, payroll) when the caller lacks permission: treat as optional.
- Media/URLs may be short-lived signed URLs when S3 storage is configured.
