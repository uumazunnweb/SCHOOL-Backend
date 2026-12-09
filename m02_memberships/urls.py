from django.urls import path

from . import views as v

urlpatterns = [
    path("invitations/mine", v.MyInvitations.as_view()),
    path("invitations/claim", v.ClaimInvitation.as_view()),
    path("invitations/<uuid:pk>/<str:action>", v.RespondInvitation.as_view()),
]
school_urlpatterns = [
    path("me/permissions", v.MyPermissionsView.as_view()),
    path("invitations", v.InvitationListCreate.as_view()),
    path("invitations/<uuid:pk>/<str:action>", v.InvitationAction.as_view()),
    path("members", v.MemberList.as_view()),
    path("members/<uuid:pk>", v.MemberDetail.as_view()),
    path("members/<uuid:pk>/password-reset-requests", v.MemberResetRequest.as_view()),
    path("people", v.PeopleList.as_view()),
    path("people/<uuid:account_id>/assign-role", v.PersonAssignRole.as_view()),
    path("people/<uuid:account_id>/revoke", v.PersonRevoke.as_view()),
    path("roles", v.RoleList.as_view()),
    path("roles/<uuid:pk>", v.RoleDetail.as_view()),
]
