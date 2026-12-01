import hashlib
import secrets

from django.conf import settings
from django.urls import path
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import audit
from core.errors import not_found
from m02_memberships.views import SchoolView

from .models import ApiKey, WebhookEndpoint


class ApiKeys(SchoolView):
    perm = {"GET": "integrations.api_key.view", "POST": "integrations.api_key.create", "DELETE": "integrations.api_key.update"}

    def get(self, request, school_id):
        return Response({"results": [{"id": str(k.pk), "name": k.name, "prefix": k.prefix, "scopes": k.scopes, "last_used_at": k.last_used_at, "revoked": bool(k.revoked_at)} for k in ApiKey.objects.all()]})

    def post(self, request, school_id):
        raw = "umz_" + secrets.token_urlsafe(32)
        k = ApiKey.objects.create(school=request.school, name=request.data.get("name", "key")[:120], prefix=raw[:12], key_hash=hashlib.sha256(raw.encode()).hexdigest(),
                                  scopes=request.data.get("scopes", []), created_by=request.user)
        audit("api_key.created", actor=request.user, school=request.school, obj=k)
        return Response({"id": str(k.pk), "key": raw, "warning": "Shown once."}, status=201)

    def delete(self, request, school_id):
        n = ApiKey.objects.filter(pk=request.query_params.get("id")).update(revoked_at=timezone.now())
        audit("api_key.revoked", actor=request.user, school=request.school, resource_type="ApiKey", resource_id=request.query_params.get("id"))
        return Response({"revoked": n})


class WebhookTest(SchoolView):
    perm = {"POST": "integrations.webhook_endpoint.update"}

    def post(self, request, school_id, pk):
        ep = WebhookEndpoint.objects.filter(pk=pk).first()
        if not ep:
            raise not_found()
        from core.events import emit
        emit("webhook.test", {"endpoint": str(ep.pk)}, school=request.school)
        return Response({"queued": True})


class OpenIDConfiguration(APIView):
    """OIDC-ready design: the identity module can later act as SSO issuer for the wider ecosystem."""
    permission_classes = []
    authentication_classes = []

    def get(self, request):
        base = request.build_absolute_uri("/").rstrip("/")
        return Response({"issuer": base, "jwks_uri": f"{base}/api/v1/.well-known/jwks.json", "token_endpoint": f"{base}/api/v1/auth/login",
                        "userinfo_endpoint": f"{base}/api/v1/auth/me", "response_types_supported": ["code"], "subject_types_supported": ["public"],
                        "id_token_signing_alg_values_supported": ["RS256"], "status": "stub: asymmetric signing keys to be provisioned"})


class JWKS(APIView):
    permission_classes = []
    authentication_classes = []

    def get(self, request):
        return Response({"keys": []})  # stub until RS256 keys are provisioned


urlpatterns = [path(".well-known/openid-configuration", OpenIDConfiguration.as_view()), path(".well-known/jwks.json", JWKS.as_view())]
school_urlpatterns = [path("integrations/api-keys", ApiKeys.as_view()), path("integrations/webhooks/<uuid:pk>/test", WebhookTest.as_view())]
