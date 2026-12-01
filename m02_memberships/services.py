import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from core.audit import audit
from core.errors import ApiError, forbidden
from core.notify import notify
from core.tenancy import bypass_tenancy

from .models import Invitation, Membership, Role
from .templates import INVITABLE_ROLES


def membership_summaries(account):
    with bypass_tenancy():
        out = []
        for m in Membership.objects.filter(account=account).select_related("school").prefetch_related("roles"):
            roles = list(m.roles.all())
            out.append({"school_id": str(m.school_id), "school_name": m.school.name, "school_code": m.school.code,
                        "school_status": m.school.status, "status": m.status,
                        "role": roles[0].key if roles else None, "roles": [r.key for r in roles],
                        "view_keys": [r.key for r in roles]})
        return out


def hash_code(code):
    return hashlib.sha256(code.encode()).hexdigest()


@transaction.atomic
def create_invitation(*, school, by, role_key, message="", contact="", class_ids=None, subject_ids=None, department="",
                      expires_at=None, target_account=None, source="direct", vacancy_id=None):
    if role_key not in INVITABLE_ROLES:
        raise ApiError("validation_error", "This role cannot be given by invitation. Parents use Family Linking.",
                       fields={"role": ["Not invitable."]})
    with bypass_tenancy():
        if not Role.all_tenants.filter(school=school, key=role_key).exists():
            raise ApiError("validation_error", "Unknown role for this school.", fields={"role": ["Unknown."]})
    code = secrets.token_urlsafe(9)
    inv = Invitation.objects.create(
        school=school, role_key=role_key, code_hash=hash_code(code), code_hint=code[:3], contact=contact, message=message,
        class_ids=class_ids or [], subject_ids=subject_ids or [], department=department, source=source,
        vacancy_id=vacancy_id, target_account=target_account, created_by=by,
        expires_at=expires_at or timezone.now() + timedelta(days=14))
    audit("invitation.created", actor=by, school=school, obj=inv, after={"role": role_key, "source": source})
    if target_account:
        notify(target_account, "invitation.received", school=school, school_name=school.name, role=role_key,
               data={"invitation_id": str(inv.pk)})
    link = f"{settings.FRONTEND_URL}/accept?code={code}"
    return inv, code, link


def claim_code(account, code):
    inv = Invitation.objects.filter(code_hash=hash_code(code.strip()), status="PENDING").first()
    if not inv or inv.expires_at < timezone.now():
        raise ApiError("not_found", "This invitation code is invalid or expired.", 404)
    if inv.target_account_id and inv.target_account_id != account.pk:
        raise ApiError("not_found", "This invitation code is invalid or expired.", 404)
    inv.claimed_by = account
    inv.save(update_fields=["claimed_by", "updated_at"])
    return inv


@transaction.atomic
def accept_invitation(account, inv):
    if inv.status != "PENDING" or inv.expires_at < timezone.now():
        raise ApiError("conflict", "This invitation is no longer valid.", 409)
    if inv.target_account_id != account.pk and inv.claimed_by_id != account.pk:
        raise forbidden("This invitation is not yours.")
    with bypass_tenancy():
        role = Role.all_tenants.get(school=inv.school, key=inv.role_key)
        mem, created = Membership.objects.get_or_create(account=account, school=inv.school,
                                                        defaults={"added_via": inv.source})
        if not created and mem.status == "ARCHIVED":
            mem.status, mem.ended_at = "ACTIVE", None
            mem.save(update_fields=["status", "ended_at", "updated_at"])
        elif not created and mem.status == "SUSPENDED":
            raise ApiError("membership_suspended", "Your access to this school is suspended.", 403)
        mem.roles.add(role)
        inv.status, inv.responded_at, inv.claimed_by = "ACCEPTED", timezone.now(), account
        inv.save(update_fields=["status", "responded_at", "claimed_by", "updated_at"])
        audit("invitation.accepted", actor=account, school=inv.school, obj=inv, after={"role": inv.role_key})
        audit("membership.joined", actor=account, scope="platform", resource_type="Membership", resource_id=mem.pk,
              after={"school": inv.school.name, "role": inv.role_key})
        if inv.role_key in ("teacher", "class_teacher", "hod"):
            try:
                from m10_staff.services import create_pending_staff_record
                create_pending_staff_record(inv.school, account, inv)
            except Exception:
                pass
        if inv.vacancy_id:
            try:
                from m05_teachers_center.services import on_invitation_accepted
                on_invitation_accepted(inv, account)
            except Exception:
                pass
    if inv.created_by:
        notify(inv.created_by, "invitation.accepted", school=inv.school, name=account.full_name)
    return mem


def decline_invitation(account, inv):
    if inv.status != "PENDING":
        raise ApiError("conflict", "This invitation is no longer valid.", 409)
    if inv.target_account_id != account.pk and inv.claimed_by_id != account.pk:
        raise forbidden()
    inv.status, inv.responded_at = "DECLINED", timezone.now()
    inv.save(update_fields=["status", "responded_at", "updated_at"])
    audit("invitation.declined", actor=account, school=inv.school, obj=inv)
    if inv.created_by:
        notify(inv.created_by, "invitation.declined", school=inv.school, name=account.full_name)
