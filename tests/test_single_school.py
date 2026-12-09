"""DARUSSAHABA = one school. Registration, role assignment by the admin, and the teacher boundary."""
import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from core.tenancy import bypass_tenancy

PW = "Str0ng#Pass99"


@pytest.fixture
def school(db, settings):
    settings.OWNER_EMAIL, settings.OWNER_PHONE, settings.OWNER_INITIAL_PASSWORD = "owner@x.test", "08000000001", PW
    settings.SCHOOL_NAME = "DARUSSAHABA"
    call_command("seed_owner")
    call_command("seed_school")
    from m03_school_registration.models import School
    with bypass_tenancy():
        return School.objects.get()


def register(c, **kw):
    body = {"full_name": "Hauwa Aliyu", "phone": "08031112222", "address": "Argungu, Kebbi", "password": PW, **kw}
    return c.post("/api/v1/auth/register", body, format="json")


def authed(identifier, password=PW):
    c = APIClient()
    r = c.post("/api/v1/auth/login", {"identifier": identifier, "password": password}, format="json")
    assert r.status_code == 200, r.content
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.json()['access']}")
    return c, r.json()


def admin_client(school):
    from m01_identity.models import Account
    Account.objects.filter(is_platform_owner=True).update(must_change_password=False)
    return authed("owner@x.test")[0]


def test_seed_school_is_idempotent_and_owner_is_principal(school):
    call_command("seed_school")
    from m03_school_registration.models import School
    with bypass_tenancy():
        assert School.objects.count() == 1
    assert school.name == "DARUSSAHABA" and school.status == "ACTIVE"
    c = APIClient()
    r = c.get("/api/v1/public/school")
    assert r.status_code == 200 and r.json()["name"] == "DARUSSAHABA" and r.json()["id"] == str(school.pk)
    admin = admin_client(school)
    perms = admin.get(f"/api/v1/s/{school.pk}/me/permissions").json()
    assert "principal" in perms["roles"]


def test_school_name_follows_setting(school, settings):
    settings.SCHOOL_NAME = "DARUSSAHABA ISLAMIYYA"
    call_command("seed_school")
    assert APIClient().get("/api/v1/public/school").json()["name"] == "DARUSSAHABA ISLAMIYYA"


def test_register_requires_phone_and_address_email_optional(school):
    c = APIClient()
    r = c.post("/api/v1/auth/register", {"full_name": "A B", "address": "x", "password": PW}, format="json")
    assert r.status_code == 400 and "phone" in r.json()["error"]["fields"]
    r = c.post("/api/v1/auth/register", {"full_name": "A B", "phone": "08033334444", "password": PW}, format="json")
    assert r.status_code == 400 and "address" in r.json()["error"]["fields"]
    r = register(c)  # no e-mail -> fine
    assert r.status_code == 201
    u = r.json()["user"]
    assert u["email"] is None and u["address"] == "Argungu, Kebbi" and u["phone"] == "+2348031112222"
    assert u["account_type"] == "person"


def test_register_cannot_self_assign_teacher(school):
    c = APIClient()
    r = register(c, account_type="teacher")          # extra field is ignored
    assert r.status_code == 201 and r.json()["user"]["account_type"] == "person"
    assert r.json()["user"]["id"] and APIClient  # smoke
    # and has no membership: nothing in the school is reachable
    token = r.json()["access"]
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    assert c.get(f"/api/v1/s/{school.pk}/students/students/").status_code == 403


def test_application_flow_is_gone(school):
    admin = admin_client(school)
    assert admin.get("/api/v1/school-applications/mine").status_code == 404
    assert admin.get("/api/v1/owner/applications").status_code == 404


def test_admin_assigns_teacher_and_permissions_follow(school):
    c = APIClient()
    r = register(c)
    acc_id = r.json()["user"]["id"]
    admin = admin_client(school)
    people = admin.get(f"/api/v1/s/{school.pk}/people", {"state": "pending"}).json()
    assert [p["account_id"] for p in people["results"]] == [acc_id]

    r = admin.post(f"/api/v1/s/{school.pk}/people/{acc_id}/assign-role", {"role_key": "teacher"}, format="json")
    assert r.status_code == 200 and r.json()["roles"] == ["teacher"] and r.json()["state"] == "member"

    t, login = authed("08031112222")
    assert login["memberships"][0]["role"] == "teacher"
    base = f"/api/v1/s/{school.pk}"
    perms = t.get(f"{base}/me/permissions").json()
    assert perms["roles"] == ["teacher"]
    # a teacher may work with lessons/attendance but NOT with money, payroll, member admin or role admin
    assert t.get(f"{base}/people").status_code == 403
    assert t.post(f"{base}/people/{acc_id}/assign-role", {"role_key": "principal"}, format="json").status_code in (400, 403)
    assert t.get(f"{base}/payroll/pay-runs/").status_code == 403
    assert t.get(f"{base}/fees/invoices/").status_code == 403
    assert t.get(f"{base}/members").status_code == 403


