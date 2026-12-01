from django.db.models import Q
from django.urls import path
from rest_framework.response import Response

from core.audit import audit
from core.errors import ApiError, forbidden, not_found
from core.pagination import StandardPagination
from core.permission_codes import scope_for
from core.scope import apply_scope, ensure_class_access
from m02_memberships.views import SchoolView

from . import engine, services
from .models import CalculationLog, ResultCorrection, ResultSheet, SubjectResult, TermResult


def _sheet(request, pk):
    sh = ResultSheet.objects.filter(pk=pk).select_related("school_class", "subject", "term").first()
    if not sh:
        raise not_found()
    ensure_class_access(request, sh.school_class_id)
    return sh


def sheet_dict(sh):
    return {"id": str(sh.pk), "school_class": str(sh.school_class_id), "class_name": sh.school_class.name,
            "subject": str(sh.subject_id), "subject_name": sh.subject.name, "term": str(sh.term_id), "term_name": sh.term.name,
            "state": sh.state, "calc_version": sh.calc_version, "rule_id": str(sh.rule_id) if sh.rule_id else None,
            "rule_version": (sh.rule_snapshot or {}).get("version"), "summary": sh.summary, "submitted_at": sh.submitted_at,
            "approved_at": sh.approved_at, "locked_at": sh.locked_at, "published_at": sh.published_at}


def result_dict(sr, full=False):
    d = {"id": str(sr.pk), "sheet": str(sr.sheet_id), "student": str(sr.student_id), "subject": str(sr.subject_id), "ca": None if sr.ca is None else str(sr.ca),
         "exam": None if sr.exam is None else str(sr.exam), "total": None if sr.total is None else str(sr.total), "grade": sr.grade,
         "remark": sr.remark, "complete": sr.complete, "passed": sr.passed, "calc_version": sr.calc_version, "rule_version": sr.rule_version}
    if full:
        d["components"] = sr.calc.get("components", [])
        d["issues"] = sr.calc.get("issues", [])
    return d


class RuleValidate(SchoolView):
    perm = {"POST": "results.result_rule.view"}

    def post(self, request, school_id):
        try:
            st = engine.Structure.from_dict(request.data.get("config") or request.data)
        except (KeyError, ValueError, TypeError, ArithmeticError) as e:
            raise ApiError("validation_error", f"Invalid rule: {e}")
        issues = engine.validate_structure(st)
        sample = request.data.get("sample_scores")
        return Response({"valid": not issues, "issues": issues, "sample": engine.calculate_subject(st, sample) if sample and not issues else None})


class Sheets(SchoolView):
    perm = {"GET": "results.sheet.view", "POST": "results.sheet.create"}

    def get(self, request, school_id):
        qs = apply_scope(ResultSheet.objects.select_related("school_class", "subject", "term"), ResultSheet, request.scope, request.user, "teacher__account")
        p = request.query_params
        for f in ("school_class", "subject", "term", "state"):
            if p.get(f):
                qs = qs.filter(**{f if f == "state" else f + "_id": p[f]})
        if request.scope in ("own", "own_children"):
            qs = qs.filter(state="PUBLISHED")
        pg = StandardPagination()
        return pg.get_paginated_response([sheet_dict(s) for s in pg.paginate_queryset(qs, request)])

    def post(self, request, school_id):
        from m06_foundation.models import Term
        from m11_classes.models import SchoolClass
        from m12_curriculum.models import Subject
        c = SchoolClass.objects.filter(pk=request.data.get("school_class")).first()
        s = Subject.objects.filter(pk=request.data.get("subject")).first()
        t = Term.objects.filter(pk=request.data.get("term")).first()
        if not (c and s and t):
            raise ApiError("validation_error", "school_class, subject and term are required.")
        ensure_class_access(request, c.pk)
        sh, created = services.get_or_create_sheet(request.school, c, s, t, request.user)
        if not sh.rule_id:
            raise ApiError("validation_error", "No result rule found for this class/subject. Create one under Result Setup first.", fields={"rule": ["Required."]})
        return Response(sheet_dict(sh), status=201 if created else 200)


class SheetDetail(SchoolView):
    perm = {"GET": "results.sheet.view"}

    def get(self, request, school_id, pk):
        sh = _sheet(request, pk)
        return Response({**sheet_dict(sh), "rule": sh.rule_snapshot, "issues_count": len(services.sheet_issues(sh)) if sh.state not in ("LOCKED", "PUBLISHED") else 0})


