"""Generic, permission-aware, tenant-scoped CRUD with 360 views, stats, workflow actions, CSV export, soft delete."""
import csv

from django.apps import apps
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .audit import audit
from .errors import ApiError, forbidden, not_found
from .pagination import StandardPagination
from .permission_codes import scope_for
from .permissions import SchoolAccess
from .registry import ACTION_HOOKS, ModelSpec, register
from .tenancy import reset_school, set_school
from .workflow import StateMachine

READ_ONLY = ("id", "school", "version", "created_at", "updated_at", "created_by", "archived_at")


class TenantSerializerMixin:
    """Hides sensitive fields unless the caller holds the field's permission. Also blocks cross-tenant FKs
    because related querysets use the (tenant-scoped) default manager."""
    def to_representation(self, instance):
        data = super().to_representation(instance)
        req = self.context.get("request")
        sens = self.context.get("sensitive", {})
        if sens and req is not None:
            perms = getattr(req, "perms", {}) or {}
            for fname, code in sens.items():
                if fname in data and scope_for(perms, code) is None:
                    data.pop(fname, None)
        return data


def make_serializer(model, fields="__all__", exclude=None):
    meta = type("Meta", (), {"model": model, "read_only_fields": READ_ONLY,
                             **({"fields": fields} if not exclude else {"exclude": exclude})})
    return type(f"{model.__name__}Serializer", (TenantSerializerMixin, serializers.ModelSerializer), {"Meta": meta})


