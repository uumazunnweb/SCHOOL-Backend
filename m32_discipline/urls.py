# GENERATED
from core.generic import build_router

from .spec import SPECS

try:
    from .routes import school_urlpatterns as _extra
except ImportError:
    _extra = []
try:
    from .routes import urlpatterns as _plain
except ImportError:
    _plain = []

urlpatterns = list(_plain)
school_urlpatterns = list(_extra) + build_router(SPECS).urls