def test_assign_validation_and_protection(school):
    admin = admin_client(school)
    c = APIClient()
    acc_id = register(c).json()["user"]["id"]
    base = f"/api/v1/s/{school.pk}"
    assert admin.post(f"{base}/people/{acc_id}/assign-role", {"role_key": "godmode"}, format="json").status_code == 400
    assert admin.post(f"{base}/people/{acc_id}/assign-role", {}, format="json").status_code == 400
    # admin cannot change own role
    from m01_identity.models import Account
    owner = Account.objects.get(is_platform_owner=True)
    assert admin.post(f"{base}/people/{owner.pk}/assign-role", {"role_key": "teacher"}, format="json").status_code in (400, 404)


def test_revoke_returns_person_to_waiting(school):
    admin = admin_client(school)
    c = APIClient()
    acc_id = register(c).json()["user"]["id"]
    base = f"/api/v1/s/{school.pk}"
    admin.post(f"{base}/people/{acc_id}/assign-role", {"role_key": "teacher"}, format="json")
    r = admin.post(f"{base}/people/{acc_id}/revoke", {"reason": "left"}, format="json")
    assert r.json()["state"] == "pending" and r.json()["roles"] == []
    t, _ = authed("08031112222")
    assert t.get(f"{base}/me/permissions").status_code == 403
    # can be assigned again
    assert admin.post(f"{base}/people/{acc_id}/assign-role", {"role_key": "student"}, format="json").json()["roles"] == ["student"]


def test_role_assignment_is_audited(school):
    admin = admin_client(school)
    acc_id = register(APIClient()).json()["user"]["id"]
    admin.post(f"/api/v1/s/{school.pk}/people/{acc_id}/assign-role", {"role_key": "teacher"}, format="json")
    from core.audit import AuditEvent
    with bypass_tenancy():
        assert AuditEvent.objects.filter(action="membership.role_assigned").exists()


def test_forced_password_change_for_owner(school):
    c = APIClient()
    r = c.post("/api/v1/auth/login", {"identifier": "owner@x.test", "password": PW}, format="json")
    assert r.status_code == 200 and r.json()["must_change_password"] is True
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.json()['access']}")
    assert c.get(f"/api/v1/s/{school.pk}/members").status_code == 403   # blocked until changed


def test_gm_security_icon_change_own_and_reset_user_password(school):
    """GM (owner) changes own password and resets a user's; nobody else may."""
    from core.audit import AuditEvent
    from m01_identity.models import Account
    admin = admin_client(school)
    reg = register(APIClient(), phone="08035556666").json()
    acc = Account.objects.get(phone__endswith="8035556666")
    # a plain user / teacher cannot use the owner reset
    t = authed(acc.phone)[0]
    assert t.post(f"/api/v1/owner/members/{acc.pk}/reset-password", {"reason": "x"}, format="json").status_code == 403
    # reason is mandatory
    assert admin.post(f"/api/v1/owner/members/{acc.pk}/reset-password", {}, format="json").status_code == 400
    r = admin.post(f"/api/v1/owner/members/{acc.pk}/reset-password", {"reason": "forgot"}, format="json")
    assert r.status_code == 200
    temp = r.json()["temporary_password"]
    assert temp and temp != PW
    # old password dead, temporary works and forces change
    assert APIClient().post("/api/v1/auth/login", {"identifier": acc.phone, "password": PW}, format="json").status_code != 200
    lr = APIClient().post("/api/v1/auth/login", {"identifier": acc.phone, "password": temp}, format="json")
    assert lr.status_code == 200 and lr.json()["must_change_password"] is True
    assert AuditEvent.objects.filter(action="password.reset_by_owner").exists()
    # GM changes own password
    ch = admin.post("/api/v1/auth/change-password", {"current_password": PW, "new_password": "N3w#Strong77pw"}, format="json")
    assert ch.status_code in (200, 204), ch.content
    assert reg is not None


def test_permission_patterns_with_middle_wildcard():
    from core.permission_codes import _matches
    assert _matches("curriculum.*.view", "curriculum.subject.view")
    assert not _matches("curriculum.*.view", "curriculum.subject.update")
    assert not _matches("curriculum.*.view", "payroll.subject.view")
    assert _matches("attendance.*", "attendance.attendance_record.create")
    assert not _matches("results.*.view", "results.sheet")
