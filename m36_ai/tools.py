"""Permission-filtered tools. The AI never touches the database directly: it can only call these, and each
call runs as the requesting user with that user's scopes. READ tools execute immediately. WRITE tools only
create a pending confirmation. There is deliberately NO tool to approve, publish, vote, edit grades, run
payroll, make disciplinary/medical decisions or send official communication."""
from dataclasses import dataclass, field
from datetime import timedelta
from decimal import Decimal as D
from typing import Callable

from django.apps import apps
from django.db.models import Count, Q, Sum
from django.utils import timezone

from core.permission_codes import scope_for
from core.registry import REGISTRY
from core.scope import apply_scope

FORBIDDEN_CAPABILITIES = ["approve", "publish_results", "edit_grades", "payroll", "disciplinary_decision", "medical_diagnosis",
                          "vote", "accuse", "bypass_permissions", "send_official_communication"]


@dataclass
class ToolContext:
    user: object
    school: object
    perms: object
    scope_default: str = "school"
    lang: str = "en"

    def scope(self, code):
        return scope_for(self.perms, code)

    def allowed(self, code):
        return self.scope(code) is not None

    def qs(self, model, code, scope_field=None):
        sc = self.scope(code)
        if sc is None:
            raise PermissionError(code)
        return apply_scope(model.objects.all(), model, sc, self.user, scope_field)


@dataclass
class Tool:
    name: str
    description: str
    schema: dict
    perm: str
    fn: Callable
    write: bool = False
    summarize: Callable = None
    needs_ai_perm: bool = True

    def api(self):
        return {"name": self.name, "description": self.description, "input_schema": {"type": "object", **self.schema}}


TOOLS: dict[str, Tool] = {}


def tool(name, description, perm, properties=None, required=None, write=False, summarize=None):
    def deco(fn):
        TOOLS[name] = Tool(name, description, {"properties": properties or {}, "required": required or []}, perm, fn, write, summarize)
        return fn
    return deco


def _name(s):
    return f"{s.first_name} {s.last_name}".strip()


# ------------------------------------------------------------------ READ tools
@tool("find_students", "Find students by name, admission number or class.", "students.student.view",
      {"query": {"type": "string"}, "class_id": {"type": "string"}}, ["query"])
def find_students(ctx, query="", class_id=None):
    from m08_students.models import Student
    qs = ctx.qs(Student, "students.student.view", "account").filter(
        Q(first_name__icontains=query) | Q(last_name__icontains=query) | Q(admission_no__icontains=query) | Q(student_id__icontains=query))
    if class_id:
        qs = qs.filter(current_class_id=class_id)
    return {"students": [{"id": str(s.pk), "name": _name(s), "admission_no": s.admission_no, "class_id": str(s.current_class_id) if s.current_class_id else None} for s in qs[:15]]}


def attendance_percentage(student_id, days=30, school=None):
    from m15_attendance.services import student_summary
    return student_summary(student_id, days=days)


@tool("student_summary", "Summary of one student: attendance, fees balance and latest published result (only the parts you may see).", "students.student.view",
      {"student_id": {"type": "string"}}, ["student_id"])
def student_summary(ctx, student_id):
    from m08_students.models import Student
    s = ctx.qs(Student, "students.student.view", "account").filter(pk=student_id).first()
    if not s:
        return {"error": "Student not found or not visible to you."}
    out = {"student": {"id": str(s.pk), "name": _name(s), "class_id": str(s.current_class_id) if s.current_class_id else None, "lifecycle": s.lifecycle}}
    if ctx.allowed("attendance.attendance_record.view"):
        out["attendance"] = attendance_percentage(s.pk)
    if ctx.allowed("fees.invoice.view"):
        from m21_fees.models import Invoice
        agg = Invoice.objects.filter(student=s).exclude(state__in=["CANCELLED", "WRITTEN_OFF", "DRAFT"]).aggregate(t=Sum("total_kobo"), p=Sum("paid_kobo"))
        out["fees"] = {"outstanding_kobo": int((agg["t"] or 0) - (agg["p"] or 0)), "currency": "NGN"}
    if ctx.allowed("results.term_result.view"):
        from m19_results.models import TermResult
        q = TermResult.objects.filter(student=s)
        if ctx.scope("results.term_result.view") in ("own", "own_children"):
            q = q.filter(published=True)
        tr = q.order_by("-created_at").first()
        if tr:
            out["latest_result"] = {"term_id": str(tr.term_id), "average": None if tr.average is None else str(tr.average), "position": tr.position, "complete": tr.complete}
    return out


