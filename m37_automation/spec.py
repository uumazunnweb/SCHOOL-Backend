# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.NotificationTemplate, resource='automation.notification_template', slug='automation/notification-templates', label='NotificationTemplate',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='kind', sensitive_read=False),
    ModelSpec(
        model=m.AutomationRule, resource='automation.automation_rule', slug='automation/automation-rules', label='AutomationRule',
        search_fields=['name'], filter_fields=['trigger', 'enabled'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.AutomationRun, resource='automation.automation_run', slug='automation/automation-runs', label='AutomationRun',
        search_fields=[], filter_fields=['rule', 'state'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='rule', sensitive_read=False),
]
