"""Payment gateway adapter interface. Default implementation: Paystack."""
import hashlib
import hmac

import requests
from django.conf import settings


class GatewayError(Exception):
    pass


class PaystackGateway:
    base = "https://api.paystack.co"

    def _h(self):
        if not settings.PAYSTACK_SECRET_KEY:
            raise GatewayError("PAYSTACK_SECRET_KEY not configured")
        return {"Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}"}

    def initialize(self, *, email, amount_kobo, reference, callback_url=None, metadata=None):
        r = requests.post(f"{self.base}/transaction/initialize", headers=self._h(), timeout=30,
                          json={"email": email, "amount": amount_kobo, "reference": reference, "callback_url": callback_url, "metadata": metadata or {}})
        if r.status_code >= 400:
            raise GatewayError(r.text[:200])
        return r.json()["data"]

    def verify(self, reference):
        r = requests.get(f"{self.base}/transaction/verify/{reference}", headers=self._h(), timeout=30)
        if r.status_code >= 400:
            raise GatewayError(r.text[:200])
        d = r.json()["data"]
        return {"success": d.get("status") == "success", "amount_kobo": d.get("amount"), "raw": d}

    @staticmethod
    def valid_signature(raw_body: bytes, signature: str) -> bool:
        if not settings.PAYSTACK_SECRET_KEY or not signature:
            return False
        mac = hmac.new(settings.PAYSTACK_SECRET_KEY.encode(), raw_body, hashlib.sha512).hexdigest()
        return hmac.compare_digest(mac, signature)


def get_gateway():
    return PaystackGateway()
