import difflib
import re
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from core.audit import audit
from core.errors import ApiError, forbidden
from core.jwt import hash_token, make_access, new_refresh_token

from .models import Account, LoginEvent, RefreshSession

COMMON_PASSWORDS = {
    "password", "password1", "12345678", "123456789", "1234567890", "qwerty123", "iloveyou", "11111111",
    "00000000", "abcd1234", "password123", "admin123", "welcome1", "letmein1", "12341234", "qwertyuiop",
}


def normalize_phone(raw):
    if not raw:
        return None
    digits = re.sub(r"[^\d+]", "", raw.strip())
    if digits.startswith("+"):
        digits = digits[1:]
    if digits.startswith("00"):
        digits = digits[2:]
    if digits.startswith("234") and len(digits) == 13:
        return "+" + digits
    if digits.startswith("0") and len(digits) == 11:
        return "+234" + digits[1:]
    if len(digits) == 10 and digits[0] in "789":
        return "+234" + digits
    if 8 <= len(digits) <= 15:
        return "+" + digits  # other countries: kept as given
    raise ApiError("validation_error", "Enter a valid phone number.", fields={"phone": ["Invalid phone number."]})


def mask_phone(e164):
    local = "0" + e164[4:] if e164.startswith("+234") else e164
    return local[:3] + "****" + local[-3:]


def mask_email(email):
    name, _, dom = email.partition("@")
    return name[:1] + "***@" + dom


def validate_password(password, *, email=None, phone=None):
    errs = []
    if len(password) < 8:
        errs.append("Password must be at least 8 characters.")
    if password.isdigit():
        errs.append("Password cannot be only digits.")
    low = password.lower()
    if low in COMMON_PASSWORDS:
        errs.append("This password is too common.")
    if email and low == email.lower() or (phone and re.sub(r"\D", "", password) == re.sub(r"\D", "", phone)):
        errs.append("Password cannot be the same as your phone or email.")
    if errs:
        raise ApiError("validation_error", "Password is not strong enough.", fields={"password": errs})


def _norm_name(n):
    return re.sub(r"\s+", " ", n.strip().lower())


def find_duplicates(full_name, email, phone):
    if email and Account.objects.filter(email=email.lower()).exists():
        raise ApiError("conflict", "An account with this email already exists.", 409,
                       fields={"email": ["Already registered."]}, extra={"code_detail": "identifier_exists"})
    if phone and Account.objects.filter(phone=phone).exists():
        raise ApiError("conflict", "An account with this phone number already exists.", 409,
                       fields={"phone": ["Already registered."]}, extra={"code_detail": "identifier_exists"})
    hits = []
    target = _norm_name(full_name)
    last = target.split(" ")[-1] if target else ""
    for acc in Account.objects.filter(full_name__icontains=last)[:300] if last else []:
        ratio = difflib.SequenceMatcher(None, target, _norm_name(acc.full_name)).ratio()
        suffix = bool(phone and acc.phone and acc.phone[-6:] == phone[-6:])
        if ratio >= 0.92 or (ratio >= 0.8 and suffix):
            hint = mask_phone(acc.phone) if acc.phone else (mask_email(acc.email) if acc.email else "")
            hits.append({"hint": hint, "name_similarity": round(ratio, 2)})
    return hits[:5]


@transaction.atomic
def register_account(*, full_name, password, email=None, phone=None, address="", account_type="person", confirm_not_duplicate=False):
    email = (email or "").strip().lower() or None
    phone = normalize_phone(phone)
    if not phone:
        raise ApiError("validation_error", "A phone number is required.", fields={"phone": ["Required."]})
    if not (address or "").strip():
        raise ApiError("validation_error", "An address is required.", fields={"address": ["Required."]})
    if account_type not in ("person", "teacher"):
        raise ApiError("validation_error", "Invalid account type.", fields={"account_type": ["Invalid."]})
    validate_password(password, email=email, phone=phone)
    hits = find_duplicates(full_name, email, phone)
    if hits and not confirm_not_duplicate:
        raise ApiError("conflict", "A similar account may already exist.", 409,
                       extra={"code_detail": "possible_duplicate", "matches": hits})
    acc = Account.objects.create_account(full_name.strip(), password, email=email, phone=phone, account_type=account_type,
                                         address=address.strip())
    audit("account.registered", actor=acc, scope="platform", obj=acc, after={"member_number": acc.member_number,
          "possible_duplicate_confirmed": bool(hits)})
    return acc


