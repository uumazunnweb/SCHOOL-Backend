"""Pluggable channel providers. Default 'console' logs only. Add real ones via env (SMS_PROVIDER etc.)."""
import logging

import requests
from django.conf import settings

log = logging.getLogger("providers")


class ConsoleProvider:
    def send(self, to, title, body, **kw):
        log.info("[console] to=%s title=%s", to, title)
        return {"ok": True, "ref": "console"}


class TermiiSMS:
    def send(self, to, title, body, **kw):
        import os
        r = requests.post("https://api.ng.termii.com/api/sms/send", json={"to": to, "from": os.environ.get("SMS_SENDER", "Umazun"), "sms": f"{title}: {body}"[:600],
                          "type": "plain", "channel": "generic", "api_key": os.environ.get("TERMII_API_KEY", "")}, timeout=20)
        return {"ok": r.status_code < 300, "ref": r.text[:80]}


PROVIDERS = {"console": ConsoleProvider, "termii": TermiiSMS}


def get(channel):
    name = {"sms": settings.SMS_PROVIDER, "email": settings.EMAIL_PROVIDER, "whatsapp": settings.WHATSAPP_PROVIDER, "push": "console"}.get(channel, "console")
    return PROVIDERS.get(name, ConsoleProvider)()
