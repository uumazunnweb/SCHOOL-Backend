from django.http import Http404
from rest_framework import exceptions
from rest_framework.response import Response

from .context import get_ctx


class ApiError(exceptions.APIException):
    status_code = 400
    default_code = "validation_error"

    def __init__(self, code="validation_error", message="Invalid request", status_code=400, fields=None, extra=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.fields = fields or {}
        self.extra = extra or {}


def forbidden(message="You do not have permission to do this.", code="forbidden"):
    return ApiError(code, message, 403)


def not_found(message="Not found."):
    return ApiError("not_found", message, 404)


def conflict(message, code="conflict", extra=None):
    return ApiError(code, message, 409, extra=extra)


def _flatten(detail):
    if isinstance(detail, dict):
        return {str(k): _flatten(v) for k, v in detail.items()}
    if isinstance(detail, (list, tuple)):
        return [_flatten(x) if isinstance(x, (dict, list)) else str(x) for x in detail]
    return [str(detail)]


def exception_handler(exc, context):
    rid = get_ctx().get("request_id", "")
    code, message, fields, st, extra = "validation_error", "Invalid request.", {}, 400, {}
    if isinstance(exc, ApiError):
        code, message, fields, st, extra = exc.code, exc.message, exc.fields, exc.status_code, exc.extra
    elif isinstance(exc, exceptions.ValidationError):
        fields = _flatten(exc.detail) if isinstance(exc.detail, dict) else {"non_field_errors": _flatten(exc.detail)}
        message = "Please correct the highlighted fields."
    elif isinstance(exc, (exceptions.NotAuthenticated, exceptions.AuthenticationFailed)):
        code, message, st = "unauthenticated", "Authentication required.", 401
    elif isinstance(exc, exceptions.PermissionDenied):
        code, message, st = "forbidden", "You do not have permission to do this.", 403
    elif isinstance(exc, (Http404, exceptions.NotFound)):
        code, message, st = "not_found", "Not found.", 404
    elif isinstance(exc, exceptions.Throttled):
        code, message, st = "rate_limited", "Too many requests. Please slow down.", 429
    elif isinstance(exc, exceptions.MethodNotAllowed):
        code, message, st = "validation_error", "Method not allowed.", 405
    elif isinstance(exc, exceptions.ParseError):
        message = "Malformed request body."
    else:
        from rest_framework.views import exception_handler as drf_handler  # lazy: avoids circular import at app load
        resp = drf_handler(exc, context)
        if resp is None:
            return None  # let Django return 500 (never leak internals)
        st = resp.status_code
        message = "Request failed."
    body = {"error": {"code": code, "message": message, "fields": fields, "request_id": rid, **extra}}
    resp = Response(body, status=st)
    if isinstance(exc, exceptions.Throttled) and exc.wait:
        resp["Retry-After"] = str(int(exc.wait))
    return resp