def issue_tokens(account, *, device="", ip=None, family=None):
    raw = new_refresh_token()
    sess = RefreshSession.objects.create(
        account=account, token_hash=hash_token(raw), device=device[:255], ip=ip, family=family or __import__("uuid").uuid4(),
        expires_at=timezone.now() + settings.JWT_REFRESH_TTL)
    return {"access": make_access(account.pk, sess.pk), "refresh": raw, "expires_in": int(settings.JWT_ACCESS_TTL.total_seconds())}


def login(identifier, password, *, device="", ip=None):
    ident = (identifier or "").strip()
    acc = None
    if "@" in ident:
        acc = Account.objects.filter(email=ident.lower()).first()
    else:
        try:
            acc = Account.objects.filter(phone=normalize_phone(ident)).first()
        except ApiError:
            acc = None
    now = timezone.now()
    if acc and acc.locked_until and acc.locked_until > now:
        LoginEvent.objects.create(account=acc, identifier=ident, success=False, reason="locked", ip=ip, device=device[:255])
        raise ApiError("locked", "Too many failed attempts. Try again later.", 423,
                       extra={"retry_after_seconds": int((acc.locked_until - now).total_seconds())})
    if not acc or not acc.check_password(password or ""):
        if acc:
            acc.failed_attempts += 1
            if acc.failed_attempts >= settings.LOGIN_MAX_ATTEMPTS:
                acc.locked_until = now + timedelta(minutes=settings.LOGIN_LOCK_MINUTES)
                acc.failed_attempts = 0
            acc.save(update_fields=["failed_attempts", "locked_until"])
        LoginEvent.objects.create(account=acc, identifier=ident, success=False, reason="bad_credentials", ip=ip, device=device[:255])
        raise ApiError("unauthenticated", "Incorrect login details.", 401)
    if acc.status in ("SUSPENDED", "ARCHIVED"):
        LoginEvent.objects.create(account=acc, identifier=ident, success=False, reason="suspended", ip=ip, device=device[:255])
        raise forbidden("This account is suspended. Contact the platform owner.")
    acc.failed_attempts, acc.locked_until, acc.last_login = 0, None, now
    acc.save(update_fields=["failed_attempts", "locked_until", "last_login"])
    LoginEvent.objects.create(account=acc, identifier=ident, success=True, ip=ip, device=device[:255])
    return acc


def refresh(raw_token, *, device="", ip=None):
    sess = RefreshSession.objects.filter(token_hash=hash_token(raw_token or "")).select_related("account").first()
    if not sess:
        raise ApiError("unauthenticated", "Invalid refresh token.", 401)
    if sess.revoked_at or sess.rotated_at:  # reuse of a rotated token => revoke whole family
        RefreshSession.objects.filter(family=sess.family, revoked_at__isnull=True).update(revoked_at=timezone.now())
        raise ApiError("unauthenticated", "Session ended. Please log in again.", 401)
    if sess.expires_at < timezone.now() or sess.account.status in ("SUSPENDED", "ARCHIVED"):
        raise ApiError("unauthenticated", "Session expired.", 401)
    sess.rotated_at = timezone.now()
    sess.revoked_at = timezone.now()
    sess.save(update_fields=["rotated_at", "revoked_at"])
    return sess.account, issue_tokens(sess.account, device=device or sess.device, ip=ip, family=sess.family)


def revoke_all_sessions(account):
    RefreshSession.objects.filter(account=account, revoked_at__isnull=True).update(revoked_at=timezone.now())