class SheetAction(SchoolView):
    """preview | compile | submit | review | approve | lock | publish | issues | results"""
    perm = {"GET": "results.sheet.view", "POST": "results.sheet.update"}
    APPROVAL = {"review", "approve", "lock", "publish"}

    def get(self, request, school_id, pk, action):
        sh = _sheet(request, pk)
        if action == "issues":
            return Response({"issues": services.sheet_issues(sh)})
        if action == "results":
            qs = SubjectResult.objects.filter(sheet=sh).select_related("student")
            if request.scope in ("own", "own_children"):
                qs = apply_scope(qs, SubjectResult, request.scope, request.user, None) if sh.state == "PUBLISHED" else qs.none()
            return Response({"sheet": sheet_dict(sh), "results": [{**result_dict(r, True), "name": f"{r.student.first_name} {r.student.last_name}"} for r in qs.order_by("student__last_name")]})
        raise not_found()

    def post(self, request, school_id, pk, action):
        sh = _sheet(request, pk)
        u = request.user
        if action in self.APPROVAL and scope_for(request.perms, "results.sheet.approve") is None:
            raise forbidden("Only authorised reviewers can do this.")
        if action == "preview":
            return Response(services.compile_sheet(sh, u, preview=True))
        if action == "compile":
            return Response(services.compile_sheet(sh, u))
        if action == "submit":
            return Response(sheet_dict(services.submit(sh, u)))
        if action == "review":
            return Response(sheet_dict(services.review(sh, u, request.data.get("decision", ""), request.data.get("note", ""))))
        if action == "approve":
            return Response(sheet_dict(services.review(sh, u, "approve", request.data.get("note", ""))))
        if action == "lock":
            return Response(sheet_dict(services.lock(sh, u)))
        if action == "publish":
            if scope_for(request.perms, "results.sheet.publish") is None and scope_for(request.perms, "results.sheet.approve") is None:
                raise forbidden()
            if request.data.get("confirm") is not True:
                raise ApiError("validation_error", "Publishing is final for parents. Send confirm: true.")
            return Response(sheet_dict(services.publish(sh, u)))
        if action == "rule-change-preview":
            from .models import ResultRule
            rule = ResultRule.objects.filter(pk=request.data.get("rule")).first()
            if not rule:
                raise not_found("Rule not found.")
            return Response(services.preview_rule_change(sh, rule, u))
        raise not_found()


class ResultDetail(SchoolView):
    perm = {"GET": "results.subject_result.view"}

    def get(self, request, school_id, pk):
        qs = apply_scope(SubjectResult.objects.select_related("student", "subject", "sheet"), SubjectResult, request.scope, request.user, None)
        sr = qs.filter(pk=pk).first()
        if not sr or (request.scope in ("own", "own_children") and sr.sheet.state != "PUBLISHED"):
            raise not_found()
        data = result_dict(sr, full=request.scope not in ("own", "own_children"))
        if request.scope in ("own", "own_children"):
            data["how_calculated"] = services.explain(sr)
        return Response(data)


class ResultExplain(SchoolView):
    perm = {"GET": "results.subject_result.view"}

    def get(self, request, school_id, pk):
        qs = apply_scope(SubjectResult.objects.select_related("subject", "sheet"), SubjectResult, request.scope, request.user, None)
        sr = qs.filter(pk=pk).first()
        if not sr or (request.scope in ("own", "own_children") and sr.sheet.state != "PUBLISHED"):
            raise not_found()
        return Response(services.explain(sr))


