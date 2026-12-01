from datetime import date

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from core.tenancy import bypass_tenancy, school_context


class Command(BaseCommand):
    help = "Seed a demo school (JSS 2A, 32 students, Ustaz Ahmad, Mathematics rule). Only when ENABLE_DEMO_SEED=true."

    def handle(self, *a, **k):
        if not settings.ENABLE_DEMO_SEED:
            raise CommandError("Set ENABLE_DEMO_SEED=true to run the demo seed.")
        from core import numbers
        from core.models import NumberFormat
        from m01_identity.models import Account
        from m02_memberships.models import Membership
        from m02_memberships.templates import seed_roles
        from m03_school_registration.models import School
        from m06_foundation.models import AcademicSession, Level, Term
        from m08_students.models import Student
        from m10_staff.models import StaffRecord
        from m11_classes.models import SchoolClass
        from m12_curriculum.models import ClassSubject, Subject
        from m18_assessment.models import Assessment
        from m19_results.models import ResultRule
        with bypass_tenancy():
            if School.objects.filter(code="DEMO").exists():
                self.stdout.write("Demo school already exists.")
                return
            school = School.objects.create(school_number=numbers.school_number(settings.APP_PREFIX), code="DEMO", name="Umazun Demo Islamiyya", school_type="both", status="ACTIVE",
                                           settings={"language": "en", "currency": "NGN", "timezone": "Africa/Lagos"})
            roles = seed_roles(school)
            for key, (pat, pad, yr) in numbers.DEFAULT_FORMATS.items():
                NumberFormat.objects.get_or_create(school=school, key=key, defaults={"pattern": pat, "padding": pad, "reset_yearly": yr})
            admin = Account.objects.create_account("Demo Principal", "Demo#Pass1234", email="principal@demo.invalid")
            m = Membership.objects.create(account=admin, school=school, added_via="school_approval")
            m.roles.add(roles["principal"])
            ust = Account.objects.create_account("Ustaz Ahmad", "Demo#Pass1234", email="ahmad@demo.invalid", account_type="teacher")
            m2 = Membership.objects.create(account=ust, school=school, added_via="invitation")
            m2.roles.add(roles["teacher"])
        with school_context(school.pk):
            sess = AcademicSession.objects.create(school=school, name="2026/2027", start_date=date(2026, 9, 7), end_date=date(2027, 7, 20), is_current=True)
            term = Term.objects.create(school=school, session=sess, name="First Term", start_date=date(2026, 9, 7), end_date=date(2026, 12, 18), is_current=True)
            lvl = Level.objects.create(school=school, name="JSS")
            staff = StaffRecord.objects.create(school=school, account=ust, full_name="Ustaz Ahmad", state="ACTIVE", is_teacher=True, position="Teacher")
            cls = SchoolClass.objects.create(school=school, name="JSS 2", section="A", level=lvl, session=sess, class_teacher=staff, capacity=40)
            first = ["Ahmad", "Aisha", "Musa", "Fatima", "Yusuf", "Maryam", "Ibrahim", "Zainab"]
            last = ["Bello", "Musa", "Ibrahim", "Yusuf"]
            for i in range(32):
                Student.objects.create(school=school, first_name=first[i % 8], last_name=f"{last[(i // 8) % 4]}{i // 32 or ''}", current_class=cls, lifecycle="ENROLLED", gender="M" if i % 2 == 0 else "F")
            comps = [{"key": "assignment", "name": "Assignment", "max_score": 10, "weight": 10, "group": "CA"}, {"key": "test1", "name": "Test 1", "max_score": 10, "weight": 10, "group": "CA"},
                     {"key": "test2", "name": "Test 2", "max_score": 10, "weight": 10, "group": "CA"}, {"key": "classwork", "name": "Classwork", "max_score": 5, "weight": 5, "group": "CA"},
                     {"key": "practical", "name": "Practical", "max_score": 5, "weight": 5, "group": "CA"}, {"key": "exam", "name": "Exam", "max_score": 60, "weight": 60, "group": "EXAM"}]
            rule = ResultRule.objects.create(school=school, name="Default JSS (CA 40 / Exam 60)", version="1.0", is_active=True, config={"components": comps, "pass_mark": 40, "ranking_mode": "competition", "gpa_enabled": True})
            math = Subject.objects.create(school=school, name="Mathematics", code="MATH", kind="SUBJECT", max_score=100, pass_mark=40, credit=1)
            kit = Subject.objects.create(school=school, name="Kitabuttauhid", code="KTB", kind="BOOK", max_score=100, pass_mark=40, credit=1)
            ClassSubject.objects.create(school=school, school_class=cls, subject=math, teacher=staff, session=sess, term=term)
            ClassSubject.objects.create(school=school, school_class=cls, subject=kit, teacher=staff, session=sess, term=term)
            for c in comps:
                Assessment.objects.create(school=school, title=f"Math {c['name']}", school_class=cls, subject=math, term=term, component_key=c["key"], max_score=c["max_score"], state="OPEN", teacher=staff)
        self.stdout.write("Demo school created: code DEMO. Logins: principal@demo.invalid / ahmad@demo.invalid (Demo#Pass1234). Change or delete after use.")
