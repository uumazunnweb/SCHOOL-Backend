import pytest

from core.audit import AppendOnlyError, AuditEvent, audit
from core.permission_codes import PermSet
from tests.conftest import add_member, login


def test_permission_resolution():
    admin = {"*": "school", "!payroll.*": "school", "health.alert.view": "school", "!health.*": "school"}
    ps = PermSet([admin])
    assert ps.scope("students.student.view") == "school"
    assert ps.scope("payroll.pay_run.view") is None
    assert ps.scope("health.alert.view") == "school"
    assert ps.scope("health.health_profile.view") is None


def test_accountant_cannot_see_discipline_or_health(two_schools):
    a = two_schools["a"]
    add_member(a, two_schools["ra"], "accountant", "acct@a.test")
    c = login("acct@a.test")
    assert c.get(f"/api/v1/s/{a.pk}/discipline/cases/").status_code == 403
    assert c.get(f"/api/v1/s/{a.pk}/health/health-profiles/").status_code == 403
    assert c.get(f"/api/v1/s/{a.pk}/fees/invoices/").status_code == 200


def test_audit_is_append_only(two_schools):
    e = audit("test.event", school=two_schools["a"])
    with pytest.raises(AppendOnlyError):
        e.save()
    with pytest.raises(AppendOnlyError):
        e.delete()
    with pytest.raises(AppendOnlyError):
        AuditEvent.objects.all().update(action="x")


def test_soft_delete_only(two_schools):
    from m06_foundation.models import Campus
    a = two_schools["a"]
    c = login("pa@a.test")
    r = c.post(f"/api/v1/s/{a.pk}/foundation/campuses/", {"name": "Main"}, format="json")
    assert r.status_code == 201
    pk = r.json()["id"]
    assert c.delete(f"/api/v1/s/{a.pk}/foundation/campuses/{pk}/").status_code == 204
    from core.tenancy import school_context
    with school_context(a.pk):
        assert Campus.objects.get(pk=pk).status == "ARCHIVED"
    assert c.post(f"/api/v1/s/{a.pk}/foundation/campuses/{pk}/restore/", {}, format="json").status_code == 200


def test_error_shape(two_schools):
    c = login("pa@a.test")
    r = c.post(f"/api/v1/s/{two_schools['a'].pk}/foundation/campuses/", {}, format="json")
    body = r.json()["error"]
    assert r.status_code == 400 and body["code"] == "validation_error" and "request_id" in body and "name" in body["fields"]