class CorrectionRequests(SchoolView):
    perm = {"GET": "results.correction.view", "POST": "results.correction.create"}

    def get(self, request, school_id, pk=None):
        qs = ResultCorrection.objects.select_related("subject_result__student", "subject_result__subject")
        if request.query_params.get("state"):
            qs = qs.filter(state=request.query_params["state"])
        if pk:
            qs = qs.filter(subject_result_id=pk)
        pg = StandardPagination()
        return pg.get_paginated_response([{"id": str(c.pk), "state": c.state, "reason": c.reason, "student": f"{c.subject_result.student.first_name} {c.subject_result.student.last_name}",
                                           "subject": c.subject_result.subject.name, "old_total": c.old_calc.get("total"), "new_total": c.new_calc.get("total"),
                                           "new_scores": c.new_scores, "created_at": c.created_at} for c in pg.paginate_queryset(qs, request)])

    def post(self, request, school_id, pk):
        sr = SubjectResult.objects.filter(pk=pk).select_related("sheet").first()
        if not sr:
            raise not_found()
        ensure_class_access(request, sr.school_class_id)
        from .models import ResultRule
        rule = ResultRule.objects.filter(pk=request.data.get("new_rule")).first() if request.data.get("new_rule") else None
        c = services.request_correction(sr, request.user, request.data.get("reason", ""), request.data.get("new_scores"), rule)
        return Response({"id": str(c.pk), "state": c.state}, status=201)


class CorrectionDecision(SchoolView):
    perm = {"POST": "results.correction.approve"}

    def post(self, request, school_id, pk, action):
        c = ResultCorrection.objects.filter(pk=pk).select_related("subject_result__sheet").first()
        if not c or c.state != "REQUESTED":
            raise not_found("Correction not found or already decided.")
        if c.requested_by_id == request.user.pk and not request.data.get("self_approval_ok"):
            raise forbidden("A different authorised person must approve your correction.")
        if action == "approve":
            services.apply_correction(c, request.user)
        elif action == "reject":
            c.state, c.decided_by = "REJECTED", request.user
            c.save()
            audit("result.correction_rejected", actor=request.user, school=request.school, obj=c, reason=request.data.get("reason", ""))
        else:
            raise not_found()
        return Response({"id": str(c.pk), "state": c.state})


class ClassCompile(SchoolView):
    """'Compile all' / 'Fix & compile' / publish for a class+term (Compilation Center)."""
    perm = {"GET": "results.sheet.view", "POST": "results.sheet.approve"}

    def _ctx(self, request):
        from m06_foundation.models import Term
        from m11_classes.models import SchoolClass
        d = request.query_params if request.method == "GET" else request.data
        c, t = SchoolClass.objects.filter(pk=d.get("school_class")).first(), Term.objects.filter(pk=d.get("term")).first()
        if not (c and t):
            raise ApiError("validation_error", "school_class and term are required.")
        return c, t

    def get(self, request, school_id):
        c, t = self._ctx(request)
        sheets = list(ResultSheet.objects.filter(school_class=c, term=t).select_related("subject"))
        issues = []
        for sh in sheets:
            if sh.state not in ("LOCKED", "PUBLISHED"):
                for i in services.sheet_issues(sh):
                    issues.append({**i, "subject": sh.subject.name, "sheet": str(sh.pk)})
        terms = TermResult.objects.filter(school_class=c, term=t)
        return Response({"school_class": c.name, "term": t.name, "subjects": len(sheets),
                         "sheets": [{"id": str(s.pk), "subject": s.subject.name, "state": s.state, "stats": s.summary} for s in sheets],
                         "students": terms.count(), "complete_results": terms.filter(complete=True).count(), "incomplete_results": terms.filter(complete=False).count(),
                         "issues_count": len(issues), "issues": issues[:200],
                         "checklist": {"scores_validated": not issues, "all_calculated": all(s.state != "DRAFT" for s in sheets) and bool(sheets),
                                       "all_approved": all(s.state in ("APPROVED", "LOCKED", "PUBLISHED") for s in sheets) and bool(sheets),
                                       "all_locked": all(s.state in ("LOCKED", "PUBLISHED") for s in sheets) and bool(sheets)}})

    def post(self, request, school_id):
        c, t = self._ctx(request)
        action = request.data.get("action", "compile")
        if action == "compile":
            return Response(services.compile_class(c, t, request.user))
        if action == "lock-all":
            n = 0
            for sh in ResultSheet.objects.filter(school_class=c, term=t, state="APPROVED"):
                services.lock(sh, request.user)
                n += 1
            return Response({"locked": n})
        if action == "approve-all":
            n = 0
            for sh in ResultSheet.objects.filter(school_class=c, term=t, state__in=["SUBMITTED", "UNDER_REVIEW"]):
                services.review(sh, request.user, "approve", request.data.get("note", ""))
                n += 1
            return Response({"approved": n})
        if action == "publish":
            if request.data.get("confirm") is not True:
                raise ApiError("validation_error", "Publishing results to parents needs confirm: true.")
            return Response(services.publish_class(c, t, request.user))
        raise ApiError("validation_error", "Unknown action.")


