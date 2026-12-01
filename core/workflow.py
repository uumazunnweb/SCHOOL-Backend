"""Workflow engine: declarative status machines with audit + events."""
from .audit import audit
from .errors import ApiError


class StateMachine:
    def __init__(self, name, transitions, initial=None):
        self.name = name
        self.transitions = {k: set(v) for k, v in transitions.items()}
        self.initial = initial or next(iter(transitions))

    def can(self, current, target):
        return target in self.transitions.get(current, set())

    def states(self):
        s = set(self.transitions)
        for v in self.transitions.values():
            s |= v
        return sorted(s)

    def apply(self, obj, target, *, user=None, reason="", field="status", extra=None, save=True):
        current = getattr(obj, field)
        if not self.can(current, target):
            raise ApiError("conflict", f"Cannot move from {current} to {target}.", 409,
                           extra={"allowed": sorted(self.transitions.get(current, set()))})
        setattr(obj, field, target)
        for k, v in (extra or {}).items():
            setattr(obj, k, v)
        if save:
            obj.save()
        audit(f"{self.name}.{current}->{target}".lower(), actor=user, school=getattr(obj, "school_id", None), obj=obj,
              before={field: current}, after={field: target}, reason=reason)
        from .events import emit
        emit(f"{self.name}.{target}".lower(), {"id": str(obj.pk), "from": current, "to": target},
             school=getattr(obj, "school_id", None))
        return obj
