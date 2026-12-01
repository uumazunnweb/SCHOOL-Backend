import hashlib
import secrets
from datetime import datetime, timezone

import jwt
from django.conf import settings


def make_access(account_id, session_id) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": str(account_id), "sid": str(session_id), "typ": "access", "iat": now,
                       "exp": now + settings.JWT_ACCESS_TTL}, settings.JWT_SECRET, algorithm="HS256")


def decode_access(token: str) -> dict:
    data = jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
    if data.get("typ") != "access":
        raise jwt.InvalidTokenError("wrong token type")
    return data


def new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
