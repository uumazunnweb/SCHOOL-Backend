from django.urls import path
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import audit
from core.errors import ApiError
from core.tenancy import school_context
from m03_school_registration.models import School

from .models import AdmissionApplication


class PublicApplySer(serializers.ModelSerializer):
    class Meta:
        model = AdmissionApplication
        fields = ["first_name", "last_name", "other_names", "dob", "gender", "class_applied", "session", "parent_name", "parent_phone", "parent_email", "address", "previous_school"]


class PublicApply(APIView):
    """ASSUMPTION: public application form per school, rate-limited, no login. Duplicate check runs on submit."""
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "public"

    def post(self, request, code):
        school = School.objects.filter(code=code.upper(), status="ACTIVE").first()
        if not school:
            raise ApiError("not_found", "School not found.", 404)
        with school_context(school.pk):
            s = PublicApplySer(data=request.data)
            s.is_valid(raise_exception=True)
            app = s.save(school=school, source="public_form")
            hints = []
            from m08_students.models import Student
            for st in Student.objects.filter(first_name__iexact=app.first_name, last_name__iexact=app.last_name)[:5]:
                hints.append({"student_id": st.student_id, "match": "name"})
            app.duplicate_hints = hints
            app.save(update_fields=["duplicate_hints"])
            audit("admission.applied", school=school.pk, obj=app, after={"source": "public_form"})
        return Response({"application_no": app.application_no, "message": "Application received."}, status=201)


class PublicSchoolInfo(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, code):
        school = School.objects.filter(code=code.upper(), status="ACTIVE").first()
        if not school:
            raise ApiError("not_found", "School not found.", 404)
        return Response({"name": school.name, "code": school.code, "logo": school.logo.url if school.logo else None})


urlpatterns = [path("public/schools/<str:code>", PublicSchoolInfo.as_view()), path("public/schools/<str:code>/apply", PublicApply.as_view())]
school_urlpatterns = []
