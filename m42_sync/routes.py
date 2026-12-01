from django.apps import apps
from django.urls import path
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.response import Response

from core.audit import audit
from core.errors import ApiError
from core.generic import make_serializer
from core.permission_codes import scope_for
from core.registry import REGISTRY
from core.scope import apply_scope
from m02_memberships.views import SchoolView

from .models import SyncDevice, SyncMutation


class Push(SchoolView):
    """Batch of offline mutations. Each has client_mutation_id (idempotent) and base_version (conflict detection).
    On conflict BOTH versions are returned; nothing is silently overwritten."""
    perm = {"POST": None}

    def post(self, request, school_id):
        device = request.data.get("device_id", "")[:120]
        out = []
        for m in request.data.get("mutations", []):
            cid, res, op = str(m.get("client_mutation_id", ""))[:120], m.get("resource"), (m.get("op") or "UPDATE").upper()
            done = SyncMutation.objects.filter(client_mutation_id=cid).first()
            if done:
                out.append({"client_mutation_id": cid, "state": done.result_state, "result": done.result, "replayed": True})
                continue
            spec = REGISTRY.get(res)
            if not spec or not spec.sync:
                out.append({"client_mutation_id": cid, "state": "REJECTED", "result": {"error": "Resource is not syncable."}})
                continue
            code = f"{res}.{'create' if op == 'CREATE' else 'update'}"
            if scope_for(request.perms, code) is None:
                out.append({"client_mutation_id": cid, "state": "REJECTED", "result": {"error": "forbidden"}})
                continue
            state, result = "APPLIED", {}
            try:
                ser_cls = make_serializer(spec.model)
                if op == "CREATE":
                    ser = ser_cls(data=m.get("payload", {}), context={"request": request})
                    ser.is_valid(raise_exception=True)
                    obj = ser.save(school=request.school, created_by=request.user)
                    result = {"id": str(obj.pk), "version": obj.version}
                else:
                    qs = apply_scope(spec.model.objects.all(), spec.model, request.scope if hasattr(request, "scope") else "school", request.user, spec.scope_field)
                    obj = qs.filter(pk=m.get("record_id")).first()
                    if not obj:
                        state, result = "REJECTED", {"error": "not_found"}
                    elif m.get("base_version") is not None and int(m["base_version"]) != obj.version:
                        state = "CONFLICT"
                        result = {"server_version": ser_cls(obj).data, "client_version": m.get("payload"), "base_version": m.get("base_version")}
                    else:
                        ser = ser_cls(obj, data=m.get("payload", {}), partial=True, context={"request": request})
                        ser.is_valid(raise_exception=True)
                        obj = ser.save()
                        result = {"id": str(obj.pk), "version": obj.version}
            except ApiError as e:
                state, result = "REJECTED", {"error": e.message}
            except Exception as e:  # DRF validation etc.
                state, result = "REJECTED", {"error": str(getattr(e, "detail", e))[:300]}
            SyncMutation.objects.create(school=request.school, device=device, client_mutation_id=cid, resource=res or "", op=op, record_id=str(m.get("record_id", "")),
                                        payload=m.get("payload", {}), base_version=int(m.get("base_version") or 0), result_state=state, result=result, created_by=request.user)
            out.append({"client_mutation_id": cid, "state": state, "result": result})
        dev, _ = SyncDevice.objects.get_or_create(school=request.school, account=request.user, device_id=device or "unknown")
        dev.last_push_at, dev.pending_count = timezone.now(), int(request.data.get("pending_count", 0))
        dev.save()
        audit("sync.push", actor=request.user, school=request.school, resource_type="Sync", after={"count": len(out), "conflicts": sum(1 for o in out if o["state"] == "CONFLICT")})
        return Response({"results": out, "server_time": timezone.now()})


class Pull(SchoolView):
    perm = {"GET": None}

    def get(self, request, school_id):
        since = parse_datetime(request.query_params.get("since", "")) if request.query_params.get("since") else None
        changes = {}
        for res, spec in REGISTRY.items():
            if not spec.sync or scope_for(request.perms, f"{res}.view") is None:
                continue
            qs = apply_scope(spec.model.objects.all(), spec.model, scope_for(request.perms, f"{res}.view"), request.user, spec.scope_field)
            if since:
                qs = qs.filter(updated_at__gt=since)
            changes[res] = make_serializer(spec.model)(qs.order_by("updated_at")[:500], many=True, context={"request": request}).data
        dev, _ = SyncDevice.objects.get_or_create(school=request.school, account=request.user, device_id=request.query_params.get("device_id", "unknown")[:120])
        dev.last_pull_at = timezone.now()
        dev.save()
        return Response({"changes": changes, "server_time": timezone.now(), "last_sync": dev.last_pull_at})


class Status(SchoolView):
    perm = {"GET": None}

    def get(self, request, school_id):
        return Response({"devices": [{"device_id": d.device_id, "last_pull_at": d.last_pull_at, "last_push_at": d.last_push_at, "pending": d.pending_count}
                                     for d in SyncDevice.objects.filter(account=request.user)], "syncable": [r for r, s in REGISTRY.items() if s.sync]})


school_urlpatterns = [path("sync/push", Push.as_view()), path("sync/pull", Pull.as_view()), path("sync/status", Status.as_view())]
urlpatterns = []