class TermResults(SchoolView):
    perm = {"GET": "results.term_result.view"}

    def get(self, request, school_id):
        qs = apply_scope(TermResult.objects.select_related("student"), TermResult, request.scope, request.user, None)
        p = request.query_params
        for f in ("school_class", "term", "student"):
            if p.get(f):
                qs = qs.filter(**{f + "_id": p[f]})
        if request.scope in ("own", "own_children"):
            qs = qs.filter(published=True)
        pg = StandardPagination()
        return pg.get_paginated_response([{"id": str(t.pk), "student": str(t.student_id), "name": f"{t.student.first_name} {t.student.last_name}", "total": None if t.total is None else str(t.total),
                                           "average": None if t.average is None else str(t.average), "gpa": None if t.gpa is None else str(t.gpa),
                                           "position": engine.ordinal(t.position) if t.position else None, "class_size": t.class_size, "complete": t.complete,
                                           "subjects": t.subjects, "promotion_status": t.promotion_status, "published": t.published}
                                          for t in pg.paginate_queryset(qs.order_by("position", "student__last_name"), request)])


class Broadsheet(SchoolView):
    perm = {"GET": "results.term_result.view"}

    def get(self, request, school_id):
        from m06_foundation.models import Term
        from m11_classes.models import SchoolClass
        c, t = SchoolClass.objects.filter(pk=request.query_params.get("school_class")).first(), Term.objects.filter(pk=request.query_params.get("term")).first()
        if not (c and t):
            raise ApiError("validation_error", "school_class and term are required.")
        ensure_class_access(request, c.pk)
        sheets = list(ResultSheet.objects.filter(school_class=c, term=t).select_related("subject"))
        subjects = [{"id": str(s.subject_id), "name": s.subject.name} for s in sheets]
        rows = []
        for tr in TermResult.objects.filter(school_class=c, term=t).select_related("student").order_by("position", "student__last_name"):
            by = {x["subject"]: x for x in tr.subjects}
            rows.append({"student": f"{tr.student.first_name} {tr.student.last_name}", "scores": [by.get(s["id"], {}).get("total") for s in subjects],
                         "grades": [by.get(s["id"], {}).get("grade") for s in subjects], "total": None if tr.total is None else str(tr.total),
                         "average": None if tr.average is None else str(tr.average), "position": tr.position})
        return Response({"class": c.name, "term": t.name, "subjects": subjects, "rows": rows})


class CalculationHistory(SchoolView):
    """'How did Ahmad get 81?' - exact calculation, years later."""
    perm = {"GET": "results.calculation_log.view"}

    def get(self, request, school_id):
        qs = CalculationLog.objects.all().order_by("-created_at")
        p = request.query_params
        for f in ("student", "subject", "term", "sheet"):
            if p.get(f):
                qs = qs.filter(**{f + "_id": p[f]})
        pg = StandardPagination()
        return pg.get_paginated_response([{"id": str(c.pk), "rule_version": c.rule_version, "calc_version": c.calc_version, "inputs": c.inputs, "output": c.output, "reason": c.reason, "at": c.created_at}
                                          for c in pg.paginate_queryset(qs, request)])


school_urlpatterns = [
    path("results/rules/validate", RuleValidate.as_view()),
    path("results/sheets", Sheets.as_view()),
    path("results/sheets/<uuid:pk>", SheetDetail.as_view()),
    path("results/sheets/<uuid:pk>/<str:action>", SheetAction.as_view()),
    path("results/results/<uuid:pk>", ResultDetail.as_view()),
    path("results/results/<uuid:pk>/explain", ResultExplain.as_view()),
    path("results/results/<uuid:pk>/correction-requests", CorrectionRequests.as_view()),
    path("results/corrections", CorrectionRequests.as_view()),
    path("results/corrections/<uuid:pk>/<str:action>", CorrectionDecision.as_view()),
    path("results/compilation", ClassCompile.as_view()),
    path("results/term-results", TermResults.as_view()),
    path("results/broadsheet", Broadsheet.as_view()),
    path("results/calculations", CalculationHistory.as_view()),
]
