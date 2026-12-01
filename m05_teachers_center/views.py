from datetime import timedelta

from django.conf import settings
from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import audit
from core.errors import ApiError, forbidden, not_found
from core.notify import notify
from core.pagination import paginate_list
from m02_memberships.services import create_invitation
from m02_memberships.views import SchoolView

from . import services
from .models import (TeacherAccessLog, TeacherDocument, TeacherProfile, TeacherReport, TeacherShortlist, Vacancy,
                     VacancyApplication)

PUBLIC_FIELDS = ["id", "member_number", "name", "photo", "headline", "bio", "subjects", "levels", "qualifications",
                 "years_experience", "languages", "state", "lga", "willing_to_relocate", "availability", "verified", "listing"]


class TeacherCard(serializers.ModelSerializer):
    """No contact data and no CV link, ever."""
    member_number = serializers.CharField(source="account.member_number")
    name = serializers.CharField(source="account.full_name")

    class Meta:
        model = TeacherProfile
        fields = PUBLIC_FIELDS
        read_only_fields = fields


class OwnProfileSerializer(serializers.ModelSerializer):
    member_number = serializers.CharField(source="account.member_number", read_only=True)
    has_cv = serializers.SerializerMethodField()

    class Meta:
        model = TeacherProfile
        fields = ["id", "member_number", "photo", "headline", "bio", "subjects", "levels", "qualifications",
                  "years_experience", "languages", "state", "lga", "willing_to_relocate", "availability", "listing",
                  "contact_mode", "verified", "has_cv"]
        read_only_fields = ["id", "verified"]

    def get_has_cv(self, o):
        return bool(o.cv)


def _check_upload(f, kinds=("application/pdf", "image/jpeg", "image/png"), mb=8):
    if f.size > mb * 1024 * 1024:
        raise ApiError("validation_error", f"File too large (max {mb}MB).", fields={"file": ["Too large."]})
    if f.content_type not in kinds:
        raise ApiError("validation_error", "Unsupported file type.", fields={"file": ["Unsupported."]})
    # virus-scan hook: plug a scanner here (e.g. ClamAV) before saving
    return f


class MyTeacherProfile(APIView):
    def get(self, request):
        p = TeacherProfile.objects.filter(account=request.user).first()
        if not p:
            raise not_found("No teacher profile yet.")
        return Response(OwnProfileSerializer(p).data)

    def put(self, request):
        p = TeacherProfile.objects.filter(account=request.user).first()
        s = OwnProfileSerializer(p, data=request.data, partial=bool(p))
        s.is_valid(raise_exception=True)
        p = s.save(account=request.user) if not p else s.save()
        audit("teacher_profile.saved", actor=request.user, scope="platform", obj=p)
        return Response(OwnProfileSerializer(p).data, status=200)

    patch = put


class MyCV(APIView):
    def post(self, request):
        p = TeacherProfile.objects.filter(account=request.user).first()
        f = request.FILES.get("file")
        if not p or not f:
            raise ApiError("validation_error", "Create a profile and attach a file.")
        p.cv = _check_upload(f, ("application/pdf",), 5)
        p.save(update_fields=["cv", "updated_at"])
        return Response({"ok": True}, status=201)


class MyTeacherDocs(APIView):
    def post(self, request):
        p = TeacherProfile.objects.filter(account=request.user).first()
        f = request.FILES.get("file")
        if not p or not f:
            raise ApiError("validation_error", "Create a profile and attach a file.")
        d = TeacherDocument.objects.create(profile=p, title=request.data.get("title", f.name)[:150], file=_check_upload(f))
        return Response({"id": str(d.pk)}, status=201)


class AccessLog(APIView):
    def get(self, request):
        p = TeacherProfile.objects.filter(account=request.user).first()
        qs = TeacherAccessLog.objects.filter(profile=p).select_related("school") if p else []
        data = lambda page: [{"school": a.school.name, "kind": a.kind, "at": a.created_at} for a in page]
        from core.pagination import StandardPagination
        pg = StandardPagination()
        return pg.get_paginated_response(data(pg.paginate_queryset(qs, request)))


