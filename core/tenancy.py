"""Tenant context. Fail-closed: no school context => tenant querysets return nothing.

Second layer: PostgreSQL Row-Level Security reads `app.school_id` / `app.bypass_rls` session settings
(installed by `manage.py apply_rls`, enabled with ENABLE_RLS=true).
"""
import contextvars
from contextlib import contextmanager

from django.conf import settings
from django.db import connection, models

_school = contextvars.ContextVar("school_id", default=None)
_bypass = contextvars.ContextVar("bypass_tenancy", default=False)


def current_school_id():
    return _school.get()


def bypassing():
    return _bypass.get()


def _guc(name, value):
    if not getattr(settings, "ENABLE_RLS", False) or connection.vendor != "postgresql":
        return
    with connection.cursor() as cur:
        cur.execute("SELECT set_config(%s, %s, false)", [name, value])


def set_school(school_id):
    token = _school.set(str(school_id) if school_id else None)
    _guc("app.school_id", str(school_id) if school_id else "")
    return token


def reset_school(token):
    _school.reset(token)
    _guc("app.school_id", _school.get() or "")


@contextmanager
def school_context(school_id):
    token = set_school(school_id)
    try:
        yield
    finally:
        reset_school(token)


@contextmanager
def bypass_tenancy():
    """Platform-level services only (owner console, approval seeding, retention jobs, tests)."""
    token = _bypass.set(True)
    _guc("app.bypass_rls", "on")
    try:
        yield
    finally:
        _bypass.reset(token)
        _guc("app.bypass_rls", "on" if _bypass.get() else "")


class TenantManager(models.Manager):
    def get_queryset(self):
        qs = super().get_queryset()
        if bypassing():
            return qs
        sid = current_school_id()
        if sid is None:
            return qs.none()
        return qs.filter(school_id=sid)
