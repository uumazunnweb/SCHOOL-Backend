# GENERATED
from core.registry import ModelSpec

from . import gen_models as m

SPECS = [
    ModelSpec(
        model=m.BookCategory, resource='library.book_category', slug='library/book-categories', label='BookCategory',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='name', sensitive_read=False),
    ModelSpec(
        model=m.Book, resource='library.book', slug='library/books', label='Book',
        search_fields=['title', 'author', 'isbn'], filter_fields=['category', 'language', 'is_digital'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'copies': {'model': 'm29_library.BookCopy', 'fk': 'book'}}, stats={'digital': {'is_digital': True}}, sync=False,
        scope_field='created_by', title_field='title', sensitive_read=False),
    ModelSpec(
        model=m.BookCopy, resource='library.book_copy', slug='library/book-copies', label='BookCopy',
        search_fields=['barcode'], filter_fields=['book', 'state'],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={}, stats={'available': {'state': 'AVAILABLE'}, 'issued': {'state': 'ISSUED'}}, sync=False,
        scope_field='created_by', title_field='book', sensitive_read=False),
    ModelSpec(
        model=m.LibraryMember, resource='library.library_member', slug='library/library-members', label='LibraryMember',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={}, workflow_field='state',
        actions={}, tabs={'loans': {'model': 'm29_library.Loan', 'fk': 'member'}}, stats={}, sync=False,
        scope_field='created_by', title_field='number', sensitive_read=False),
    ModelSpec(
        model=m.Loan, resource='library.loan', slug='library/loans', label='Loan',
        search_fields=[], filter_fields=['member', 'copy', 'state'],
        sensitive={}, workflow={'ISSUED': ['RETURNED', 'OVERDUE', 'LOST'], 'OVERDUE': ['RETURNED', 'LOST'], 'RETURNED': [], 'LOST': []}, workflow_field='state',
        actions={}, tabs={}, stats={'overdue': {'state': 'OVERDUE'}, 'issued': {'state': 'ISSUED'}}, sync=False,
        scope_field='created_by', title_field='copy', sensitive_read=False),
    ModelSpec(
        model=m.Reservation, resource='library.reservation', slug='library/reservations', label='Reservation',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'WAITING': ['READY', 'CANCELLED'], 'READY': ['FULFILLED', 'CANCELLED'], 'FULFILLED': [], 'CANCELLED': []}, workflow_field='state',
        actions={}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='book', sensitive_read=False),
    ModelSpec(
        model=m.Fine, resource='library.fine', slug='library/fines', label='Fine',
        search_fields=[], filter_fields=[],
        sensitive={}, workflow={'UNPAID': ['PAID', 'WAIVED'], 'PAID': [], 'WAIVED': []}, workflow_field='state',
        actions={'waive': {'to': 'WAIVED', 'perm': 'approve'}}, tabs={}, stats={}, sync=False,
        scope_field='created_by', title_field='loan', sensitive_read=False),
]