@tool("outstanding_fees", "List students with outstanding fee balances (optionally for one class).", "fees.invoice.view",
      {"class_id": {"type": "string"}, "min_kobo": {"type": "integer"}})
def outstanding_fees(ctx, class_id=None, min_kobo=1):
    from m21_fees.models import Invoice
    qs = ctx.qs(Invoice, "fees.invoice.view", "payer_account").exclude(state__in=["CANCELLED", "WRITTEN_OFF", "DRAFT", "PAID"])
    if class_id:
        qs = qs.filter(student__current_class_id=class_id)
    rows = {}
    for i in qs.select_related("student")[:2000]:
        bal = i.total_kobo - i.paid_kobo
        if bal >= min_kobo:
            r = rows.setdefault(str(i.student_id), {"student_id": str(i.student_id), "name": _name(i.student), "balance_kobo": 0})
            r["balance_kobo"] += bal
    out = sorted(rows.values(), key=lambda r: -r["balance_kobo"])
    return {"count": len(out), "total_kobo": sum(r["balance_kobo"] for r in out), "students": out[:30]}


@tool("low_attendance_students", "Students whose attendance is below a threshold percentage in the last N days.", "attendance.attendance_record.view",
      {"threshold": {"type": "number"}, "days": {"type": "integer"}, "class_id": {"type": "string"}})
def low_attendance_students(ctx, threshold=80, days=30, class_id=None):
    from m08_students.models import Student
    from m15_attendance.services import student_summary
    qs = ctx.qs(Student, "students.student.view", "account")
    if class_id:
        qs = qs.filter(current_class_id=class_id)
    out = []
    for s in qs[:500]:
        sm = student_summary(s.pk, days=days)
        if sm["recorded_days"] and sm["percentage"] is not None and sm["percentage"] < float(threshold):
            out.append({"student_id": str(s.pk), "name": _name(s), **sm})
    return {"threshold": threshold, "days": days, "count": len(out), "students": sorted(out, key=lambda r: r["percentage"])[:30]}


@tool("pending_results", "Which result sheets are not yet submitted/locked, and which scores are missing.", "results.sheet.view",
      {"term_id": {"type": "string"}, "class_id": {"type": "string"}})
def pending_results(ctx, term_id=None, class_id=None):
    from m19_results.models import ResultSheet
    qs = ctx.qs(ResultSheet, "results.sheet.view", "teacher__account").exclude(state__in=["LOCKED", "PUBLISHED"]).select_related("school_class", "subject")
    if term_id:
        qs = qs.filter(term_id=term_id)
    if class_id:
        qs = qs.filter(school_class_id=class_id)
    by_state = {}
    for s in qs[:500]:
        by_state[s.state] = by_state.get(s.state, 0) + 1
    return {"count": qs.count(), "by_state": by_state,
            "sheets": [{"id": str(s.pk), "class": s.school_class.name, "subject": s.subject.name, "state": s.state, "incomplete": (s.summary or {}).get("incomplete")} for s in qs[:30]]}


@tool("missing_scores", "Students without a score for an assessment.", "assessment.score_entry.view", {"assessment_id": {"type": "string"}}, ["assessment_id"])
def missing_scores(ctx, assessment_id):
    from m18_assessment.models import Assessment, ScoreEntry
    from m18_assessment.services import roster_for
    a = ctx.qs(Assessment, "assessment.assessment.view", "teacher__account").filter(pk=assessment_id).first()
    if not a:
        return {"error": "Assessment not found or not yours."}
    done = set(map(str, ScoreEntry.objects.filter(assessment=a).values_list("student_id", flat=True)))
    return {"assessment": a.title, "missing": [r for r in roster_for(a) if r["id"] not in done]}


