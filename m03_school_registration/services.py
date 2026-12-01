from django.db import transaction
from django.utils import timezone

from core import numbers
from core.audit import audit
from core.errors import ApiError
from core.models import NumberFormat
from core.notify import notify
from core.tenancy import bypass_tenancy

from .models import SETUP_STEPS, ApplicationEvent, School, SchoolApplication, SetupState


def find_duplicate_hints(app):
    hints = []
    qs = SchoolApplication.objects.exclude(pk=app.pk).exclude(status="REJECTED")
    for field in ("school_name", "phone", "email", "registration_number"):
        val = getattr(app, field)
        if val:
            if qs.filter(**{f"{field}__iexact": val}).exists():
                hints.append({"field": field, "source": "application"})
            if School.objects.filter(**({"name__iexact": val} if field == "school_name" else {f"{field}__iexact": val})).exists():
                hints.append({"field": field, "source": "school"})
    return hints


def log(app, kind, actor=None, note=""):
    ApplicationEvent.objects.create(application=app, kind=kind, actor=actor, note=note)


def submit(app, user):
    if app.status not in ("DRAFT", "NEEDS_INFO"):
        raise ApiError("conflict", "Only draft or needs-info applications can be submitted.", 409)
    if not app.school_name:
        raise ApiError("validation_error", "School name is required.", fields={"school_name": ["Required."]})
    app.status, app.submitted_at = "PENDING", timezone.now()
    app.duplicate_hints = find_duplicate_hints(app)
    app.save()
    log(app, "submitted", user)
    audit("school_application.submitted", actor=user, scope="platform", obj=app)
    return app


def _unique_code(name):
    for cand in numbers.school_code_candidates(name):
        if not School.objects.filter(code=cand).exists():
            return cand


@transaction.atomic
def approve(app, owner, grant_role="school_admin"):
    if app.status not in ("PENDING", "NEEDS_INFO"):
        raise ApiError("conflict", "This application is not awaiting a decision.", 409)
    if grant_role not in ("principal", "school_admin"):
        raise ApiError("validation_error", "grant_role must be principal or school_admin.")
    from django.conf import settings

    from m02_memberships.models import Membership
    from m02_memberships.templates import seed_roles
    with bypass_tenancy():
        school = School.objects.create(
            school_number=numbers.school_number(settings.APP_PREFIX), code=_unique_code(app.school_name),
            name=app.school_name, school_type=app.school_type, level_types=app.level_types, address=app.address,
            state=app.state, lga=app.lga, phone=app.phone, email=app.email, registration_number=app.registration_number,
            logo=app.logo, status="PENDING_SETUP",
            settings={"language": "en", "currency": "NGN", "timezone": "Africa/Lagos"})
        roles = seed_roles(school)
        for key, (pattern, padding, yearly) in numbers.DEFAULT_FORMATS.items():
            NumberFormat.objects.get_or_create(school=school, key=key,
                                               defaults={"pattern": pattern, "padding": padding, "reset_yearly": yearly})
        mem = Membership.objects.create(account=app.applicant, school=school, added_via="school_approval")
        mem.roles.add(roles[grant_role])
        SetupState.objects.create(school=school, steps={s: {"status": "PENDING", "data": {}} for s in SETUP_STEPS},
                                  current_step=SETUP_STEPS[1])
        app.status, app.school, app.decided_by, app.decided_at = "APPROVED", school, owner, timezone.now()
        app.save()
        log(app, "approved", owner)
        audit("school.created", actor=owner, school=school, obj=school, after={"school_number": school.school_number,
              "code": school.code, "applicant": app.applicant.member_number, "role": grant_role})
        audit("school_application.approved", actor=owner, scope="platform", obj=app)
    notify(app.applicant, "school.approved", school=school, school_name=school.name, data={"school_id": str(school.pk)})
    return school


def reject(app, owner, reason):
    if app.status not in ("PENDING", "NEEDS_INFO"):
        raise ApiError("conflict", "This application is not awaiting a decision.", 409)
    if not reason:
        raise ApiError("validation_error", "A reason is required.", fields={"reason": ["Required."]})
    app.status, app.decision_reason, app.decided_by, app.decided_at = "REJECTED", reason, owner, timezone.now()
    app.save()
    log(app, "rejected", owner, reason)
    audit("school_application.rejected", actor=owner, scope="platform", obj=app, reason=reason)
    notify(app.applicant, "school.rejected", data={"application_id": str(app.pk), "reason": reason})


def request_info(app, owner, message):
    if app.status != "PENDING":
        raise ApiError("conflict", "Only pending applications can be sent back.", 409)
    app.status, app.info_request = "NEEDS_INFO", message
    app.save()
    log(app, "needs_info", owner, message)
    audit("school_application.needs_info", actor=owner, scope="platform", obj=app, reason=message)
    notify(app.applicant, "school.needs_info", data={"application_id": str(app.pk), "message": message})