class ReportTeacher(APIView):
    def post(self, request, pk):
        p = TeacherProfile.objects.filter(pk=pk).first()
        if not p or not request.data.get("reason"):
            raise ApiError("validation_error", "reason is required.")
        TeacherReport.objects.create(profile=p, reporter=request.user, reason=request.data["reason"])
        return Response(status=201)


# ---- school side -------------------------------------------------------
def listed():
    return TeacherProfile.objects.filter(listing="available", hidden_by_owner=False).select_related("account")


class TeachersList(SchoolView):
    perm = {"GET": "teachers_center.teacher.view"}

    def get(self, request, school_id):
        qs, p = listed(), request.query_params
        if p.get("q"):
            qs = qs.filter(Q(account__full_name__icontains=p["q"]) | Q(headline__icontains=p["q"]))
        if p.get("subject"):
            qs = qs.filter(subjects__icontains=p["subject"])
        if p.get("level"):
            qs = qs.filter(levels__icontains=p["level"])
        if p.get("state"):
            qs = qs.filter(state__iexact=p["state"])
        if p.get("lga"):
            qs = qs.filter(lga__iexact=p["lga"])
        if p.get("verified") == "true":
            qs = qs.filter(verified=True)
        if p.get("experience_min"):
            qs = qs.filter(years_experience__gte=int(p["experience_min"]))
        return paginate_list(request, qs.order_by("-verified", "-updated_at"), TeacherCard)


def _profile(member_id):
    p = listed().filter(Q(account__id=member_id) | Q(pk=member_id)).first()
    if not p:
        raise not_found()
    return p


class TeacherDetail(SchoolView):
    perm = {"GET": "teachers_center.teacher.view"}

    def get(self, request, school_id, member_id):
        return Response(TeacherCard(_profile(member_id)).data)


class Shortlist(SchoolView):
    perm = {"GET": "teachers_center.teacher.view", "POST": "teachers_center.teacher.update", "DELETE": "teachers_center.teacher.update"}

    def get(self, request, school_id, member_id=None):
        qs = TeacherShortlist.objects.filter(school=request.school).select_related("profile__account")
        return Response({"results": [{**TeacherCard(s.profile).data, "note": s.note} for s in qs]})

    def post(self, request, school_id, member_id):
        p = _profile(member_id)
        TeacherShortlist.objects.get_or_create(school=request.school, profile=p,
                                               defaults={"added_by": request.user, "note": request.data.get("note", "")})
        return Response(status=201)

    def delete(self, request, school_id, member_id):
        TeacherShortlist.objects.filter(school=request.school, profile__account_id=member_id).delete()
        return Response(status=204)


class RevealContact(SchoolView):
    perm = {"POST": "teachers_center.teacher.assign"}
    throttle_scope = "sensitive"

    def post(self, request, school_id, member_id):
        p = _profile(member_id)
        if p.contact_mode != "on_request":
            raise forbidden("This teacher accepts invitations only.")
        today = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
        used = TeacherAccessLog.objects.filter(school=request.school, kind="reveal_contact", created_at__gte=today).count()
        quota = request.school.settings.get("teacher_reveal_quota", settings.TEACHER_REVEAL_DAILY_QUOTA)
        if used >= quota:
            raise ApiError("rate_limited", "Daily contact-reveal quota reached.", 429)
        TeacherAccessLog.objects.create(profile=p, school=request.school, actor=request.user, kind="reveal_contact")
        audit("teacher.contact_revealed", actor=request.user, school=request.school, resource_type="TeacherProfile", resource_id=p.pk)
        audit("teacher.contact_revealed_by_school", actor=request.user, scope="platform", obj=p,
              after={"school": request.school.name})
        notify(p.account, "contact.revealed", school=request.school)
        return Response({"phone": p.account.phone, "email": p.account.email})


