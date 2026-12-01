import contextvars

request_ctx = contextvars.ContextVar("request_ctx", default=None)


def get_ctx():
    return request_ctx.get() or {}
