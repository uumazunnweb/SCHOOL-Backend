"""Encrypted-at-rest text field (health, discipline notes, sensitive documents). Key from env."""
import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.db import models

PREFIX = "enc::"


def _fernet():
    raw = settings.FIELD_ENCRYPTION_KEY or settings.SECRET_KEY
    key = base64.urlsafe_b64encode(hashlib.sha256(raw.encode()).digest())
    return Fernet(key)


class EncryptedTextField(models.TextField):
    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        if value in (None, "") or str(value).startswith(PREFIX):
            return value
        return PREFIX + _fernet().encrypt(str(value).encode()).decode()

    def from_db_value(self, value, expression, connection):
        if value and value.startswith(PREFIX):
            try:
                return _fernet().decrypt(value[len(PREFIX):].encode()).decode()
            except InvalidToken:
                return ""
        return value
