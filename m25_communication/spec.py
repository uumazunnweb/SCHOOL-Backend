# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.Announcement, resource='communication.announcement', slug='communication/announcements', label='Announcement',
        search_fields=['title', 'body'], filter_fields=['state', 'priority'],
        sensitive={}, workflow={'DRAFT': ['SCHEDULED', 'SENT'], 'SCHEDULED': ['SENT', 'DRAFT'], 'SENT': ['EXPIRED'], 'EXPIRED': []}, workflow_field='state',
        actions={'send': {'to': 'SENT', 'perm': 'approve'}, 'schedule': {'to': 'SCHEDULED', 'perm': 'update'}}, tabs={}, stats={'sent': {'state': 'SENT'}, 'scheduled': {'state': 'SCHEDULED'}, 'drafts': {'state': 'DRAFT'}}, sync=False,
        scope_field='created_by', title_field='title', sensitive_read=False),
    ModelSpec(
        model=m.AnnouncementReceipt, resource='communication.announcement_receipt', slug='communication/announcement-receipts', label='AnnouncementReceipt',
        search_fields=[], filter_fields=['announcement', 'account'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='announcement', sensitive_read=False),
    ModelSpec(
        model=m.MessageThread, resource='communication.message_thread', slug='communication/message-threads', label='MessageThread',
        search_fields=['subject'], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'messages': {'model': 'm25_communication.Message', 'fk': 'thread'}}, stats={}, sync=False,
        scope_field='created_by', title_field='subject', sensitive_read=False),
    ModelSpec(
        model=m.Message, resource='communication.message', slug='communication/messages', label='Message',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='sender', title_field='thread', sensitive_read=False),
    ModelSpec(
        model=m.RequestCategory, resource='communication.request_category', slug='communication/request-categories', label='RequestCategory',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.Request, resource='communication.request', slug='communication/requests', label='Request',
        search_fields=['number', 'subject'], filter_fields=['category', 'state', 'assigned_to', 'priority', 'is_complaint'],
        sensitive={}, workflow={'SUBMITTED': ['RECEIVED'], 'RECEIVED': ['UNDER_REVIEW'], 'UNDER_REVIEW': ['NEEDS_INFORMATION', 'APPROVED', 'REJECTED', 'COMPLETED'], 'NEEDS_INFORMATION': ['UNDER_REVIEW'], 'APPROVED': ['COMPLETED'], 'REJECTED': [], 'COMPLETED': []}, workflow_field='state',
        actions={'receive': {'to': 'RECEIVED', 'perm': 'update'}, 'review': {'to': 'UNDER_REVIEW', 'perm': 'update'}, 'need_info': {'to': 'NEEDS_INFORMATION', 'perm': 'update'}, 'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}, 'complete': {'to': 'COMPLETED', 'perm': 'update'}}, tabs={'notes': {'model': 'm25_communication.RequestNote', 'fk': 'request'}}, stats={'open': {'state__in': ['SUBMITTED', 'RECEIVED', 'UNDER_REVIEW', 'NEEDS_INFORMATION']}, 'completed': {'state': 'COMPLETED'}, 'complaints': {'is_complaint': True}}, sync=False,
        scope_field='requester', title_field='number', sensitive_read=False),
    ModelSpec(
        model=m.RequestNote, resource='communication.request_note', slug='communication/request-notes', label='RequestNote',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='request', sensitive_read=False),
    ModelSpec(
        model=m.AvailabilitySlot, resource='communication.availability_slot', slug='communication/availability-slots', label='AvailabilitySlot',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='staff', sensitive_read=False),
    ModelSpec(
        model=m.Appointment, resource='communication.appointment', slug='communication/appointments', label='Appointment',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'REQUESTED': ['APPROVED', 'REJECTED', 'CANCELLED'], 'APPROVED': ['COMPLETED', 'CANCELLED'], 'REJECTED': [], 'COMPLETED': [], 'CANCELLED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}, 'complete': {'to': 'COMPLETED', 'perm': 'update'}}, tabs={}, stats={}, sync=False,
        scope_field='requester', title_field='requester', sensitive_read=False),
    ModelSpec(
        model=m.EmergencyAlert, resource='communication.emergency_alert', slug='communication/emergency-alerts', label='EmergencyAlert',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'DRAFT': ['SENT'], 'SENT': []}, workflow_field='state',
        actions={'send': {'to': 'SENT', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='title', sensitive_read=False),
    ModelSpec(
        model=m.EmergencyAck, resource='communication.emergency_ack', slug='communication/emergency-acks', label='EmergencyAck',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='alert', sensitive_read=False),
    ModelSpec(
        model=m.CommunicationTemplate, resource='communication.communication_template', slug='communication/communication-templates', label='CommunicationTemplate',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='kind', sensitive_read=False),
]
