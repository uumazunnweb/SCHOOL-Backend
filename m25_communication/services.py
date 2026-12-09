from core.notify import notify


def resolve_audience(school, aud):
    """audience: {"all": true} | {"classes": [...]} | {"parents_of_classes": [...]} | {"roles": [...]} | {"students": [...]} | {"campus": id}
    Returns a set of Account objects. Always limited to this school."""
    from core.tenancy import bypass_tenancy
    from m02_memberships.models import Membership
    from m08_students.models import Student
    from m09_family.models import StudentGuardian
    aud = aud or {}
    accounts = {}
    with bypass_tenancy():
        mems = Membership.objects.filter(school=school, status__in=["ACTIVE", "RESTRICTED"]).select_related("account").prefetch_related("roles")
        if aud.get("all"):
            return {m.account_id: m.account for m in mems}
        if aud.get("roles"):
            for m in mems.filter(roles__key__in=aud["roles"]).distinct():
                accounts[m.account_id] = m.account
    student_qs = Student.objects.filter(lifecycle="ENROLLED")
    cls = aud.get("classes") or aud.get("parents_of_classes")
    if cls:
        student_qs = student_qs.filter(current_class_id__in=cls)
    elif aud.get("students"):
        student_qs = student_qs.filter(pk__in=aud["students"])
    elif not aud.get("year_group") and not aud.get("house") and not aud.get("section"):
        return accounts
    if aud.get("house"):
        pass
    sids = list(student_qs.values_list("id", flat=True))
    for g in StudentGuardian.objects.filter(student_id__in=sids, state="LINKED").select_related("guardian_account"):
        if g.guardian_account and g.permissions.get("communication", True):
            accounts[g.guardian_account_id] = g.guardian_account
    if aud.get("include_students"):
        for s in Student.objects.filter(pk__in=sids, account__isnull=False).select_related("account"):
            accounts[s.account_id] = s.account
    return accounts


def deliver_announcement(a, user):
    from .models import AnnouncementReceipt
    people = resolve_audience(a.school, a.audience)
    prio = {"URGENT": "URGENT", "IMPORTANT": "IMPORTANT"}.get(a.priority, "INFO")
    for acc in people.values():
        AnnouncementReceipt.objects.get_or_create(school=a.school, announcement=a, account=acc, defaults={"delivered_at": __import__("django.utils.timezone", fromlist=["now"]).now(), "created_by": user})
        notify(acc, "announcement", school=a.school, title=a.title, body=a.body[:300], data={"announcement_id": str(a.pk), "requires_ack": a.requires_ack}, priority=prio)
    a.recipients_count = len(people)
    a.save(update_fields=["recipients_count"])
    return len(people)
