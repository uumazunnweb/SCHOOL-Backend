from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import audit
from core.errors import ApiError, not_found
from core.pagination import paginate_list

from . import services
from .models import SETUP_STEPS, ApplicationDocument, SchoolApplication, SetupState

EDITABLE = ["school_name", "school_type", "level_types", "address", "state", "lga", "phone", "email",
            "registration_number", "logo", "applicant_position", "notes"]


class ApplicationSerializer(serializers.ModelSerializer):
    documents = serializers.SerializerMethodField()

    class Meta:
        model = SchoolApplication
        fields = ["id", *EDITABLE, "status", "decision_reason", "info_request", "info_response", "previous", "school",
                  "duplicate_hints", "submitted_at", "created_at", "documents"]
        read_only_fields = ["id", "status", "decision_reason", "info_request", "info_response", "school",
                            "duplicate_hints", "submitted_at", "created_at", "previous"]

    def get_documents(self, obj):
        return [{"id": str(d.pk), "title": d.title, "file": d.file.url if d.file else None} for d in obj.documents.all()]

    # The web frontend uses the short names (name, type, ...). Accept them on input and also return them.
    def to_internal_value(self, data):
        if hasattr(data, "copy"):
            data = data.copy()
        if "name" in data and "school_name" not in data:
            data["school_name"] = data["name"]
        if "type" in data and "school_type" not in data:
            data["school_type"] = data["type"]
        return super().to_internal_value(data)

    def to_representation(self, obj):
        out = super().to_representation(obj)
        out["name"] = obj.school_name
        out["type"] = obj.school_type
        out["review_message"] = obj.info_request
        out["rejection_reason"] = obj.decision_reason if obj.status == "REJECTED" else ""
        out["possible_duplicates"] = obj.duplicate_hints
        a = getattr(obj, "applicant", None)
        if a is not None:
            out["applicant_name"] = getattr(a, "full_name", "")
            out["applicant_member_number"] = getattr(a, "member_number", "")
        return out


def own_app(request, pk):
    app = SchoolApplication.objects.filter(pk=pk, applicant=request.user).first()
    if not app:
        raise not_found()
    return app


class ApplicationListCreate(APIView):
    def post(self, request):
        s = ApplicationSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        app = s.save(applicant=request.user, previous_id=request.data.get("previous") or None)
        services.log(app, "created", request.user)
        if request.data.get("submit"):
            services.submit(app, request.user)
        return Response(ApplicationSerializer(app).data, status=201)


class MyApplications(APIView):
    def get(self, request):
        return paginate_list(request, SchoolApplication.objects.filter(applicant=request.user), ApplicationSerializer)


class ApplicationDetail(APIView):
    def get(self, request, pk):
        return Response(ApplicationSerializer(own_app(request, pk)).data)

    def patch(self, request, pk):
        app = own_app(request, pk)
        if app.status not in ("DRAFT", "NEEDS_INFO"):
            raise ApiError("conflict", "This application can no longer be edited.", 409)
        s = ApplicationSerializer(app, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        s.save()
        return Response(s.data)


class ApplicationSubmit(APIView):
    def post(self, request, pk):
        return Response(ApplicationSerializer(services.submit(own_app(request, pk), request.user)).data)


class ApplicationRespond(APIView):
    def post(self, request, pk):
        app = own_app(request, pk)
        if app.status != "NEEDS_INFO":
            raise ApiError("conflict", "Nothing was requested.", 409)
        app.info_response = request.data.get("message", "")
        app.save(update_fields=["info_response", "updated_at"])
        services.submit(app, request.user)
        services.log(app, "responded", request.user, app.info_response)
        return Response(ApplicationSerializer(app).data)


class ApplicationDocumentUpload(APIView):
    def post(self, request, pk):
        app = own_app(request, pk)
        f = request.FILES.get("file")
        if not f:
            raise ApiError("validation_error", "file is required.", fields={"file": ["Required."]})
        if f.size > 10 * 1024 * 1024:
            raise ApiError("validation_error", "File too large (max 10MB).", fields={"file": ["Too large."]})
        if f.content_type not in ("application/pdf", "image/jpeg", "image/png"):
            raise ApiError("validation_error", "Only PDF, JPG or PNG.", fields={"file": ["Unsupported type."]})
        d = ApplicationDocument.objects.create(application=app, title=request.data.get("title", f.name)[:150], file=f,
                                               uploaded_by=request.user)
        return Response({"id": str(d.pk)}, status=201)


# ---- setup wizard (school scoped) ------------------------------------
from m02_memberships.views import SchoolView  # noqa: E402


class SetupView(SchoolView):
    perm = {"GET": "foundation.setup.view", "PUT": "foundation.setup.update"}
    allow_inactive_school = True

    def _state(self, request):
        return SetupState.objects.get(school=request.school)

    def get(self, request, school_id):
        st = self._state(request)
        return Response({"steps": st.steps, "order": SETUP_STEPS, "current_step": st.current_step,
                         "activated_at": st.activated_at, "school_status": request.school.status})

    def put(self, request, school_id):
        st = self._state(request)
        step = request.data.get("step")
        if step not in SETUP_STEPS or step == "activate":
            raise ApiError("validation_error", "Unknown step.", fields={"step": ["Unknown step."]})
        st.steps[step] = {"status": request.data.get("status", "DONE"), "data": request.data.get("data", {})}
        nxt = next((s for s in SETUP_STEPS if st.steps.get(s, {}).get("status") == "PENDING"), "review")
        st.current_step = nxt
        st.save()
        audit("setup.step_saved", actor=request.user, school=request.school, resource_type="SetupState",
              resource_id=st.pk, after={"step": step})
        return Response({"steps": st.steps, "current_step": st.current_step})


class SetupActivate(SchoolView):
    perm = {"POST": "foundation.setup.approve"}
    allow_inactive_school = True

    def post(self, request, school_id):
        st = SetupState.objects.get(school=request.school)
        required = ["school_profile", "academic_sessions", "classes_sections"]
        missing = [s for s in required if st.steps.get(s, {}).get("status") not in ("DONE",)]
        if missing and not request.data.get("force"):
            raise ApiError("validation_error", "Complete the required setup steps first.", fields={"steps": missing})
        sch = request.school
        sch.status = "ACTIVE"
        sch.save(update_fields=["status", "updated_at"])
        st.steps["activate"] = {"status": "DONE", "data": {}}
        st.activated_at, st.current_step = timezone.now(), "activate"
        st.save()
        audit("school.activated", actor=request.user, school=sch, obj=sch)
        return Response({"school_status": "ACTIVE"})
