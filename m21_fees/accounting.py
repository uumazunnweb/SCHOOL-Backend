"""Accounting engine: double-entry posting. Fees, Sales and PTA income use SEPARATE ledger accounts."""
from django.db import transaction
from django.utils import timezone

from core.errors import ApiError

DEFAULT_ACCOUNTS = [("1000", "Cash & Bank", "ASSET", "core"), ("1100", "Fees Receivable", "ASSET", "fees"), ("1200", "Inventory", "ASSET", "inventory"),
                    ("2000", "Refunds Payable", "LIABILITY", "fees"), ("4000", "Fee Income", "INCOME", "fees"), ("4100", "Sales Income", "INCOME", "sales"),
                    ("4200", "PTA Contributions", "INCOME", "community"), ("5000", "Cost of Goods Sold", "EXPENSE", "sales"), ("5100", "Salaries", "EXPENSE", "payroll"),
                    ("5200", "Write-offs", "EXPENSE", "fees"), ("3000", "Equity", "EQUITY", "core")]


def account(school, code):
    from .models import LedgerAccount
    acc = LedgerAccount.objects.filter(code=code).first()
    if not acc:
        for c, n, k, m in DEFAULT_ACCOUNTS:
            LedgerAccount.objects.get_or_create(school=school, code=c, defaults={"name": n, "kind": k, "module": m})
        acc = LedgerAccount.objects.get(code=code)
    return acc


@transaction.atomic
def post(school, memo, lines, source="", source_id="", date=None, user=None):
    """lines: [(account_code, debit_kobo, credit_kobo)]. Must balance."""
    from .models import JournalEntry, JournalLine
    deb, cred = sum(l[1] for l in lines), sum(l[2] for l in lines)
    if deb != cred or deb <= 0:
        raise ApiError("validation_error", f"Unbalanced journal entry (debit {deb} != credit {cred}).")
    e = JournalEntry.objects.create(school=school, date=date or timezone.now().date(), memo=memo[:200], source=source, source_id=str(source_id), balanced=True, created_by=user)
    for code, d, c in lines:
        JournalLine.objects.create(school=school, entry=e, account=account(school, code), debit_kobo=d, credit_kobo=c, created_by=user)
    return e
