import hashlib
import json
import uuid

from django.http import HttpResponse, JsonResponse
from django.utils import translation

from .context import request_ctx


class RequestContextMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        rid = request.headers.get("X-Request-Id") or uuid.uuid4().hex[:16]
        fwd = request.META.get("HTTP_X_FORWARDED_FOR", "")
        ip = (fwd.split(",")[0].strip() if fwd else request.META.get("REMOTE_ADDR")) or None
        token = request_ctx.set({"request_id": rid, "ip": ip, "device": request.META.get("HTTP_USER_AGENT", "")})
        request.request_id = rid
        try:
            if request.path == "/healthz":
                return JsonResponse({"status": "ok"})
            response = self.get_response(request)
        finally:
            request_ctx.reset(token)
            from .tenancy import _bypass, _school, _guc
            _school.set(None)
            _bypass.set(False)
            _guc("app.school_id", "")
            _guc("app.bypass_rls", "")
        response["X-Request-Id"] = rid
        return response


class LanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        lang = request.GET.get("lang") or (request.headers.get("Accept-Language", "en")[:2].lower())
        request.lang = lang if lang in ("en", "ha") else "en"
        translation.activate(request.lang if request.lang == "en" else "en")
        return self.get_response(request)


class IdempotencyMiddleware:
    """Safe retries for offline clients: same X-Client-Mutation-Id + same caller+path => stored response."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        key = request.headers.get("X-Client-Mutation-Id")
        if not key or request.method not in ("POST", "PUT", "PATCH", "DELETE"):
            return self.get_response(request)
        from .models import IdempotencyRecord
        scope = hashlib.sha256(f"{request.method}|{request.path}|{request.headers.get('Authorization', '')}".encode()).hexdigest()
        rec = IdempotencyRecord.objects.filter(key=key[:120], scope=scope).first()
        if rec:
            resp = HttpResponse(rec.body, status=rec.status_code, content_type="application/json")
            resp["X-Idempotent-Replay"] = "true"
            return resp
        response = self.get_response(request)
        if response.status_code < 500 and hasattr(response, "content"):
            try:
                IdempotencyRecord.objects.get_or_create(key=key[:120], scope=scope, defaults={
                    "status_code": response.status_code, "body": response.content.decode("utf-8")})
            except Exception:
                pass
        return response
