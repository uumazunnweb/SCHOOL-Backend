from django.urls import path
from rest_framework.response import Response

from core.errors import not_found
from m02_memberships.views import SchoolView

from .models import TimetableSlot, TimetableVersion


def find_conflicts(version):
    """Teacher, room and class double-booking within one version."""
    slots = list(TimetableSlot.objects.filter(version=version))
    seen, out = {}, []
    for s in slots:
        for kind, key in (("teacher", s.teacher_id), ("room", s.room_id), ("class", s.school_class_id)):
            if not key:
                continue
            k = (kind, key, s.weekday, s.period_id)
            if k in seen:
                out.append({"type": kind, "weekday": s.weekday, "period": str(s.period_id), "slots": [str(seen[k]), str(s.pk)]})
            else:
                seen[k] = s.pk
    return out


class Conflicts(SchoolView):
    perm = {"GET": "timetable.timetable_version.view"}

    def get(self, request, school_id, pk):
        v = TimetableVersion.objects.filter(pk=pk).first()
        if not v:
            raise not_found()
        return Response({"conflicts": find_conflicts(v)})


school_urlpatterns = [path("timetable/versions/<uuid:pk>/conflicts", Conflicts.as_view())]
urlpatterns = []
