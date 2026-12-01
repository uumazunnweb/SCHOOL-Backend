from tests.conftest import add_member, login
from core.tenancy import school_context


def test_school_a_cannot_read_school_b(two_schools):
    from m06_foundation.models import Campus
    from m08_students.models import Student
    a, b = two_schools["a"], two_schools["b"]
    with school_context(b.pk):
        Student.objects.create(school=b, first_name="Secret", last_name="Child")
    with school_context(a.pk):
        Student.objects.create(school=a, first_name="Mine", last_name="Child")
    c = login("pa@a.test")
    r = c.get(f"/api/v1/s/{a.pk}/students/students")
    assert r.status_code == 200
    assert [s["first_name"] for s in r.json()["results"]] == ["Mine"]
    # direct access to School B's route is refused (not a member)
    assert c.get(f"/api/v1/s/{b.pk}/students/students").status_code == 403


def test_fail_closed_without_context(two_schools):
    from m08_students.models import Student
    assert Student.objects.count() == 0   # no school context => nothing visible


def test_cannot_reference_other_tenants_record(two_schools):
    from m08_students.models import Student
    from m11_classes.models import SchoolClass
    a, b = two_schools["a"], two_schools["b"]
    with school_context(b.pk):
        cls_b = SchoolClass.objects.create(school=b, name="JSS 1")
    c = login("pa@a.test")
    r = c.post(f"/api/v1/s/{a.pk}/students/students", {"first_name": "X", "last_name": "Y", "current_class": str(cls_b.pk)}, format="json")
    assert r.status_code == 400   # FK queryset is tenant scoped