@tool("class_result_status", "Compilation status of a class's results for a term.", "results.sheet.view",
      {"class_id": {"type": "string"}, "term_id": {"type": "string"}}, ["class_id", "term_id"])
def class_result_status(ctx, class_id, term_id):
    from m19_results.models import ResultSheet, TermResult
    sheets = ctx.qs(ResultSheet, "results.sheet.view", "teacher__account").filter(school_class_id=class_id, term_id=term_id)
    t = TermResult.objects.filter(school_class_id=class_id, term_id=term_id)
    return {"sheets": sheets.count(), "by_state": dict(sheets.values_list("state").annotate(c=Count("id"))), "students": t.count(), "complete": t.filter(complete=True).count()}


@tool("count_records", "Count records of a school resource (e.g. students.student, library.loan, events.event) with simple filters.", "*",
      {"resource": {"type": "string"}, "filters": {"type": "object"}}, ["resource"])
def count_records(ctx, resource, filters=None):
    spec = REGISTRY.get(resource)
    if not spec:
        return {"error": f"Unknown resource. Examples: {', '.join(list(REGISTRY)[:12])}"}
    if not ctx.allowed(f"{resource}.view"):
        return {"error": "You do not have permission to view this."}
    allowed = set(spec.filter_fields) | {"state", "status"} | set(spec.stats.keys() and [])
    qs = apply_scope(spec.model.objects.all(), spec.model, ctx.scope(f"{resource}.view"), ctx.user, spec.scope_field)
    for k, v in (filters or {}).items():
        if k in allowed:
            qs = qs.filter(**{k: v})
    return {"resource": resource, "count": qs.count()}


@tool("search_everything", "Search across students, staff, documents, requests, events, books etc. (only what you may see).", "*",
      {"q": {"type": "string"}}, ["q"])
def search_everything(ctx, q):
    from m41_search.services import search
    return {"results": search(ctx.user, ctx.school, ctx.perms, q, limit=15)}


@tool("answer_from_knowledge_base", "Answer parent/community questions ONLY from published official knowledge-base articles.", "community.knowledge_article.view",
      {"question": {"type": "string"}}, ["question"])
def answer_from_knowledge_base(ctx, question):
    from m34_community.models import KnowledgeArticle
    words = [w for w in question.lower().split() if len(w) > 3][:8]
    cond = Q()
    for w in words:
        cond |= Q(title__icontains=w) | Q(body__icontains=w)
    arts = KnowledgeArticle.objects.filter(state="PUBLISHED", official=True).filter(cond)[:3] if words else []
    if not arts:
        return {"found": False, "message": "No official article answers this. Suggest contacting the school office."}
    return {"found": True, "articles": [{"title": a.title, "excerpt": a.body[:600]} for a in arts]}


@tool("report_comment_facts", "Factual data (scores per subject, attendance) a teacher can use to write a report comment. Facts only.", "results.subject_result.view",
      {"student_id": {"type": "string"}, "term_id": {"type": "string"}}, ["student_id", "term_id"])
def report_comment_facts(ctx, student_id, term_id):
    from m19_results.models import SubjectResult
    rows = ctx.qs(SubjectResult, "results.subject_result.view").filter(student_id=student_id, term_id=term_id).select_related("subject")
    out = {"subjects": [{"subject": r.subject.name, "total": None if r.total is None else str(r.total), "grade": r.grade} for r in rows]}
    if ctx.allowed("attendance.attendance_record.view"):
        out["attendance"] = attendance_percentage(student_id, 90)
    out["instruction"] = "Draft only from these facts. A teacher must review and approve."
    return out


@tool("upcoming_events", "Upcoming school events.", "events.event.view", {"days": {"type": "integer"}})
def upcoming_events(ctx, days=14):
    from m31_events.models import Event
    now = timezone.now()
    qs = Event.objects.filter(start_at__gte=now, start_at__lte=now + timedelta(days=days), state__in=["APPROVED", "OPEN", "ONGOING"]).order_by("start_at")[:15]
    return {"events": [{"title": e.title, "start_at": e.start_at.isoformat(), "venue": e.venue} for e in qs]}


