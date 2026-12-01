# EVENTS (internal outbox -> webhooks)
Written to `OutboxEvent` in the same request; dispatcher (`m39_integrations.tasks.dispatch_pending`) signs (`X-Umazun-Signature` = HMAC-SHA256 of body with the endpoint secret) and delivers to active `WebhookEndpoint`s whose `events` prefixes match. Retries with exponential backoff, max 6.

Payload envelope: `{ "id", "event", "school_id", "data": {...}, "created_at" }`.

Naming: `<workflow>.<new_state_lowercase>` with `data = {id, from, to}`. Workflow names are the resource slug with `/` -> `.` (e.g. `fees.payments.verified`, `communication.announcements.sent`, `result_sheet.locked`, `result_sheet.published`). Every transition listed in `WORKFLOWS.md` emits one event.
Other events: `webhook.test`.
