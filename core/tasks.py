try:
    from celery import shared_task
except Exception:  # pragma: no cover
    def shared_task(*a, **k):
        def wrap(fn):
            fn.delay = lambda *x, **y: fn(*x, **y)
            return fn
        return wrap(a[0]) if a and callable(a[0]) else wrap
