from django.urls import path

from . import views as v

urlpatterns = [
    path("auth/register", v.RegisterView.as_view()),
    path("auth/login", v.LoginView.as_view()),
    path("auth/refresh", v.RefreshView.as_view()),
    path("auth/logout", v.LogoutView.as_view()),
    path("auth/change-password", v.ChangePasswordView.as_view()),
    path("auth/me", v.MeView.as_view()),
    path("auth/sessions", v.SessionsView.as_view()),
    path("auth/sessions/<uuid:pk>", v.SessionDetailView.as_view()),
    path("auth/password-reset-requests", v.PasswordResetRequestView.as_view()),
    path("home", v.HomeView.as_view()),
]
