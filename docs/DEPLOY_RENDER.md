# DEPLOY ON RENDER (step by step)
Backend = Render Web Service + PostgreSQL. Frontend = static site on Whogohost (different domain), so CORS/CSRF origins come from env.

## 0. Migrations
Migrations are already generated and committed in every app. `build.sh` runs `migrate`, `apply_rls`, `seed_owner` and `seed_school`.
Only if you change a model: run `makemigrations` locally and commit the files. Keep `AUTO_MAKEMIGRATIONS=false`.

## 1. Create
1. New **PostgreSQL** (production needs a PAID database; Render's free Postgres expires, free web services sleep).
2. New **Web Service** from your repo: Build `./build.sh`, Start `gunicorn config.wsgi:application -c gunicorn.conf.py`, health check `/healthz`. (`render.yaml` does this.)

## 2. Environment variables
| Var | Description |
|---|---|
| SECRET_KEY | Django secret (generate) |
| DEBUG | `false` in production |
| ALLOWED_HOSTS | your Render hostname(s), comma separated |
| DATABASE_URL | from Render Postgres |
| CORS_ALLOWED_ORIGINS | frontend origin(s), e.g. `https://app.yourdomain.com` |
| CSRF_TRUSTED_ORIGINS | same origins |
| FRONTEND_URL | used in invitation links |
| APP_PREFIX | default `UMZ` (member/school numbers) |
| OWNER_EMAIL / OWNER_PHONE | the platform Owner login |
| OWNER_INITIAL_PASSWORD | **set only here in Render's dashboard**; forced change at first login |
| JWT_SECRET, JWT_ACCESS_MINUTES(15), JWT_REFRESH_DAYS(30) | token settings (JWT_SECRET defaults to SECRET_KEY) |
| REDIS_URL | optional; without it jobs run eagerly in-process |
| CELERY_TASK_ALWAYS_EAGER | `true` when no Redis |
| ENABLE_RLS | `true` to install PostgreSQL row-level security |
| FIELD_ENCRYPTION_KEY | secret for sensitive-field encryption (keep it safe; losing it loses that data) |
| AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_STORAGE_BUCKET_NAME, AWS_S3_ENDPOINT_URL | S3-compatible storage; without them local disk (ephemeral on Render!) |
| ANTHROPIC_API_KEY, ANTHROPIC_MODEL | AI assistant (optional) |
| PAYSTACK_SECRET_KEY | online payments + webhook verification |
| SMS_PROVIDER / EMAIL_PROVIDER / WHATSAPP_PROVIDER, TERMII_API_KEY, SMS_SENDER | channel providers (`console` logs only) |
| VACANCY_REQUIRES_APPROVAL | `true` => new vacancies wait for Owner review |
| ENABLE_DEMO_SEED | `true` allows `python manage.py seed_demo` |
| AUTO_MAKEMIGRATIONS | see step 0 |
| TEACHER_REVEAL_DAILY_QUOTA | default 20 |

## 3. After deploy
1. Build already runs `migrate`, `apply_rls`, `seed_owner`.
2. Open `https://<service>/healthz` -> `{"status":"ok"}`; API docs `/api/v1/docs`.
3. Log in as the Owner (`OWNER_EMAIL`/`OWNER_PHONE` + the initial password) -> `must_change_password: true` -> call `POST /auth/change-password`.
4. Paystack dashboard: webhook URL `https://<service>/api/v1/webhooks/paystack`.
5. Scheduled jobs (SLA, expiry, automation, webhooks, notifications): with Redis run a worker `celery -A config worker -B -l info`; without Redis, call the tasks from a Render Cron Job: `python manage.py shell -c "from m37_automation.tasks import tick, deliver_pending; tick(); deliver_pending()"`.
6. Export OpenAPI: `python manage.py spectacular --file docs/openapi.yaml`.


## DARUSSAHABA (single school) additions
- Set `SCHOOL_NAME=DARUSSAHABA` (the one place the school name comes from) and `APP_PREFIX=DAR`.
- GM/Owner: set `OWNER_EMAIL`, `OWNER_PHONE`, `OWNER_INITIAL_PASSWORD` in Render **only** (never in code). First login forces a password change. Remove `OWNER_INITIAL_PASSWORD` from Render afterwards.
- `seed_school` creates the single school and makes the Owner its Principal. It is safe to run on every deploy.
- Render free disk is **ephemeral**: uploaded files are lost on restart. Use a Render persistent disk or S3 (`AWS_*` variables) for uploads. Free web services sleep after inactivity; open the API URL once to wake it.
- Rotate any secret that was ever pasted in chat or committed.
