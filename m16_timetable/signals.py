from core.errors import ApiError
from core.registry import on_state


@on_state("timetable.timetable_version", "PUBLISHED")
def publish_guard(v, request):
    """A timetable with conflicts cannot be published."""
    from .routes import find_conflicts
    c = find_conflicts(v)
    if c:
        raise ApiError("validation_error", f"{len(c)} timetable conflict(s) must be fixed before publishing.", extra={"conflicts": c[:20]})
