import difflib

from django.urls import path
from rest_framework.response import Response

from core.errors import not_found
from core.scope import apply_scope
from m02_memberships.views import SchoolView

from .models import DuplicateStudentSuspect, Student


class DuplicateScan(SchoolView):
    """Suggestions only; records are never merged automatically."""
    perm = {"POST": "students.duplicate_student_suspect.create"}

    def post(self, request, school_id):
        students = list(Student.objects.exclude(lifecycle__in=["WITHDRAWN"]).order_by("last_name")[:1500])
        found = 0
        by_last = {}
        for s in students:
            by_last.setdefault(s.last_name.lower(), []).append(s)
        for group in by_last.values():
            for i, a in enumerate(group):
                for b in group[i + 1:]:
                    ratio = difflib.SequenceMatcher(None, f"{a.first_name} {a.other_names}".lower().strip(), f"{b.first_name} {b.other_names}".lower().strip()).ratio()
                    if ratio >= 0.85 and (a.dob == b.dob or not a.dob or not b.dob):
                        if not DuplicateStudentSuspect.objects.filter(student_a=a, student_b=b).exists():
                            DuplicateStudentSuspect.objects.create(school=request.school, student_a=a, student_b=b, score=round(ratio * 100, 2), created_by=request.user)
                            found += 1
        return Response({"new_suspects": found})


class Siblings(SchoolView):
    perm = {"GET": "students.student.view"}

    def get(self, request, school_id, pk):
        from m09_family.models import StudentGuardian
        s = apply_scope(Student.objects.all(), Student, request.scope, request.user, "account").filter(pk=pk).first()
        if not s:
            raise not_found()
        gids = StudentGuardian.objects.filter(student=s, guardian_account__isnull=False).values_list("guardian_account_id", flat=True)
        sib = Student.objects.filter(pk__in=StudentGuardian.objects.filter(guardian_account_id__in=gids).values_list("student_id", flat=True)).exclude(pk=s.pk)
        return Response({"possible_siblings": [{"id": str(x.pk), "name": f"{x.first_name} {x.last_name}", "class_id": str(x.current_class_id) if x.current_class_id else None} for x in sib],
                         "note": "Verify before linking."})


class DigitalId(SchoolView):
    perm = {"GET": "students.student.view"}

    def get(self, request, school_id, pk):
        s = apply_scope(Student.objects.select_related("current_class"), Student, request.scope, request.user, "account").filter(pk=pk).first()
        if not s:
            raise not_found()
        return Response({"school": request.school.name, "name": f"{s.first_name} {s.last_name}", "class": s.current_class.name if s.current_class else None,
                         "student_id": s.student_id, "qr": s.qr_token, "photo": s.photo.url if s.photo else None})


class QRLookup(SchoolView):
    """Scan Student QR (attendance, library, events, transport)."""
    perm = {"GET": "students.student.view"}

    def get(self, request, school_id, token):
        s = Student.objects.filter(qr_token=token).first()
        if not s:
            raise not_found()
        return Response({"id": str(s.pk), "name": f"{s.first_name} {s.last_name}", "student_id": s.student_id, "class_id": str(s.current_class_id) if s.current_class_id else None})


class Promote(SchoolView):
    """Bulk promotion: preview first (criteria + data shown), apply only with confirm. Student ID never changes."""
    perm = {"POST": "students.enrollment.approve"}

    def post(self, request, school_id):
        from core.errors import ApiError
        from m08_students.models import Enrollment
        from m11_classes.models import SchoolClass
        src = SchoolClass.objects.filter(pk=request.data.get("from_class")).first()
        dst = SchoolClass.objects.filter(pk=request.data.get("to_class")).first()
        session = request.data.get("session")
        if not (src and dst):
            raise ApiError("validation_error", "from_class and to_class are required.")
        ids = request.data.get("student_ids")
        qs = Student.objects.filter(current_class=src, lifecycle="ENROLLED")
        if ids:
            qs = qs.filter(pk__in=ids)
        students = list(qs)
        if request.data.get("confirm") is not True:
            return Response({"preview": True, "count": len(students), "from": src.name, "to": dst.name, "students": [f"{s.first_name} {s.last_name}" for s in students[:100]],
                             "note": "Send confirm: true to apply. History is preserved (new enrolment, same Student ID)."})
        for s in students:
            Enrollment.objects.filter(student=s, school_class=src, state="ACTIVE").update(state="PROMOTED")
            Enrollment.objects.create(school=request.school, student=s, session_id=session, school_class=dst, state="ACTIVE", created_by=request.user)
            s.current_class = dst
            s.save(update_fields=["current_class"])
        from core.audit import audit
        audit("students.promoted", actor=request.user, school=request.school, obj=dst, after={"count": len(students), "from": src.name})
        return Response({"promoted": len(students)})


school_urlpatterns = [
    path("students/duplicates/scan", DuplicateScan.as_view()),
    path("students/promote", Promote.as_view()),
    path("students/students/<uuid:pk>/siblings", Siblings.as_view()),
    path("students/students/<uuid:pk>/digital-id", DigitalId.as_view()),
    path("students/qr/<str:token>", QRLookup.as_view()),
]
urlpatterns = []
