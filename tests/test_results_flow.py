"""End-to-end: scores -> compile -> submit -> approve -> lock -> publish, plus lock protection and corrections."""
import pytest

from core.tenancy import school_context
from tests.conftest import login


def build(school, principal):
    from m06_foundation.models import AcademicSession, Term
    from m08_students.models import Student
    from m11_classes.models import SchoolClass
    from m12_curriculum.models import Subject
    from m18_assessment.models import Assessment
    from m19_results.models import ResultRule
    with school_context(school.pk):
        sess = AcademicSession.objects.create(school=school, name="2026/27", is_current=True)
        term = Term.objects.create(school=school, session=sess, name="First Term", is_current=True)
        cls = SchoolClass.objects.create(school=school, name="JSS 2", section="A")
        subj = Subject.objects.create(school=school, name="Mathematics", kind="SUBJECT")
        comps = [{"key": "ca", "max_score": 40, "weight": 40, "group": "CA"}, {"key": "exam", "max_score": 60, "weight": 60, "group": "EXAM"}]
        ResultRule.objects.create(school=school, name="r", version="1.0", is_active=True, config={"components": comps})
        students = [Student.objects.create(school=school, first_name=n, last_name="X", current_class=cls, lifecycle="ENROLLED") for n in ("Ahmad", "Aisha")]
        a_ca = Assessment.objects.create(school=school, title="CA", school_class=cls, subject=subj, term=term, component_key="ca", max_score=40, state="OPEN")
        a_ex = Assessment.objects.create(school=school, title="Exam", school_class=cls, subject=subj, term=term, component_key="exam", max_score=60, state="OPEN")
    return cls, subj, term, students, a_ca, a_ex


def test_full_result_lifecycle(two_schools):
    school = two_schools["a"]
    c = login("pa@a.test")
    cls, subj, term, students, a_ca, a_ex = build(school, two_schools["pa"])
    base = f"/api/v1/s/{school.pk}"
    for a, vals in ((a_ca, (32, 36)), (a_ex, (48, 50))):
        r = c.put(f"{base}/assessment/assessments/{a.pk}/scores", {"entries": [{"student_id": str(s.pk), "raw": v} for s, v in zip(students, vals)]}, format="json")
        assert r.status_code == 200 and r.json()["applied"] == 2
    sh = c.post(f"{base}/results/sheets", {"school_class": str(cls.pk), "subject": str(subj.pk), "term": str(term.pk)}, format="json").json()
    sid = sh["id"]
    assert c.post(f"{base}/results/sheets/{sid}/preview", {}, format="json").json()["stats"]["complete"] == 2
    assert c.post(f"{base}/results/sheets/{sid}/compile", {}, format="json").json()["state"] == "CALCULATED"
    assert c.post(f"{base}/results/sheets/{sid}/submit", {}, format="json").status_code == 200
    assert c.post(f"{base}/results/sheets/{sid}/approve", {}, format="json").status_code == 200
    assert c.post(f"{base}/results/sheets/{sid}/lock", {}, format="json").status_code == 200
    # locked: scores cannot be changed silently
    r = c.put(f"{base}/assessment/assessments/{a_ex.pk}/scores", {"entries": [{"student_id": str(students[0].pk), "raw": 10}], "confirm_replace": True}, format="json")
    assert r.status_code == 423 and r.json()["error"]["code"] == "locked"
    res = c.get(f"{base}/results/sheets/{sid}/results").json()["results"]
    ahmad = [x for x in res if x["name"].startswith("Ahmad")][0]
    assert ahmad["total"] == "80.00" and ahmad["grade"] == "A"
    # correction workflow needs a reason and a DIFFERENT approver
    r = c.post(f"{base}/results/results/{ahmad['id']}/correction-requests", {"reason": "Mark-up error", "new_scores": {"exam": {"raw": 52}}}, format="json")
    assert r.status_code == 201
    cid = r.json()["id"]
    assert c.post(f"{base}/results/corrections/{cid}/approve", {}, format="json").status_code == 403   # self-approval blocked


def test_missing_score_blocks_submit(two_schools):
    school = two_schools["a"]
    c = login("pa@a.test")
    cls, subj, term, students, a_ca, a_ex = build(school, two_schools["pa"])
    base = f"/api/v1/s/{school.pk}"
    c.put(f"{base}/assessment/assessments/{a_ca.pk}/scores", {"entries": [{"student_id": str(students[0].pk), "raw": 30}]}, format="json")
    sid = c.post(f"{base}/results/sheets", {"school_class": str(cls.pk), "subject": str(subj.pk), "term": str(term.pk)}, format="json").json()["id"]
    c.post(f"{base}/results/sheets/{sid}/compile", {}, format="json")
    assert c.post(f"{base}/results/sheets/{sid}/submit", {}, format="json").status_code == 400


def test_voice_proposal_requires_confirmation(two_schools):
    school = two_schools["a"]
    c = login("pa@a.test")
    cls, subj, term, students, a_ca, a_ex = build(school, two_schools["pa"])
    base = f"/api/v1/s/{school.pk}/assessment/assessments/{a_ex.pk}/scores"
    p = c.post(f"{base}/propose", {"source": "voice", "text": "Ahmad 48, Aisha hamsin"}, format="json").json()
    assert p["needs_confirmation"] is True
    assert c.get(base).json()["summary"]["entered"] == 0          # nothing written yet
    assert c.post(f"{base}/confirm", {"job_id": p["job_id"]}, format="json").json()["applied"] == 2
