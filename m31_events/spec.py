# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.Event, resource='events.event', slug='events/events', label='Event',
        search_fields=['title', 'venue'], filter_fields=['kind', 'state', 'is_pta'],
        sensitive={}, workflow={'DRAFT': ['PENDING_APPROVAL', 'CANCELLED'], 'PENDING_APPROVAL': ['APPROVED', 'DRAFT'], 'APPROVED': ['OPEN', 'CANCELLED'], 'OPEN': ['ONGOING', 'CANCELLED'], 'ONGOING': ['COMPLETED'], 'COMPLETED': [], 'CANCELLED': []}, workflow_field='state',
        actions={'submit': {'to': 'PENDING_APPROVAL', 'perm': 'update'}, 'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'open': {'to': 'OPEN', 'perm': 'update'}, 'start': {'to': 'ONGOING', 'perm': 'update'}, 'complete': {'to': 'COMPLETED', 'perm': 'update'}, 'cancel': {'to': 'CANCELLED', 'perm': 'approve'}}, tabs={'registrations': {'model': 'm31_events.EventRegistration', 'fk': 'event'}, 'tasks': {'model': 'm31_events.EventTask', 'fk': 'event'}, 'budget': {'model': 'm31_events.EventBudgetLine', 'fk': 'event'}, 'feedback': {'model': 'm31_events.EventFeedback', 'fk': 'event'}, 'bookings': {'model': 'm31_events.EventResourceBooking', 'fk': 'event'}, 'media': {'model': 'm31_events.EventMedia', 'fk': 'event'}}, stats={'upcoming': {'state__in': ['APPROVED', 'OPEN']}, 'pending_approval': {'state': 'PENDING_APPROVAL'}, 'completed': {'state': 'COMPLETED'}}, sync=False,
        scope_field='organizer', title_field='title', sensitive_read=False),
    ModelSpec(
        model=m.EventRegistration, resource='events.event_registration', slug='events/event-registrations', label='EventRegistration',
        search_fields=[], filter_fields=['event', 'student', 'state'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=True,
        scope_field='account', title_field='event', sensitive_read=False),
    ModelSpec(
        model=m.EventResourceBooking, resource='events.event_resource_booking', slug='events/event-resource-bookings', label='EventResourceBooking',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='event', sensitive_read=False),
    ModelSpec(
        model=m.EventTask, resource='events.event_task', slug='events/event-tasks', label='EventTask',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='event', sensitive_read=False),
    ModelSpec(
        model=m.EventBudgetLine, resource='events.event_budget_line', slug='events/event-budget-lines', label='EventBudgetLine',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='event', sensitive_read=False),
    ModelSpec(
        model=m.EventFeedback, resource='events.event_feedback', slug='events/event-feedbacks', label='EventFeedback',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='event', sensitive_read=False),
    ModelSpec(
        model=m.EventMedia, resource='events.event_media', slug='events/event-medias', label='EventMedia',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='event', sensitive_read=False),
]
