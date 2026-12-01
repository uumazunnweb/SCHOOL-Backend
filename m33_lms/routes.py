from decimal import Decimal as D

from django.urls import path
from django.utils import timezone
from rest_framework.response import Response

from core.errors import ApiError, not_found
from m02_memberships.views import SchoolView

from .models import Course, CourseEnrolment, Quiz, QuizAttempt, QuizQuestion


class AutoEnrol(SchoolView):
    """Automatic enrolment by class (+subject) or manual list."""
    perm = {"POST": "lms.course_enrolment.create"}

    def post(self, request, school_id, pk):
        from m08_students.models import Student
        c = Course.objects.filter(pk=pk, state="PUBLISHED").first()
        if not c:
            raise not_found()
        qs = Student.objects.filter(pk__in=request.data["students"]) if request.data.get("students") else Student.objects.filter(current_class_id=c.school_class_id, lifecycle="ENROLLED")
        n = 0
        for s in qs:
            _, new = CourseEnrolment.objects.get_or_create(school=request.school, course=c, student=s, defaults={"created_by": request.user})
            n += new
        return Response({"enrolled": n})


class SubmitQuiz(SchoolView):
    """Auto-marking. The score feeds the Assessment engine -> Result engine (no separate LMS score)."""
    perm = {"POST": "lms.quiz_attempt.create"}

    def post(self, request, school_id, pk):
        from m08_students.models import Student
        quiz = Quiz.objects.filter(pk=pk, state="PUBLISHED").first()
        if not quiz:
            raise not_found()
        stu = Student.objects.filter(pk=request.data.get("student")).first() or Student.objects.filter(account=request.user).first()
        if not stu:
            raise ApiError("validation_error", "Student not found.")
        answers = request.data.get("answers", {})
        score, total = D(0), D(0)
        for q in QuizQuestion.objects.filter(quiz=quiz):
            total += q.points
            given = answers.get(str(q.pk))
            if q.kind in ("MCQ", "TRUE_FALSE") and given is not None and given == q.answer.get("value", q.answer):
                score += q.points
            elif q.kind == "SHORT" and given and str(given).strip().lower() == str(q.answer.get("value", "")).strip().lower():
                score += q.points
        scaled = (score / total * quiz.max_score) if total else D(0)
        att = QuizAttempt.objects.create(school=request.school, quiz=quiz, student=stu, answers=answers, score=scaled, state="MARKED", started_at=timezone.now(), submitted_at=timezone.now(), created_by=request.user)
        if quiz.assessment_id:
            from m18_assessment.models import ScoreEntry
            ScoreEntry.objects.update_or_create(school=request.school, assessment=quiz.assessment, student=stu, defaults={"raw": round(scaled, 2), "score_status": "OK", "method": "LMS", "entered_by": request.user})
        return Response({"attempt": str(att.pk), "score": str(round(scaled, 2)), "out_of": str(quiz.max_score)}, status=201)


class FallingBehind(SchoolView):
    """Facts only: progress below the class median. Not a judgment."""
    perm = {"GET": "lms.course_enrolment.view"}

    def get(self, request, school_id, pk):
        enr = list(CourseEnrolment.objects.filter(course_id=pk, state="ACTIVE").select_related("student"))
        if not enr:
            return Response({"students": []})
        vals = sorted(float(e.progress) for e in enr)
        median = vals[len(vals) // 2]
        return Response({"class_median_progress": median, "below_median": [{"student": f"{e.student.first_name} {e.student.last_name}", "progress": float(e.progress)} for e in enr if float(e.progress) < median * 0.7]})


school_urlpatterns = [path("lms/courses/<uuid:pk>/auto-enrol", AutoEnrol.as_view()), path("lms/quizzes/<uuid:pk>/submit", SubmitQuiz.as_view()), path("lms/courses/<uuid:pk>/falling-behind", FallingBehind.as_view())]
urlpatterns = []