# ------------------------------------------------------------------ WRITE tools (need human confirmation)
def _sum_scores(ctx, a):
    return f"Enter {len(a.get('entries', []))} score(s) for assessment {a.get('assessment_id')}."


@tool("enter_scores", "Propose entering raw scores for an assessment. Requires user confirmation.", "assessment.score_entry.create",
      {"assessment_id": {"type": "string"}, "entries": {"type": "array", "items": {"type": "object", "properties": {
          "student_id": {"type": "string"}, "raw": {"type": "number"}, "status": {"type": "string"}}}}}, ["assessment_id", "entries"], write=True, summarize=_sum_scores)
def enter_scores(ctx, assessment_id, entries):
    from core.scope import ensure_class_access  # noqa: F401
    from m18_assessment import services
    from m18_assessment.models import Assessment
    a = ctx.qs(Assessment, "assessment.assessment.view", "teacher__account").filter(pk=assessment_id).first()
    if not a:
        return {"error": "Assessment not found or not yours."}
    return services.write_scores(a, entries, ctx.user, method="VOICE")


@tool("mark_attendance", "Propose marking attendance for a class and date. Requires confirmation.", "attendance.attendance_session.create",
      {"class_id": {"type": "string"}, "date": {"type": "string"}, "entries": {"type": "array", "items": {"type": "object"}}}, ["class_id", "entries"], write=True,
      summarize=lambda c, a: f"Mark attendance for {len(a.get('entries', []))} student(s) on {a.get('date', 'today')}.")
def mark_attendance(ctx, class_id, entries, date=None):
    from m15_attendance.services import bulk_mark
    return bulk_mark(ctx.school, ctx.user, class_id, date, entries, method="VOICE")


@tool("create_announcement_draft", "Create a DRAFT announcement (never sends). Requires confirmation.", "communication.announcement.create",
      {"title": {"type": "string"}, "body": {"type": "string"}, "audience": {"type": "object"}}, ["title", "body"], write=True,
      summarize=lambda c, a: f"Create a draft announcement '{a.get('title')}' (it will NOT be sent until a person approves).")
def create_announcement_draft(ctx, title, body, audience=None):
    from m25_communication.models import Announcement
    a = Announcement.objects.create(school=ctx.school, title=title[:200], body=body, audience=audience or {"all": True}, state="DRAFT", sender=ctx.user, created_by=ctx.user)
    return {"announcement_id": str(a.pk), "state": "DRAFT"}


@tool("save_report_comment_draft", "Save an AI-drafted report comment as DRAFT for the teacher to review. Requires confirmation.", "results.report_comment.create",
      {"student_id": {"type": "string"}, "term_id": {"type": "string"}, "text": {"type": "string"}, "kind": {"type": "string"}}, ["student_id", "term_id", "text"], write=True,
      summarize=lambda c, a: "Save a DRAFT report comment (a teacher must approve it before parents see it).")
def save_report_comment_draft(ctx, student_id, term_id, text, kind="SUBJECT"):
    from m19_results.models import ReportComment
    rc = ReportComment.objects.create(school=ctx.school, student_id=student_id, term_id=term_id, kind=kind if kind in ("SUBJECT", "FORM_TEACHER", "PRINCIPAL") else "SUBJECT",
                                      text=text, ai_drafted=True, state="DRAFT", author=ctx.user, created_by=ctx.user)
    return {"comment_id": str(rc.pk), "state": "DRAFT"}


@tool("create_task", "Create a task for yourself or a colleague. Requires confirmation.", "command_center.task.create",
      {"title": {"type": "string"}, "detail": {"type": "string"}, "due_at": {"type": "string"}}, ["title"], write=True,
      summarize=lambda c, a: f"Create task: {a.get('title')}")
def create_task(ctx, title, detail="", due_at=None):
    from m35_command_center.models import Task
    t = Task.objects.create(school=ctx.school, title=title[:200], detail=detail, assignee=ctx.user, source="ai", created_by=ctx.user)
    return {"task_id": str(t.pk)}


def tools_for(ctx):
    """Only tools the caller may use (tool exists in prompt only if permitted)."""
    out = []
    for t in TOOLS.values():
        if t.perm == "*" or ctx.allowed(t.perm):
            out.append(t)
    return out
