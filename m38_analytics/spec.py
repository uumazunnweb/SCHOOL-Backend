# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.ScheduledReport, resource='analytics.scheduled_report', slug='analytics/scheduled-reports', label='ScheduledReport',
        search_fields=[], filter_fields=['domain', 'active'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.ReportRun, resource='analytics.report_run', slug='analytics/report-runs', label='ReportRun',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='report', sensitive_read=False),
]
