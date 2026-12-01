from django.db import transaction
from django.utils import timezone

from core.audit import audit
from core.registry import on_state


@on_state("admissions.admission_application", "APPROVED")
@transaction.atomic
def approved(app, request):
    """Approval -> Student profile + admission/student numbers + enrolment + pending guardian record. A person approved it."""
    from m08_students.models import Enrollment, Student, StudentTimelineEvent
    from m09_family.models import StudentGuardian
    if app.student_id:
        return
    s = Student.objects.create(school=app.school, first_name=app.first_name, last_name=app.last_name, other_names=app.other_names, dob=app.dob, gender=app.gender,
                               address=app.address, current_class=app.class_applied, lifecycle="ENROLLED", admitted_on=timezone.now().date(),
                               previous_school=app.previous_school, created_by=request.user)
    if app.class_applied_id:
        Enrollment.objects.create(school=app.school, student=s, session=app.session, school_class=app.class_applied, enrolled_on=timezone.now().date(), created_by=request.user)
    if app.parent_phone or app.parent_email:
        StudentGuardian.objects.create(school=app.school, student=s, relationship="GUARDIAN", family_member=app.parent_phone or app.parent_email, state="PENDING", created_by=request.user)
    StudentTimelineEvent.objects.create(school=app.school, student=s, kind="admitted", note=f"Admitted from {app.application_no}", occurred_at=timezone.now(), created_by=request.user)
    app.student, app.state = s, "ENROLLED"
    app.save(update_fields=["student", "state"])
    audit("admission.student_created", actor=request.user, school=app.school_id, obj=s, after={"application": app.application_no, "admission_no": s.admission_no})
