from django.urls import path

from . import views as v

urlpatterns = [
    path("school-applications", v.ApplicationListCreate.as_view()),
    path("school-applications/mine", v.MyApplications.as_view()),
    path("school-applications/<uuid:pk>", v.ApplicationDetail.as_view()),
    path("school-applications/<uuid:pk>/submit", v.ApplicationSubmit.as_view()),
    path("school-applications/<uuid:pk>/respond", v.ApplicationRespond.as_view()),
    path("school-applications/<uuid:pk>/documents", v.ApplicationDocumentUpload.as_view()),
]
school_urlpatterns = [
    path("setup", v.SetupView.as_view()),
    path("setup/activate", v.SetupActivate.as_view()),
]
