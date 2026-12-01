"""Registry of school-scoped models: powers generic viewsets, recycle bin, global search, offline sync."""
from dataclasses import dataclass, field


@dataclass
class ModelSpec:
    model: type
    resource: str                      # permission resource, e.g. students.student
    slug: str                          # url slug
    label: str = ""
    search_fields: list = field(default_factory=list)
    filter_fields: list = field(default_factory=list)
    sensitive: dict = field(default_factory=dict)   # field -> permission code required to see it
    workflow: dict = field(default_factory=dict)    # {STATE: [NEXT,...]} on `status`-like field
    workflow_field: str = "status"
    actions: dict = field(default_factory=dict)     # name -> {"to": STATE, "perm": "approve"}
    tabs: dict = field(default_factory=dict)        # tab -> {"model": "app.Model", "fk": "student"}
    stats: dict = field(default_factory=dict)       # stat -> {filter...}
    sync: bool = False
    searchable: bool = True
    scope_field: str = "created_by"
    title_field: str = ""
    read_only: bool = False
    sensitive_read: bool = False   # every read is written to SensitiveAccessLog


REGISTRY: dict[str, ModelSpec] = {}


def register(spec: ModelSpec):
    REGISTRY[spec.resource] = spec
    return spec


def get(resource):
    return REGISTRY.get(resource)


# (resource, TARGET_STATE) -> fn(obj, request). Runs inside the request after the workflow transition succeeded.
ACTION_HOOKS: dict = {}


def on_state(resource, state):
    def deco(fn):
        ACTION_HOOKS[(resource, state)] = fn
        return fn
    return deco
