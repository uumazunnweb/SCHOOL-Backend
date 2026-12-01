def emit(name, payload=None, school=None):
    """Write to the transactional outbox (m39). Dispatcher fans out to webhooks / subscribers."""
    try:
        from django.db import transaction

        from m39_integrations.models import OutboxEvent
        sid = getattr(school, "pk", school)
        transaction.on_commit(lambda: None)
        return OutboxEvent.objects.create(name=name, school_id=sid, payload=payload or {})
    except Exception:  # events must never break the business transaction
        return None
