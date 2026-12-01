import hashlib
import hmac
import json
from datetime import timedelta

import requests
from django.utils import timezone

from core.tasks import shared_task
from core.tenancy import bypass_tenancy

MAX_ATTEMPTS = 6


def sign(secret, body: bytes) -> str:
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


@shared_task(name="m39_integrations.tasks.dispatch_pending")
def dispatch_pending():
    """Fan out outbox events to subscribed webhook endpoints; retry with exponential backoff."""
    from .models import OutboxEvent, WebhookDelivery, WebhookEndpoint
    sent = 0
    with bypass_tenancy():
        for ev in OutboxEvent.objects.filter(dispatched_at__isnull=True).order_by("created_at")[:200]:
            if ev.school_id:
                for ep in WebhookEndpoint.all_tenants.filter(school_id=ev.school_id, active=True, status="ACTIVE"):
                    if not ep.events or any(ev.name.startswith(p.rstrip("*")) for p in ep.events):
                        WebhookDelivery.objects.get_or_create(endpoint_id=ep.pk, event=ev, defaults={"school_id": ev.school_id, "next_attempt_at": timezone.now()})
            ev.dispatched_at = timezone.now()
            ev.save(update_fields=["dispatched_at"])
        for d in WebhookDelivery.objects.filter(status__in=["PENDING", "FAILED"], attempts__lt=MAX_ATTEMPTS, next_attempt_at__lte=timezone.now())[:200]:
            ep = WebhookEndpoint.all_tenants.filter(pk=d.endpoint_id).first()
            if not ep or not ep.active:
                d.status = "FAILED"
                d.attempts = MAX_ATTEMPTS
                d.save()
                continue
            body = json.dumps({"id": str(d.event_id), "event": d.event.name, "school_id": str(d.school_id), "data": d.event.payload,
                               "created_at": d.event.created_at.isoformat()}, default=str).encode()
            try:
                r = requests.post(ep.url, data=body, timeout=10, headers={"Content-Type": "application/json", "X-Umazun-Event": d.event.name,
                                  "X-Umazun-Signature": sign(ep.secret, body), "X-Umazun-Delivery": str(d.pk)})
                d.response_code = r.status_code
                d.status = "SENT" if r.status_code < 300 else "FAILED"
                d.error = "" if r.status_code < 300 else f"HTTP {r.status_code}"
            except requests.RequestException as e:
                d.status, d.error = "FAILED", str(e)[:300]
            d.attempts += 1
            d.next_attempt_at = timezone.now() + timedelta(minutes=2 ** d.attempts)
            d.save()
            sent += d.status == "SENT"
    return sent
