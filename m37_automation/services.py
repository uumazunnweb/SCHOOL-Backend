from django.utils import timezone

from core import providers
from core.models import Translation  # noqa: F401


def create_notification(account, kind, *, school=None, title="", body="", data=None, priority="INFO"):
    from .models import Notification, NotificationPreference
    sid = getattr(school, "pk", school)
    pref = (NotificationPreference.objects.filter(account=account, school_id=sid).first() or NotificationPreference.objects.filter(account=account, school_id=None).first())
    channels = ["in_app"]
    if pref:
        channels += [c for c in ("push", "sms", "email", "whatsapp") if getattr(pref, c)]
    else:
        channels.append("push")
    if priority in ("URGENT", "EMERGENCY"):   # emergency override: mandatory channels
        channels = list(dict.fromkeys(channels + ["push", "sms"]))
    n = Notification.objects.create(account=account, school_id=sid, kind=kind, title=title[:300], body=body, data=data or {}, priority=priority, channels=channels,
                                    delivery_status="DIGEST" if pref and pref.digest != "IMMEDIATE" and priority != "URGENT" else "PENDING")
    return n


def deliver(n):
    from .models import DeliveryLog
    ok = True
    for ch in n.channels:
        if ch == "in_app":
            continue
        to = n.account.phone if ch in ("sms", "whatsapp") else n.account.email
        if not to and ch != "push":
            DeliveryLog.objects.create(notification=n, channel=ch, status="SKIPPED", error="no contact")
            continue
        try:
            r = providers.get(ch).send(to, n.title, n.body)
            DeliveryLog.objects.create(notification=n, channel=ch, status="SENT" if r.get("ok") else "FAILED", provider_ref=str(r.get("ref", ""))[:120])
            ok = ok and r.get("ok", False)
        except Exception as e:  # retries handled by deliver_pending
            DeliveryLog.objects.create(notification=n, channel=ch, status="FAILED", error=str(e)[:300])
            ok = False
    n.delivery_status = "SENT" if ok else "FAILED"
    n.save(update_fields=["delivery_status", "updated_at"])
    return ok
