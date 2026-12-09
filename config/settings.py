import os
from datetime import timedelta
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

from .modules import MODULE_APPS

BASE_DIR = Path(__file__).resolve().parent.parent


def env(key, default=None):
    return os.environ.get(key, default)


def env_bool(key, default=False):
    return str(os.environ.get(key, str(default))).strip().lower() in ("1", "true", "yes", "on")


def env_list(key, default=""):
    return [x.strip() for x in os.environ.get(key, default).split(",") if x.strip()]


DEBUG = env_bool("DEBUG", False)
SECRET_KEY = env("SECRET_KEY") or ("dev-insecure-key-change-me" if DEBUG else None)
if not SECRET_KEY:
    raise ImproperlyConfigured("SECRET_KEY is required when DEBUG is false")

ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1,testserver")
CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")
CORS_ALLOW_HEADERS = [
    "accept", "authorization", "content-type", "origin", "x-requested-with",
    "x-client-mutation-id", "x-active-role", "accept-language", "x-device-id",
]
CORS_EXPOSE_HEADERS = ["x-request-id"]
FRONTEND_URL = env("FRONTEND_URL", "http://localhost:3000")
APP_PREFIX = env("APP_PREFIX", "UMZ")
# DARUSSAHABA is a SINGLE-school installation: one school record, created by `manage.py seed_school`.
SCHOOL_NAME = env("SCHOOL_NAME", "DARUSSAHABA")

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "drf_spectacular",
    "core",
    *MODULE_APPS,
]
INSTALLED_APPS = list(dict.fromkeys(INSTALLED_APPS))

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "core.middleware.RequestContextMiddleware",
    "core.middleware.LanguageMiddleware",
    "core.middleware.IdempotencyMiddleware",
    "django.middleware.common.CommonMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = []

_db_url = env("DATABASE_URL")
if _db_url:
    DATABASES = {"default": dj_database_url.parse(_db_url, conn_max_age=60)}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "m01_identity.Account"
AUTHENTICATION_BACKENDS = []  # bearer-token auth only; no session login
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

LANGUAGE_CODE = "en"
TIME_ZONE = "UTC"
USE_TZ = True
LANGUAGES = [("en", "English"), ("ha", "Hausa")]

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_ROOT = BASE_DIR / "media"
MEDIA_URL = "/media/"
if env("AWS_STORAGE_BUCKET_NAME"):
    STORAGES = {
        "default": {"BACKEND": "storages.backends.s3.S3Storage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
    }
    AWS_STORAGE_BUCKET_NAME = env("AWS_STORAGE_BUCKET_NAME")
    AWS_S3_ENDPOINT_URL = env("AWS_S3_ENDPOINT_URL") or None
    AWS_QUERYSTRING_AUTH = True
    AWS_QUERYSTRING_EXPIRE = 600
else:
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
    }

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["core.auth.BearerJWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["core.permissions.Authed"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser", "rest_framework.parsers.MultiPartParser"],
    "DEFAULT_PAGINATION_CLASS": "core.pagination.StandardPagination",
    "PAGE_SIZE": 25,
    "EXCEPTION_HANDLER": "core.errors.exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.ScopedRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {"auth": "30/min", "public": "20/min", "ai": "60/min", "sensitive": "60/min"},
}
SPECTACULAR_SETTINGS = {
    "TITLE": "Umazun School System API", "VERSION": "1.0.0", "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
}

JWT_SECRET = env("JWT_SECRET") or SECRET_KEY
JWT_ACCESS_TTL = timedelta(minutes=int(env("JWT_ACCESS_MINUTES", "15")))
JWT_REFRESH_TTL = timedelta(days=int(env("JWT_REFRESH_DAYS", "30")))
LOGIN_MAX_ATTEMPTS = 5
LOGIN_LOCK_MINUTES = 15

OWNER_EMAIL = env("OWNER_EMAIL")
OWNER_PHONE = env("OWNER_PHONE")
OWNER_INITIAL_PASSWORD = env("OWNER_INITIAL_PASSWORD")

ENABLE_RLS = env_bool("ENABLE_RLS", False) and bool(_db_url and _db_url.startswith("postgres"))
FIELD_ENCRYPTION_KEY = env("FIELD_ENCRYPTION_KEY")
VACANCY_REQUIRES_APPROVAL = env_bool("VACANCY_REQUIRES_APPROVAL", False)
ENABLE_DEMO_SEED = env_bool("ENABLE_DEMO_SEED", False)
ANTHROPIC_API_KEY = env("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL = env("ANTHROPIC_MODEL", "claude-sonnet-4-5")
PAYSTACK_SECRET_KEY = env("PAYSTACK_SECRET_KEY")
SMS_PROVIDER = env("SMS_PROVIDER", "console")
EMAIL_PROVIDER = env("EMAIL_PROVIDER", "console")
WHATSAPP_PROVIDER = env("WHATSAPP_PROVIDER", "console")
TEACHER_REVEAL_DAILY_QUOTA = int(env("TEACHER_REVEAL_DAILY_QUOTA", "20"))

CELERY_BROKER_URL = env("REDIS_URL") or "memory://"
CELERY_RESULT_BACKEND = env("REDIS_URL") or "cache+memory://"
CELERY_TASK_ALWAYS_EAGER = env_bool("CELERY_TASK_ALWAYS_EAGER", not bool(env("REDIS_URL")))
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_BEAT_SCHEDULE = {
    "automation-tick": {"task": "m37_automation.tasks.tick", "schedule": 300},
    "invitation-expiry": {"task": "m02_memberships.tasks.expire_invitations", "schedule": 3600},
    "webhook-dispatch": {"task": "m39_integrations.tasks.dispatch_pending", "schedule": 60},
    "notification-delivery": {"task": "m37_automation.tasks.deliver_pending", "schedule": 60},
}

if not DEBUG:
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"
DATA_UPLOAD_MAX_MEMORY_SIZE = 20 * 1024 * 1024
LOGGING = {"version": 1, "disable_existing_loggers": False,
           "handlers": {"console": {"class": "logging.StreamHandler"}},
           "root": {"handlers": ["console"], "level": "INFO"}}
