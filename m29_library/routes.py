from datetime import timedelta

from django.urls import path
from django.utils import timezone
from rest_framework.response import Response

from core.audit import audit
from core.errors import ApiError, not_found
from m02_memberships.views import SchoolView

from .models import BookCopy, Fine, LibraryMember, Loan

LOAN_DAYS, FINE_PER_DAY_KOBO, MAX_RENEWALS = 14, 5000, 2


class IssueBook(SchoolView):
    perm = {"POST": "library.loan.create"}

    def post(self, request, school_id):
        copy = BookCopy.objects.filter(barcode=request.data.get("barcode")).first() or BookCopy.objects.filter(pk=request.data.get("copy")).first()
        member = LibraryMember.objects.filter(pk=request.data.get("member")).first() or LibraryMember.objects.filter(number=request.data.get("member_number")).first()
        if not copy or not member:
            raise not_found("Copy or member not found.")
        if copy.state != "AVAILABLE" or member.state != "ACTIVE":
            raise ApiError("conflict", "Copy is not available or member is blocked.", 409)
        if Fine.objects.filter(member=member, state="UNPAID").exists() and not request.data.get("override"):
            raise ApiError("conflict", "Member has unpaid fines.", 409)
        today = timezone.now().date()
        loan = Loan.objects.create(school=request.school, copy=copy, member=member, issued_on=today, due_on=today + timedelta(days=int(request.data.get("days", LOAN_DAYS))), state="ISSUED", created_by=request.user)
        copy.state = "ISSUED"
        copy.save(update_fields=["state"])
        audit("library.issued", actor=request.user, school=request.school, obj=loan)
        return Response({"loan": str(loan.pk), "due_on": loan.due_on}, status=201)


class ReturnBook(SchoolView):
    perm = {"POST": "library.loan.update"}

    def post(self, request, school_id, pk):
        loan = Loan.objects.filter(pk=pk).exclude(state="RETURNED").first()
        if not loan:
            raise not_found()
        today = timezone.now().date()
        loan.returned_on, loan.state = today, "RETURNED"
        loan.save()
        fine = None
        if today > loan.due_on:
            amt = (today - loan.due_on).days * FINE_PER_DAY_KOBO
            fine = Fine.objects.create(school=request.school, loan=loan, member=loan.member, amount_kobo=amt, reason=f"{(today - loan.due_on).days} day(s) overdue", created_by=request.user)
        state = request.data.get("condition", "AVAILABLE")
        loan.copy.state = state if state in ("AVAILABLE", "DAMAGED", "LOST") else "AVAILABLE"
        loan.copy.save(update_fields=["state"])
        from .models import Reservation
        nxt = Reservation.objects.filter(book=loan.copy.book, state="WAITING").order_by("created_at").first()
        if nxt and loan.copy.state == "AVAILABLE":
            nxt.state = "READY"
            nxt.save()
        return Response({"returned": True, "fine_kobo": fine.amount_kobo if fine else 0})


class RenewBook(SchoolView):
    perm = {"POST": "library.loan.update"}

    def post(self, request, school_id, pk):
        loan = Loan.objects.filter(pk=pk, state="ISSUED").first()
        if not loan:
            raise not_found()
        from .models import Reservation
        if loan.renewals >= MAX_RENEWALS or Reservation.objects.filter(book=loan.copy.book, state__in=["WAITING", "READY"]).exists():
            raise ApiError("conflict", "Cannot renew (limit reached or book reserved).", 409)
        loan.due_on, loan.renewals = loan.due_on + timedelta(days=LOAN_DAYS), loan.renewals + 1
        loan.save()
        return Response({"due_on": loan.due_on, "renewals": loan.renewals})


school_urlpatterns = [path("library/issue", IssueBook.as_view()), path("library/loans/<uuid:pk>/return", ReturnBook.as_view()), path("library/loans/<uuid:pk>/renew", RenewBook.as_view())]
urlpatterns = []