class OpenCV(SchoolView):
    perm = {"GET": "teachers_center.teacher.assign"}
    throttle_scope = "sensitive"

    def get(self, request, school_id, member_id):
        p = _profile(member_id)
        if not p.cv:
            raise not_found("No CV uploaded.")
        TeacherAccessLog.objects.create(profile=p, school=request.school, actor=request.user, kind="cv_open")
        audit("teacher.cv_opened", actor=request.user, school=request.school, resource_type="TeacherProfile", resource_id=p.pk)
        notify(p.account, "cv.opened", school=request.school)
        return Response({"url": p.cv.url, "expires_in": 600})  # S3 storage returns a signed, short-lived URL


class InviteTeacher(SchoolView):
    perm = {"POST": "members.invitation.create"}

    def post(self, request, school_id, member_id):
        p = _profile(member_id)
        inv, code, link = create_invitation(school=request.school, by=request.user, role_key=request.data.get("role", "teacher"),
                                            message=request.data.get("message", ""), target_account=p.account,
                                            source="teachers_center", department=request.data.get("department", ""))
        return Response({"invitation_id": str(inv.pk)}, status=201)


# ---- vacancies -----------------------------------------------------------
class VacancySer(serializers.ModelSerializer):
    school_name = serializers.CharField(source="school.name", read_only=True)

    class Meta:
        model = Vacancy
        fields = ["id", "school", "school_name", "title", "subjects", "level", "positions_count", "location", "state", "lga",
                  "employment_type", "qualifications", "description", "salary_kobo", "salary_negotiable", "closing_date",
                  "status", "created_at"]
        read_only_fields = ["id", "school", "school_name", "status", "created_at"]


class PublicVacancies(APIView):
    def get(self, request):
        qs, p = Vacancy.objects.filter(status="OPEN", hidden_by_owner=False).select_related("school"), request.query_params
        qs = qs.exclude(closing_date__lt=timezone.now().date())
        if p.get("q"):
            qs = qs.filter(Q(title__icontains=p["q"]) | Q(description__icontains=p["q"]))
        if p.get("subject"):
            qs = qs.filter(subjects__icontains=p["subject"])
        if p.get("state"):
            qs = qs.filter(state__iexact=p["state"])
        if p.get("employment_type"):
            qs = qs.filter(employment_type=p["employment_type"])
        return paginate_list(request, qs.order_by("-created_at"), VacancySer)


class VacancyApply(APIView):
    def post(self, request, pk):
        v = Vacancy.objects.filter(pk=pk, status="OPEN", hidden_by_owner=False).first()
        p = TeacherProfile.objects.filter(account=request.user).first()
        if not v:
            raise not_found()
        if not p:
            raise ApiError("validation_error", "Create a teacher profile before applying.")
        app, created = VacancyApplication.objects.get_or_create(vacancy=v, profile=p, defaults={"note": request.data.get("note", "")})
        if not created:
            raise ApiError("conflict", "You have already applied.", 409)
        TeacherAccessLog.objects.create(profile=p, school=v.school, actor=request.user, kind="vacancy_application")
        audit("vacancy.applied", actor=request.user, school=v.school, resource_type="Vacancy", resource_id=v.pk)
        return Response({"id": str(app.pk), "status": app.status}, status=201)


class VacancyWithdraw(APIView):
    def post(self, request, pk):
        app = VacancyApplication.objects.filter(vacancy_id=pk, profile__account=request.user).first()
        if not app or app.status in ("ACCEPTED", "REJECTED"):
            raise not_found()
        app.status = "WITHDRAWN"
        app.save(update_fields=["status", "updated_at"])
        return Response({"status": app.status})


class SchoolVacancies(SchoolView):
    perm = {"GET": "vacancies.vacancy.view", "POST": "vacancies.vacancy.create"}

    def get(self, request, school_id):
        return paginate_list(request, Vacancy.objects.filter(school=request.school).order_by("-created_at"), VacancySer)

    def post(self, request, school_id):
        s = VacancySer(data=request.data)
        s.is_valid(raise_exception=True)
        v = s.save(school=request.school, created_by=request.user)
        audit("vacancy.created", actor=request.user, school=request.school, obj=v)
        return Response(VacancySer(v).data, status=201)