class SchoolScopedViewSet(viewsets.ModelViewSet):
    permission_classes = [SchoolAccess]
    pagination_class = StandardPagination
    spec: ModelSpec = None
    lookup_value_regex = "[0-9a-f-]{36}"
    _ctx_token = None

    # ---- permissions -------------------------------------------------
    def get_permission_code(self, request):
        act = getattr(self, "action", None)
        res = self.spec.resource
        if act in (None, "metadata", "list", "retrieve", "stats", "meta", "tab", "detail_360"):
            return f"{res}.view"
        if act == "create":
            return f"{res}.create"
        if act in ("update", "partial_update"):
            return f"{res}.update"
        if act in ("destroy", "restore"):
            return f"{res}.archive"
        if act == "run_action":
            name = (request.parser_context or {}).get("kwargs", {}).get("name")
            a = self.spec.actions.get(name)
            if not a:
                raise not_found("Unknown action.")
            return f"{res}.{a.get('perm', 'approve')}"
        if act == "transition":
            return f"{res}.update"
        return f"{res}.view"

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        self._ctx_token = set_school(self.kwargs["school_id"])

    def finalize_response(self, request, response, *args, **kwargs):
        if self._ctx_token is not None:
            reset_school(self._ctx_token)
            self._ctx_token = None
        return super().finalize_response(request, response, *args, **kwargs)

    def handle_exception(self, exc):
        return super().handle_exception(exc)

    # ---- queryset ----------------------------------------------------
    def get_queryset(self):
        qs = self.spec.model.objects.all()
        from .scope import apply_scope
        scope = getattr(self.request, "scope", "school")
        if getattr(self.request, "support_access", False):
            scope = "school"
        qs = apply_scope(qs, self.spec.model, scope, self.request.user, self.spec.scope_field)
        p = self.request.query_params
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        elif self.action == "list" and not p.get("include_archived"):
            qs = qs.exclude(status="ARCHIVED")
        for f in self.spec.filter_fields:
            if p.get(f) not in (None, ""):
                qs = qs.filter(**{f: p[f]})
        q = p.get("q")
        if q and self.spec.search_fields:
            cond = Q()
            for f in self.spec.search_fields:
                cond |= Q(**{f"{f}__icontains": q})
            qs = qs.filter(cond)
        ordering = p.get("ordering")
        if ordering:
            names = {f.name for f in self.spec.model._meta.get_fields()}
            if ordering.lstrip("-") in names:
                qs = qs.order_by(ordering)
        return qs

    def get_serializer_class(self):
        return make_serializer(self.spec.model)

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["sensitive"] = self.spec.sensitive
        return ctx

    def _log_sensitive(self, request, objs):
        if not self.spec.sensitive_read:
            return
        from .models import SensitiveAccessLog
        rows = [SensitiveAccessLog(school_id=request.school.pk, actor=request.user, resource_type=self.spec.resource,
                                   resource_id=str(o.pk), subject_student_id=getattr(o, "student_id", None) or (o.pk if o.__class__.__name__ == "Student" else None),
                                   purpose=request.headers.get("X-Access-Purpose", "")[:200]) for o in objs]
        SensitiveAccessLog.objects.bulk_create(rows)

    def retrieve(self, request, *args, **kwargs):
        obj = self.get_object()
        self._log_sensitive(request, [obj])
        return Response(self.get_serializer(obj).data)

    # ---- list with csv export ---------------------------------------
    def list(self, request, *args, **kwargs):
        if request.query_params.get("export") == "csv":
            if scope_for(request.perms, f"{self.spec.resource}.export") is None:
                raise forbidden("You may not export this data.")
            qs = self.filter_queryset(self.get_queryset())[:50000]
            ser = self.get_serializer(qs, many=True)
            rows = list(ser.data)
            resp = HttpResponse(content_type="text/csv; charset=utf-8")
            resp["Content-Disposition"] = f'attachment; filename="{self.spec.slug}.csv"'
            if rows:
                w = csv.DictWriter(resp, fieldnames=list(rows[0].keys()))
                w.writeheader()
                for r in rows:
                    w.writerow({k: (str(v) if v is not None else "") for k, v in r.items()})
            audit("export.csv", actor=request.user, school=request.school, resource_type=self.spec.resource,
                  after={"rows": len(rows)})
            return resp
        qs = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(qs)
        items = page if page is not None else list(qs[:100])
        self._log_sensitive(request, items)
        ser = self.get_serializer(items, many=True)
        return self.get_paginated_response(ser.data) if page is not None else Response(ser.data)

    # ---- writes ------------------------------------------------------
    def perform_create(self, serializer):
        obj = serializer.save(school=self.request.school, created_by=self.request.user)
        audit("record.created", actor=self.request.user, school=self.request.school, obj=obj,
              resource_type=self.spec.resource, after=serializer.data)

    def update(self, request, *args, **kwargs):
        obj = self.get_object()
        base = request.data.get("base_version")
        if base is not None and int(base) != obj.version:
            raise ApiError("conflict", "This record was changed by someone else.", 409, extra={
                "server_version": self.get_serializer(obj).data, "client_base_version": int(base)})
        return super().update(request, *args, **kwargs)

    def perform_update(self, serializer):
        before = self.get_serializer(serializer.instance).data
        obj = serializer.save()
        audit("record.updated", actor=self.request.user, school=self.request.school, obj=obj,
              resource_type=self.spec.resource, before=before, after=serializer.data)

    def perform_destroy(self, instance):  # soft delete only
        instance.archive(self.request.user, self.request.data.get("reason", "") if hasattr(self.request, "data") else "")

    @action(detail=True, methods=["post"])
    def restore(self, request, *a, **k):
        obj = self.spec.model.objects.get(pk=k["pk"])
        obj.restore(request.user, request.data.get("reason", ""))
        return Response(self.get_serializer(obj).data)

    # ---- workflow ----------------------------------------------------
    @action(detail=True, methods=["post"], url_path="transition")
    def transition(self, request, *a, **k):
        obj = self.get_object()
        if not self.spec.workflow:
            raise ApiError("validation_error", "This resource has no workflow.")
        to = request.data.get("to")
        sm = StateMachine(self.spec.slug.replace("/", "."), self.spec.workflow)
        if to in {a.get("to") for a in self.spec.actions.values() if a.get("perm") in ("approve",)}:
            if scope_for(request.perms, f"{self.spec.resource}.approve") is None:
                raise forbidden()
        with transaction.atomic():
            sm.apply(obj, to, user=request.user, reason=request.data.get("reason", ""), field=self.spec.workflow_field)
            hook = ACTION_HOOKS.get((self.spec.resource, to))
            if hook:
                hook(obj, request)
        return Response(self.get_serializer(obj).data)

    @action(detail=True, methods=["post"], url_path=r"actions/(?P<name>[a-z_]+)")
    def run_action(self, request, name=None, **k):
        obj = self.get_object()
        a = self.spec.actions[name]
        sm = StateMachine(self.spec.slug.replace("/", "."), self.spec.workflow)
        with transaction.atomic():
            sm.apply(obj, a["to"], user=request.user, reason=request.data.get("reason", ""), field=self.spec.workflow_field)
            hook = ACTION_HOOKS.get((self.spec.resource, a["to"]))
            if hook:
                hook(obj, request)
        obj.refresh_from_db()
        return Response(self.get_serializer(obj).data)

    # ---- stats / meta / 360 -----------------------------------------
    @action(detail=False, methods=["get"])
    def stats(self, request, *a, **k):
        base = self.spec.model.objects.exclude(status="ARCHIVED")
        out = {"total": base.count()}
        for name, flt in self.spec.stats.items():
            out[name] = base.filter(**flt).count()
        by_status = dict(self.spec.model.objects.values_list("status").annotate(c=Count("id")))
        out["by_status"] = by_status
        return Response(out)

    @action(detail=False, methods=["get"])
    def meta(self, request, *a, **k):
        s = self.spec
        return Response({"resource": s.resource, "slug": s.slug, "label": s.label, "search_fields": s.search_fields,
                         "filters": s.filter_fields, "workflow": {k: sorted(v) for k, v in s.workflow.items()},
                         "actions": s.actions, "tabs": list(s.tabs), "stats": list(s.stats),
                         "fields": [f.name for f in s.model._meta.get_fields() if getattr(f, "concrete", False)]})

    @action(detail=True, methods=["get"], url_path="360")
    def detail_360(self, request, *a, **k):
        obj = self.get_object()
        tabs = {}
        for tab, t in self.spec.tabs.items():
            rel = apps.get_model(t["model"])
            qs = rel.objects.filter(**{t["fk"]: obj.pk}).exclude(status="ARCHIVED") if hasattr(rel, "status") else rel.objects.filter(**{t["fk"]: obj.pk})
            ser = make_serializer(rel)(qs[:5], many=True, context=self.get_serializer_context())
            tabs[tab] = {"count": qs.count(), "latest": ser.data}
        return Response({"header": self.get_serializer(obj).data, "tabs": tabs})

    @action(detail=True, methods=["get"], url_path=r"tabs/(?P<tab>[a-z_0-9]+)")
    def tab(self, request, tab=None, **k):
        obj = self.get_object()
        t = self.spec.tabs.get(tab)
        if not t:
            raise not_found("Unknown tab.")
        rel = apps.get_model(t["model"])
        qs = rel.objects.filter(**{t["fk"]: obj.pk})
        page = self.paginate_queryset(qs)
        return self.get_paginated_response(make_serializer(rel)(page, many=True, context=self.get_serializer_context()).data)


def build_viewset(spec: ModelSpec):
    return type(f"{spec.model.__name__}ViewSet", (SchoolScopedViewSet,), {"spec": spec, "__doc__": spec.label})


def build_router(specs):
    from rest_framework.routers import SimpleRouter
    router = SimpleRouter()
    for spec in specs:
        register(spec)
        router.register(spec.slug, build_viewset(spec), basename=spec.slug.replace("/", "-"))
    return router
