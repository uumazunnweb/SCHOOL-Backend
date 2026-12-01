import importlib

from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from .modules import MODULE_APPS


def collect():
    plain, school = [], []
    for app in MODULE_APPS:
        try:
            mod = importlib.import_module(f"{app}.urls")
        except ModuleNotFoundError as e:
            if e.name == f"{app}.urls":
                continue
            raise
        plain += list(getattr(mod, "urlpatterns", []))
        school += list(getattr(mod, "school_urlpatterns", []))
    return plain, school


_plain, _school = collect()


def healthz(request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("healthz", healthz),
    path("api/v1/schema", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs", SpectacularSwaggerView.as_view(url_name="schema")),
    path("api/v1/", include(_plain)),
    path("api/v1/s/<uuid:school_id>/", include(_school)),
]