class SchoolVacancyDetail(SchoolView):
    perm = {"GET": "vacancies.vacancy.view", "PATCH": "vacancies.vacancy.update", "POST": "vacancies.vacancy.update"}

    def _v(self, request, pk):
        v = Vacancy.objects.filter(pk=pk, school=request.school).first()
        if not v:
            raise not_found()
        return v

    def get(self, request, school_id, pk):
        return Response(VacancySer(self._v(request, pk)).data)

    def patch(self, request, school_id, pk):
        v = self._v(request, pk)
        s = VacancySer(v, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
        return Response(s.data)

    def post(self, request, school_id, pk):  # status actions: publish | close | fill
        v, act = self._v(request, pk), request.data.get("action")
        if act == "publish" and v.status == "DRAFT":
            v.status = "PENDING_REVIEW" if settings.VACANCY_REQUIRES_APPROVAL else "OPEN"
        elif act == "close" and v.status in ("OPEN", "PENDING_REVIEW", "DRAFT"):
            v.status = "CLOSED"
        elif act == "fill" and v.status == "OPEN":
            v.status = "FILLED"
        else:
            raise ApiError("conflict", "Action not allowed in this status.", 409)
        v.save()
        audit(f"vacancy.{act}", actor=request.user, school=request.school, obj=v)
        return Response(VacancySer(v).data)


class Applicants(SchoolView):
    perm = {"GET": "vacancies.vacancy.view"}

    def get(self, request, school_id, pk):
        v = Vacancy.objects.filter(pk=pk, school=request.school).first()
        if not v:
            raise not_found()
        apps = v.applications.select_related("profile__account")
        data = lambda page: [{"id": str(a.pk), "status": a.status, "note": a.note, "applied_at": a.created_at,
                              "teacher": TeacherCard(a.profile).data} for a in page]
        from core.pagination import StandardPagination
        pg = StandardPagination()
        return pg.get_paginated_response(data(pg.paginate_queryset(apps, request)))


class ApplicantAction(SchoolView):
    perm = {"POST": "vacancies.vacancy.assign"}
    FLOW = {"shortlist": ("APPLIED", "SHORTLISTED"), "reject": (None, "REJECTED"), "invite": ("SHORTLISTED", "INVITED")}

    def post(self, request, school_id, pk, app_id, action):
        app = VacancyApplication.objects.filter(pk=app_id, vacancy_id=pk, vacancy__school=request.school).select_related("profile__account", "vacancy").first()
        if not app or action not in self.FLOW:
            raise not_found()
        frm, to = self.FLOW[action]
        if frm and app.status != frm and not (action == "invite" and app.status == "APPLIED"):
            raise ApiError("conflict", f"Cannot {action} from {app.status}.", 409)
        if action == "invite":
            create_invitation(school=request.school, by=request.user, role_key=request.data.get("role", "teacher"),
                              target_account=app.profile.account, source="vacancy", vacancy_id=app.vacancy_id,
                              message=request.data.get("message", ""))
        app.status = to
        app.save(update_fields=["status", "updated_at"])
        audit(f"vacancy_application.{action}", actor=request.user, school=request.school, obj=app)
        notify(app.profile.account, "invitation.received" if action == "invite" else "vacancy.status",
               school=request.school, school_name=request.school.name, role="teacher",
               title=f"Your application for {app.vacancy.title}: {to}", data={"vacancy_id": str(pk)})
        return Response({"status": app.status})


class Suggestions(SchoolView):
    """Suggestion only. AI/ranking never selects or rejects anyone."""
    perm = {"GET": "vacancies.vacancy.view"}

    def get(self, request, school_id, pk):
        v = Vacancy.objects.filter(pk=pk, school=request.school).first()
        if not v:
            raise not_found()
        ranked = sorted(((services.suggestion_score(p, v), p) for p in listed()), key=lambda t: -t[0])
        return Response({"note": "Suggestions only. A person makes the decision.",
                         "results": [{"score": s, **TeacherCard(p).data} for s, p in ranked[:20] if s > 0]})
