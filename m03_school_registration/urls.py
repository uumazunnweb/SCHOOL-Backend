from django.urls import path

from . import views as v

# DARUSSAHABA is a single-school installation: the "register my school" application flow has been removed.
urlpatterns = [
    path("public/school", v.PublicSchool.as_view()),
]
school_urlpatterns = [
    path("setup", v.SetupView.as_view()),
    path("setup/activate", v.SetupActivate.as_view()),
]
