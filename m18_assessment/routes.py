from rest_framework.response import Response

from core.audit import audit
from core.errors import ApiError, not_found
from core.scope import ensure_class_access
from m02_memberships.views import SchoolView
from django.urls import path

from . import services
from .models import Assessment, ScoreEntry, ScoreImportJob


def _assessment(request, pk):
    a = Assessment.objects.filter(pk=pk).first()
    if not a:
        raise not_found()
    ensure_class_access(request, a.school_class_id)
    return a


class ScoresView(SchoolView):
    """GET scores; PUT typed bulk entry [{student_id, raw|status, note}]."""
    perm = {"GET": "assessment.score_entry.view", "PUT": "assessment.score_entry.create"}

    def get(self, request, school_id, pk):
        a = _assessment(request, pk)
        entries = {str(s.student_id): s for s in ScoreEntry.objects.filter(assessment=a)}
        rows = []
        for r in services.roster_for(a):
            s = entries.get(r["id"])
            rows.append({**r, "raw": None if not s or s.raw is None else str(s.raw), "status": s.score_status if s else "MISSING", "version": s.version if s else 0})
        missing = [r for r in rows if r["status"] == "MISSING"]
        below = request.query_params.get("below")
        out = {"assessment": {"id": str(a.pk), "title": a.title, "max_score": str(a.max_score), "state": a.state},
               "rows": rows, "summary": {"students": len(rows), "entered": len(rows) - len(missing), "missing": len(missing)}}
        if below:
            out["below"] = [r for r in rows if r["raw"] is not None and float(r["raw"]) < float(below)]
        return Response(out)

    def put(self, request, school_id, pk):
        a = _assessment(request, pk)
        res = services.write_scores(a, request.data.get("entries", []), request.user, method="MANUAL",
                                    allow_replace=bool(request.data.get("confirm_replace")))
        return Response(res)


class ScoresMissing(SchoolView):
    perm = {"GET": "assessment.score_entry.view"}

    def get(self, request, school_id, pk):
        a = _assessment(request, pk)
        done = set(map(str, ScoreEntry.objects.filter(assessment=a).values_list("student_id", flat=True)))
        return Response({"missing": [r for r in services.roster_for(a) if r["id"] not in done]})


class ScoresPropose(SchoolView):
    """Voice transcript / typed text / OCR rows / Excel rows -> PROPOSAL. Never writes scores."""
    perm = {"POST": "assessment.score_entry.create"}
    throttle_scope = "ai"

    def post(self, request, school_id, pk):
        a = _assessment(request, pk)
        d = request.data
        source = d.get("source", "voice")
        if source in ("voice", "text"):
            proposal = services.propose_from_text(a, d.get("text", ""), start=int(d.get("sequential_start", 0)))
        elif source in ("ocr", "rows"):
            proposal = services.propose_from_rows(a, d.get("rows", []))
        else:
            raise ApiError("validation_error", "source must be voice, text, ocr or rows.")
        job = ScoreImportJob.objects.create(school=request.school, assessment=a, source={"voice": "VOICE", "text": "VOICE", "ocr": "OCR", "rows": "API"}[source],
                                            rows=proposal["entries"], issues=proposal["issues"], created_by=request.user)
        return Response({"job_id": str(job.pk), **proposal})


class ScoresExcel(SchoolView):
    perm = {"POST": "assessment.score_entry.create"}

    def post(self, request, school_id, pk):
        a = _assessment(request, pk)
        f = request.FILES.get("file")
        if not f:
            raise ApiError("validation_error", "file is required.", fields={"file": ["Required."]})
        rows, header = services.rows_from_upload(f)
        cols = services.detect_columns(header)
        mapping = {"name": request.data.get("name_column") or cols["name"], "id": request.data.get("id_column") or cols["id"],
                   "score": request.data.get("score_column") or cols["score"]}
        if not mapping["score"]:
            return Response({"needs_mapping": True, "columns": header, "detected": cols}, status=200)
        proposal = services.propose_from_rows(a, rows, name_key=mapping["name"] or "name", id_key=mapping["id"] or "admission_no", score_key=mapping["score"])
        job = ScoreImportJob.objects.create(school=request.school, assessment=a, source="EXCEL", rows=proposal["entries"], issues=proposal["issues"], created_by=request.user)
        return Response({"job_id": str(job.pk), "mapping": mapping, "columns": header, **proposal})


class ScoresConfirm(SchoolView):
    """Human confirmation: applies only entries without issues (plus explicit overrides). Replacing a different
    existing score needs confirm_replace=true."""
    perm = {"POST": "assessment.score_entry.create"}

    def post(self, request, school_id, pk):
        a = _assessment(request, pk)
        job = ScoreImportJob.objects.filter(pk=request.data.get("job_id"), assessment=a, state="PROPOSED").first()
        if not job:
            raise not_found("Proposal not found or already used.")
        overrides = {int(o["index"]): o for o in request.data.get("overrides", [])}
        entries = []
        for i, e in enumerate(job.rows):
            o = overrides.get(i, {})
            if o.get("discard"):
                continue
            sid = o.get("student_id") or e.get("student_id")
            raw = o["raw"] if "raw" in o else e.get("raw")
            status = o.get("status") or e.get("status", "OK")
            if status == "UNCLEAR":
                status = o.get("status")
                if not status:
                    continue  # absent-or-missing question unanswered: never guess
            blocking = [x for x in e.get("issues", []) if x["code"] not in ("ambiguous_name", "unknown_student", "no_name") or not o.get("student_id")]
            if blocking and not (o.get("student_id") or o.get("raw") is not None):
                continue
            if any(x["code"] in ("above_max", "denominator_mismatch") for x in e.get("issues", [])) and "raw" not in o:
                continue
            if sid:
                entries.append({"student_id": sid, "raw": raw, "status": status})
        method = {"VOICE": "VOICE", "OCR": "OCR", "EXCEL": "EXCEL", "API": "IMPORT"}.get(job.source, "IMPORT")
        res = services.write_scores(a, entries, request.user, method=method, allow_replace=bool(request.data.get("confirm_replace")))
        job.state = "CONFIRMED" if not res["needs_confirmation"] else "PROPOSED"
        job.save()
        return Response(res)


class ScoresDiscard(SchoolView):
    perm = {"POST": "assessment.score_entry.create"}

    def post(self, request, school_id, pk):
        ScoreImportJob.objects.filter(pk=request.data.get("job_id"), assessment_id=pk, state="PROPOSED").update(state="DISCARDED")
        return Response(status=204)


school_urlpatterns = [
    path("assessment/assessments/<uuid:pk>/scores", ScoresView.as_view()),
    path("assessment/assessments/<uuid:pk>/scores/missing", ScoresMissing.as_view()),
    path("assessment/assessments/<uuid:pk>/scores/propose", ScoresPropose.as_view()),
    path("assessment/assessments/<uuid:pk>/scores/excel", ScoresExcel.as_view()),
    path("assessment/assessments/<uuid:pk>/scores/confirm", ScoresConfirm.as_view()),
    path("assessment/assessments/<uuid:pk>/scores/discard", ScoresDiscard.as_view()),
]
