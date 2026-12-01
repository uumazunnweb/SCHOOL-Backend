from core.audit import audit


def create_pending_staff_record(school, account, invitation):
    """An accepted teacher invitation creates a PENDING staff record for the school to complete."""
    from core.tenancy import school_context

    from .models import StaffRecord
    with school_context(school.pk):
        rec, created = StaffRecord.objects.get_or_create(school=school, account=account, defaults={
            "full_name": account.full_name, "state": "PENDING", "is_teacher": invitation.role_key in ("teacher", "class_teacher", "hod"),
            "phone": account.phone or "", "email": account.email or "", "position": invitation.role_key})
        if created:
            audit("staff.pending_created", school=school.pk, obj=rec)
    return rec
