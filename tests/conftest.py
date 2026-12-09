import pytest
from rest_framework.test import APIClient

from core.tenancy import bypass_tenancy


@pytest.fixture(autouse=True)
def _enable_db(db):
    pass


@pytest.fixture(autouse=True)
def _fresh_throttle_cache():
    """Login/register are rate limited; each test starts with a clean counter."""
    from django.core.cache import cache
    cache.clear()
    yield
    cache.clear()


def make_school(name, code, owner_email):
    from core import numbers
    from m01_identity.models import Account
    from m02_memberships.models import Membership
    from m02_memberships.templates import seed_roles
    from m03_school_registration.models import School
    with bypass_tenancy():
        school = School.objects.create(school_number=numbers.school_number("UMZ"), code=code, name=name, status="ACTIVE", settings={})
        roles = seed_roles(school)
        acc = Account.objects.create_account(f"{name} Principal", "Str0ng#Pass99", email=owner_email)
        m = Membership.objects.create(account=acc, school=school)
        m.roles.add(roles["principal"])
    return school, acc, roles


def login(email, password="Str0ng#Pass99"):
    c = APIClient()
    r = c.post("/api/v1/auth/login", {"identifier": email, "password": password}, format="json")
    assert r.status_code == 200, r.content
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.json()['access']}")
    return c


def add_member(school, roles, role_key, email, name="Member"):
    from m01_identity.models import Account
    from m02_memberships.models import Membership
    with bypass_tenancy():
        acc = Account.objects.create_account(name, "Str0ng#Pass99", email=email)
        m = Membership.objects.create(account=acc, school=school)
        m.roles.add(roles[role_key])
    return acc


@pytest.fixture
def two_schools():
    a, pa, ra = make_school("School A", "SCA", "pa@a.test")
    b, pb, rb = make_school("School B", "SCB", "pb@b.test")
    return {"a": a, "b": b, "pa": pa, "pb": pb, "ra": ra, "rb": rb}
