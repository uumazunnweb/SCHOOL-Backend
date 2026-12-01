from django.urls import path

from . import views as v

urlpatterns = [
    path("owner/overview", v.Overview.as_view()),
    path("owner/schools", v.Schools.as_view()),
    path("owner/schools/<uuid:pk>", v.SchoolDetail.as_view()),
    path("owner/schools/<uuid:pk>/audit", v.SchoolAudit.as_view()),
    path("owner/schools/<uuid:pk>/subscription", v.SchoolSubscriptionView.as_view()),
    path("owner/schools/<uuid:pk>/support-access", v.SupportAccessCreate.as_view()),
    path("owner/schools/<uuid:pk>/<str:action>", v.SchoolStatusAction.as_view()),
    path("owner/members", v.Members.as_view()),
    path("owner/members/<uuid:pk>", v.MemberDetail.as_view()),
    path("owner/members/<uuid:pk>/status", v.MemberStatus.as_view()),
    path("owner/members/<uuid:pk>/notes", v.MemberNotes.as_view()),
    path("owner/members/<uuid:pk>/merge", v.MemberMerge.as_view()),
    path("owner/merges/<uuid:merge_id>/reverse", v.MemberUnmerge.as_view()),
    path("owner/members/<uuid:pk>/reset-password", v.ExecuteReset.as_view()),
    path("owner/applications", v.Applications.as_view()),
    path("owner/applications/<uuid:pk>", v.ApplicationDetailOwner.as_view()),
    path("owner/applications/<uuid:pk>/<str:action>", v.ApplicationDecision.as_view()),
    path("owner/password-resets", v.PasswordResets.as_view()),
    path("owner/password-resets/<uuid:pk>/dismiss", v.DismissReset.as_view()),
    path("owner/plans", v.Plans.as_view()),
    path("owner/audit", v.PlatformAudit.as_view()),
    path("owner/health", v.SystemHealth.as_view()),
    path("owner/support-tickets", v.SupportTickets.as_view()),
    path("owner/announcements", v.Announcements.as_view()),
    path("owner/teachers", v.TeachersAdmin.as_view()),
    path("owner/teachers/<uuid:pk>/<str:action>", v.TeacherModerate.as_view()),
    path("owner/retention/run", v.RetentionRun.as_view()),
]
