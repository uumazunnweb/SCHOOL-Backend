from rest_framework.test import APIClient


def reg(c, **kw):
    body = {"full_name": "Aisha Bello", "password": "Str0ng#Pass99", "address": "Birnin Kebbi", **kw}
    if "phone" not in kw:
        # phone is required now; derive a unique one from the e-mail so older cases keep their meaning
        body["phone"] = "0803" + str(abs(hash(kw.get("email", "x"))) % 10**7).zfill(7)
    return c.post("/api/v1/auth/register", body, format="json")


def test_register_login_member_number(db):
    c = APIClient()
    r = reg(c, phone="08031234567")
    assert r.status_code == 201
    u = r.json()["user"]
    assert u["member_number"].startswith("UMZ-M-") and u["phone"] == "+2348031234567" and u["email_verified"] is False
    assert c.post("/api/v1/auth/login", {"identifier": "08031234567", "password": "Str0ng#Pass99"}, format="json").status_code == 200


def test_duplicate_detection_never_auto_merges(db):
    c = APIClient()
    reg(c, email="a@x.test")
    r = reg(c, email="b@x.test")      # same name, different contact
    assert r.status_code == 409 and r.json()["error"]["code_detail"] == "possible_duplicate"
    assert reg(c, email="b@x.test", confirm_not_duplicate=True).status_code == 201


def test_lockout_after_5_failures(db):
    c = APIClient()
    reg(c, email="l@x.test")
    for _ in range(5):
        c.post("/api/v1/auth/login", {"identifier": "l@x.test", "password": "wrong"}, format="json")
    assert c.post("/api/v1/auth/login", {"identifier": "l@x.test", "password": "Str0ng#Pass99"}, format="json").status_code == 423


def test_refresh_rotation_and_reuse_detection(db):
    c = APIClient()
    t = reg(c, email="r@x.test").json()
    r2 = c.post("/api/v1/auth/refresh", {"refresh": t["refresh"]}, format="json")
    assert r2.status_code == 200
    assert c.post("/api/v1/auth/refresh", {"refresh": t["refresh"]}, format="json").status_code == 401   # reuse
    assert c.post("/api/v1/auth/refresh", {"refresh": r2.json()["refresh"]}, format="json").status_code == 401  # family revoked


def test_owner_only_password_reset(db, two_schools):
    from m01_identity.models import Account
    Account.objects.create_account("Owner", "Own3r#Pass99", email="o@x.test", is_platform_owner=True)
    oc = APIClient()
    tok = oc.post("/api/v1/auth/login", {"identifier": "o@x.test", "password": "Own3r#Pass99"}, format="json").json()
    oc.credentials(HTTP_AUTHORIZATION=f"Bearer {tok['access']}")
    target = two_schools["pa"]
    r = oc.post(f"/api/v1/owner/members/{target.pk}/reset-password", {"reason": "forgot"}, format="json")
    assert r.status_code == 200 and "temporary_password" in r.json()
    pc = APIClient()
    assert pc.post("/api/v1/auth/login", {"identifier": "pa@a.test", "password": r.json()["temporary_password"]}, format="json").json()["must_change_password"] is True


def test_school_admin_cannot_reset(two_schools):
    from tests.conftest import login
    c = login("pa@a.test")
    assert c.post(f"/api/v1/owner/members/{two_schools['pa'].pk}/reset-password", {"reason": "x"}, format="json").status_code == 403
