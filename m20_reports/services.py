import secrets

from django.core.files.base import ContentFile
from django.db import transaction

from core.audit import audit
from core.errors import ApiError

from .pdf import render_table_pdf


def build_report_data(student, term, school_class):
    """Snapshot of published results + attendance + comments for a student/term (report card source of truth)."""
    from m15_attendance.services import student_summary
    from m19_results.models import ReportComment, SubjectResult, TermResult
    tr = TermResult.objects.filter(student=student, term=term).first()
    if not tr:
        raise ApiError("validation_error", "No compiled term result for this student.")
    subs = []
    for sr in SubjectResult.objects.filter(student=student, term=term, sheet__state__in=["LOCKED", "PUBLISHED"]).select_related("subject"):
        subs.append({"subject": sr.subject.name, "ca": str(sr.ca) if sr.ca is not None else None, "exam": str(sr.exam) if sr.exam is not None else None, "total": str(sr.total) if sr.total is not None else None, "grade": sr.grade, "remark": sr.remark})
    comments = {c.kind: c.text for c in ReportComment.objects.filter(student=student, term=term, state="APPROVED", subject__isnull=True)}
    att = student_summary(student.pk, days=120)
    return {"student": f"{student.first_name} {student.last_name}", "student_id": student.student_id, "class": school_class.name if school_class else "", "term": term.name,
            "subjects": subs, "total": str(tr.total) if tr.total is not None else None, "average": str(tr.average) if tr.average is not None else None, "gpa": str(tr.gpa) if tr.gpa is not None else None,
            "position": tr.position, "class_size": tr.class_size, "attendance_pct": att["percentage"], "comments": comments, "promotion_status": tr.promotion_status}


@transaction.atomic
def generate_report_card(student, term, user):
    from .models import ReportCard
    school_class = student.current_class
    data = build_report_data(student, term, school_class)
    rc, created = ReportCard.objects.get_or_create(school=student.school, student=student, term=term, defaults={"school_class": school_class, "data": data, "created_by": user, "qr_token": secrets.token_urlsafe(18)})
    if not created:
        if rc.state == "PUBLISHED":
            rc.state, rc.version_no = "REVISED", rc.version_no + 1
        rc.data = data
    rc.pdf.save(f"{rc.number}.pdf", ContentFile(render_pdf(rc)), save=False)
    rc.save()
    audit("report_card.generated", actor=user, school=student.school_id, obj=rc, after={"version": rc.version_no})
    return rc


def render_pdf(rc):
    d = rc.data
    rows = [[s["subject"], s["ca"] or "-", s["exam"] or "-", s["total"] or "-", s["grade"] or "-", s["remark"] or ""] for s in d["subjects"]]
    foot = [f"Average: {d['average']}   Position: {d['position'] or '-'} / {d['class_size']}   Attendance: {d['attendance_pct'] or '-'}%"]
    for k, v in d.get("comments", {}).items():
        foot.append(f"<b>{k.replace('_', ' ').title()}:</b> {v}")
    return render_table_pdf(f"Report Card - {d['term']}", rc.school.name, [f"Name: {d['student']}", f"Class: {d['class']}   ID: {d['student_id']}", f"Report No: {rc.number}"],
                            ["Subject", "CA", "Exam", "Total", "Grade", "Remark"], rows, foot, qr_text=f"/verify/{rc.qr_token}")
