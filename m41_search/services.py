"""Global search. Permission filter is applied BEFORE matching/ranking, so nothing hidden can leak via results."""
from django.db.models import Q

from core.permission_codes import scope_for
from core.registry import REGISTRY
from core.scope import apply_scope


def search(user, school, perms, q, limit=20, resources=None):
    q = (q or "").strip()
    if len(q) < 2:
        return []
    out = []
    for res, spec in REGISTRY.items():
        if resources and res not in resources:
            continue
        if not spec.searchable or not spec.search_fields:
            continue
        sc = scope_for(perms, f"{res}.view")
        if sc is None:
            continue
        qs = apply_scope(spec.model.objects.all(), spec.model, sc, user, spec.scope_field).exclude(status="ARCHIVED")
        cond = Q()
        for f in spec.search_fields:
            cond |= Q(**{f"{f}__icontains": q})
        for obj in qs.filter(cond)[:5]:
            title = getattr(obj, spec.title_field or "id", obj.pk)
            out.append({"resource": res, "label": spec.label or res, "id": str(obj.pk), "title": str(title), "slug": spec.slug})
    exact = [r for r in out if q.lower() in r["title"].lower()]
    rest = [r for r in out if r not in exact]
    return (exact + rest)[:limit]
