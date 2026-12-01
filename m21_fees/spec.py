# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.FeeType, resource='fees.fee_type', slug='fees/fee-types', label='FeeType',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.FeeStructure, resource='fees.fee_structure', slug='fees/fee-structures', label='FeeStructure',
        search_fields=[], filter_fields=['school_class', 'session', 'term'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'items': {'model': 'm21_fees.FeeStructureItem', 'fk': 'structure'}}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.FeeStructureItem, resource='fees.fee_structure_item', slug='fees/fee-structure-items', label='FeeStructureItem',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='structure', sensitive_read=False),
    ModelSpec(
        model=m.Discount, resource='fees.discount', slug='fees/discounts', label='Discount',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.StudentDiscount, resource='fees.student_discount', slug='fees/student-discounts', label='StudentDiscount',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'PENDING': ['APPROVED', 'REJECTED'], 'APPROVED': [], 'REJECTED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.Invoice, resource='fees.invoice', slug='fees/invoices', label='Invoice',
        search_fields=['number'], filter_fields=['student', 'term', 'state'],
        sensitive={}, workflow={'DRAFT': ['ISSUED', 'CANCELLED'], 'ISSUED': ['PARTIAL', 'PAID', 'OVERDUE', 'CANCELLED', 'WRITTEN_OFF'], 'PARTIAL': ['PAID', 'OVERDUE', 'WRITTEN_OFF'], 'OVERDUE': ['PARTIAL', 'PAID', 'WRITTEN_OFF'], 'PAID': [], 'CANCELLED': [], 'WRITTEN_OFF': []}, workflow_field='state',
        actions={'issue': {'to': 'ISSUED', 'perm': 'approve'}, 'cancel': {'to': 'CANCELLED', 'perm': 'approve'}}, tabs={'lines': {'model': 'm21_fees.InvoiceLine', 'fk': 'invoice'}, 'payments': {'model': 'm21_fees.Payment', 'fk': 'invoice'}, 'instalments': {'model': 'm21_fees.Instalment', 'fk': 'invoice'}}, stats={'overdue': {'state': 'OVERDUE'}, 'paid': {'state': 'PAID'}, 'partial': {'state': 'PARTIAL'}}, sync=False,
        scope_field='student__account', title_field='number', sensitive_read=False),
    ModelSpec(
        model=m.InvoiceLine, resource='fees.invoice_line', slug='fees/invoice-lines', label='InvoiceLine',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='invoice', sensitive_read=False),
    ModelSpec(
        model=m.Instalment, resource='fees.instalment', slug='fees/instalments', label='Instalment',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='invoice', sensitive_read=False),
    ModelSpec(
        model=m.Payment, resource='fees.payment', slug='fees/payments', label='Payment',
        search_fields=['number', 'reference'], filter_fields=['invoice', 'student', 'state', 'method'],
        sensitive={}, workflow={'PENDING': ['VERIFIED', 'FAILED'], 'VERIFIED': ['REVERSED'], 'FAILED': [], 'REVERSED': []}, workflow_field='state',
        actions={'verify': {'to': 'VERIFIED', 'perm': 'approve'}, 'reverse': {'to': 'REVERSED', 'perm': 'approve'}}, tabs={}, stats={'pending': {'state': 'PENDING'}, 'verified': {'state': 'VERIFIED'}}, sync=False,
        scope_field='payer_account', title_field='number', sensitive_read=False),
    ModelSpec(
        model=m.Receipt, resource='fees.receipt', slug='fees/receipts', label='Receipt',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='number', sensitive_read=False),
    ModelSpec(
        model=m.Refund, resource='fees.refund', slug='fees/refunds', label='Refund',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'REQUESTED': ['APPROVED', 'REJECTED'], 'APPROVED': ['PAID'], 'REJECTED': [], 'PAID': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}, 'pay': {'to': 'PAID', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='payment', sensitive_read=False),
    ModelSpec(
        model=m.WriteOff, resource='fees.write_off', slug='fees/write-offs', label='WriteOff',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'REQUESTED': ['APPROVED', 'REJECTED'], 'APPROVED': [], 'REJECTED': []}, workflow_field='state',
        actions={'approve': {'to': 'APPROVED', 'perm': 'approve'}, 'reject': {'to': 'REJECTED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='invoice', sensitive_read=False),
    ModelSpec(
        model=m.PaymentDispute, resource='fees.payment_dispute', slug='fees/payment-disputes', label='PaymentDispute',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'OPEN': ['INVESTIGATING', 'REJECTED'], 'INVESTIGATING': ['RESOLVED', 'REJECTED'], 'RESOLVED': [], 'REJECTED': []}, workflow_field='state',
        actions={'resolve': {'to': 'RESOLVED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='student', sensitive_read=False),
    ModelSpec(
        model=m.LedgerAccount, resource='fees.ledger_account', slug='fees/ledger-accounts', label='LedgerAccount',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='code', sensitive_read=False),
    ModelSpec(
        model=m.JournalEntry, resource='fees.journal_entry', slug='fees/journal-entries', label='JournalEntry',
        search_fields=[], filter_fields=['source', 'date'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'lines': {'model': 'm21_fees.JournalLine', 'fk': 'entry'}}, stats={}, sync=False,
        scope_field='created_by', title_field='date', sensitive_read=False),
    ModelSpec(
        model=m.JournalLine, resource='fees.journal_line', slug='fees/journal-lines', label='JournalLine',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='entry', sensitive_read=False),
]
