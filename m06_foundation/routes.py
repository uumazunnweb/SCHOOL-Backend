import io

from django.urls import path
from rest_framework.response import Response

from core.audit import audit
from core.errors import ApiError, not_found
from core.models import NumberFormat
from m02_memberships.views import SchoolView


class SchoolProfile(SchoolView):
    perm = {"GET": "foundation.school_profile.view", "PATCH": "foundation.school_profile.update"}
    allow_inactive_school = True
    FIELDS = ["name", "address", "state", "lga", "phone", "email", "registration_number", "logo"]

    def get(self, request, school_id):
        s = request.school
        return Response({"id": str(s.pk), "school_number": s.school_number, "code": s.code, "status": s.status, "settings": s.settings, **{f: (str(getattr(s, f)) if f == "logo" and getattr(s, f) else getattr(s, f)) for f in self.FIELDS}})

    def patch(self, request, school_id):
        s, before = request.school, {f: str(getattr(s_, f, "")) for s_ in [request.school] for f in self.FIELDS}
        for f in self.FIELDS:
            if f in request.data:
                setattr(s, f, request.data[f])
        if "settings" in request.data and isinstance(request.data["settings"], dict):
            s.settings = {**s.settings, **request.data["settings"]}
        if request.FILES.get("logo"):
            s.logo = request.FILES["logo"]
        s.save()
        audit("school.profile_updated", actor=request.user, school=s, obj=s, before=before)
        return Response({"ok": True})


class Numbering(SchoolView):
    perm = {"GET": "foundation.school_profile.view", "PUT": "foundation.school_profile.update"}

    def get(self, request, school_id):
        return Response({"results": [{"key": n.key, "pattern": n.pattern, "padding": n.padding, "reset_yearly": n.reset_yearly} for n in NumberFormat.objects.filter(school=request.school)]})

    def put(self, request, school_id):
        key, pattern = request.data.get("key"), request.data.get("pattern", "")
        if not key or "{SEQ}" not in pattern and "{RAND8}" not in pattern:
            raise ApiError("validation_error", "Pattern must contain {SEQ} or {RAND8}.")
        NumberFormat.objects.update_or_create(school=request.school, key=key, defaults={"pattern": pattern, "padding": int(request.data.get("padding", 6)), "reset_yearly": bool(request.data.get("reset_yearly", True))})
        audit("numbering.updated", actor=request.user, school=request.school, resource_type="NumberFormat", resource_id=key, after={"pattern": pattern})
        return Response({"ok": True})


class MigrationRun(SchoolView):
    """upload -> map fields -> detect duplicates -> validate -> preview -> human confirm -> import -> audit."""
    perm = {"POST": "foundation.migration_job.update"}

    def post(self, request, school_id, pk, step):
        from m06_foundation.models import MigrationJob
        job = MigrationJob.objects.filter(pk=pk).first()
        if not job:
            raise not_found()
        rows, header = self._rows(job)
        if step == "map":
            job.mapping = request.data.get("mapping", {})
            job.state = "MAPPED"
            job.report = {"columns": header, "rows": len(rows)}
        elif step in ("validate", "preview"):
            issues, dups = self._validate(job, rows)
            job.report, job.duplicates = {"rows": len(rows), "issues": issues[:200], "issue_count": len(issues)}, dups[:100]
            job.state = "VALIDATED" if step == "validate" else "PREVIEWED"
        elif step == "import":
            if job.state != "CONFIRMED":
                raise ApiError("conflict", "A person must confirm the preview before import.", 409)
            made = self._import(job, rows, request)
            job.report = {**job.report, "imported": made}
            job.state = "IMPORTED"
            audit("migration.imported", actor=request.user, school=request.school, obj=job, after={"imported": made})
        else:
            raise not_found()
        job.save()
        return Response({"state": job.state, "report": job.report, "duplicates": job.duplicates})

    def _rows(self, job):
        if not job.file:
            raise ApiError("validation_error", "No file uploaded.")
        from m18_assessment.services import rows_from_upload
        class F:
            name, = (job.file.name,)
            def read(s): return job.file.read()
        return rows_from_upload(F())

    def _map(self, job, row):
        return {f: row.get(c, "") for f, c in (job.mapping or {}).items()}

    def _validate(self, job, rows):
        from m08_students.models import Student
        issues, dups, seen = [], [], set()
        for i, r in enumerate(rows):
            m = self._map(job, r)
            if job.target == "students":
                if not m.get("first_name") or not m.get("last_name"):
                    issues.append({"row": i + 2, "message": "first_name and last_name are required."})
                key = (m.get("first_name", "").lower(), m.get("last_name", "").lower(), str(m.get("dob", "")))
                if key in seen or Student.objects.filter(first_name__iexact=key[0], last_name__iexact=key[1]).exists():
                    dups.append({"row": i + 2, "name": f"{key[0]} {key[1]}"})
                seen.add(key)
        return issues, dups

    def _import(self, job, rows, request):
        from m08_students.models import Student
        n = 0
        skip = {d["row"] for d in job.duplicates} if request.data.get("skip_duplicates", True) else set()
        for i, r in enumerate(rows):
            if i + 2 in skip:
                continue
            m = self._map(job, r)
            if job.target == "students" and m.get("first_name") and m.get("last_name"):
                Student.objects.create(school=request.school, first_name=m["first_name"], last_name=m["last_name"], gender=m.get("gender", ""), lifecycle="ENROLLED", created_by=request.user)
                n += 1
        return n


school_urlpatterns = [path("foundation/profile", SchoolProfile.as_view()), path("foundation/numbering", Numbering.as_view()),
                      path("foundation/migration-jobs/<uuid:pk>/<str:step>", MigrationRun.as_view())]
urlpatterns = []
