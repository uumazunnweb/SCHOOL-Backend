# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.ApiKey, resource='integrations.api_key', slug='integrations/api-keys', label='ApiKey',
        search_fields=[], filter_fields=[],
        sensitive={'key_hash': 'integrations.api_key.update'}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.WebhookEndpoint, resource='integrations.webhook_endpoint', slug='integrations/webhook-endpoints', label='WebhookEndpoint',
        search_fields=[], filter_fields=[],
        sensitive={'secret': 'integrations.webhook_endpoint.update'}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='url', sensitive_read=False),
]
