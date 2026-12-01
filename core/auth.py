import jwt
from django.utils import timezone
from rest_framework import authentication, exceptions


class BearerJWTAuthentication(authentication.BaseAuthentication):
    keyword = "Bearer"

    def authenticate_header(self, request):
        return "Bearer"

    def authenticate(self, request):
        header = authentication.get_authorization_header(request).split()
        if not header or header[0].decode().lower() != "bearer":
            return None
        if len(header) != 2:
            raise exceptions.AuthenticationFailed("Malformed authorization header.")
        from core.jwt import decode_access
        from m01_identity.models import Account, RefreshSession
        try:
            data = decode_access(header[1].decode())
        except jwt.PyJWTError:
            raise exceptions.AuthenticationFailed("Invalid or expired token.")
        try:
            account = Account.objects.get(pk=data["sub"])
        except Account.DoesNotExist:
            raise exceptions.AuthenticationFailed("Invalid token.")
        sess = RefreshSession.objects.filter(pk=data["sid"], account=account, revoked_at__isnull=True,
                                             expires_at__gt=timezone.now()).first()
        if not sess:
            raise exceptions.AuthenticationFailed("Session ended.")
        if account.status in ("SUSPENDED", "ARCHIVED"):
            from core.errors import forbidden
            raise forbidden("This account is suspended.")
        request.session_id = sess.pk
        return account, data
