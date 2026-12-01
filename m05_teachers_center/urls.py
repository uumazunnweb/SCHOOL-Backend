from django.urls import path

from . import views as v

urlpatterns = [
    path("teacher-profile", v.MyTeacherProfile.as_view()),
    path("teacher-profile/cv", v.MyCV.as_view()),
    path("teacher-profile/documents", v.MyTeacherDocs.as_view()),
    path("teacher-profile/access-log", v.AccessLog.as_view()),
    path("teachers/<uuid:pk>/report", v.ReportTeacher.as_view()),
    path("vacancies", v.PublicVacancies.as_view()),
    path("vacancies/<uuid:pk>/apply", v.VacancyApply.as_view()),
    path("vacancies/<uuid:pk>/withdraw", v.VacancyWithdraw.as_view()),
]
school_urlpatterns = [
    path("teachers", v.TeachersList.as_view()),
    path("teachers/shortlist", v.Shortlist.as_view()),
    path("teachers/<uuid:member_id>", v.TeacherDetail.as_view()),
    path("teachers/<uuid:member_id>/shortlist", v.Shortlist.as_view()),
    path("teachers/<uuid:member_id>/reveal-contact", v.RevealContact.as_view()),
    path("teachers/<uuid:member_id>/cv", v.OpenCV.as_view()),
    path("teachers/<uuid:member_id>/invite", v.InviteTeacher.as_view()),
    path("vacancies", v.SchoolVacancies.as_view()),
    path("vacancies/<uuid:pk>", v.SchoolVacancyDetail.as_view()),
    path("vacancies/<uuid:pk>/applicants", v.Applicants.as_view()),
    path("vacancies/<uuid:pk>/applicants/<uuid:app_id>/<str:action>", v.ApplicantAction.as_view()),
    path("vacancies/<uuid:pk>/suggestions", v.Suggestions.as_view()),
]
