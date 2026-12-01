from .i18n import t


def notify(account, kind, *, school=None, title=None, body=None, data=None, priority="INFO", lang=None, **fmt):
    """Create an in-app notification; delivery (push/sms/email/whatsapp) handled by m37 per preferences."""
    try:
        from m37_automation.services import create_notification
        lang = lang or getattr(account, "language", "en") or "en"
        return create_notification(account, kind, school=school, title=title or t(kind, lang, **fmt),
                                   body=body or "", data=data or {}, priority=priority)
    except Exception:
        return None
