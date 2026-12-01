"""Auto-generated immutable numbers. Pure helpers are Django-free so they can be unit tested anywhere."""
import re
import secrets

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # Crockford base32
CHECK = ALPHABET + "*~$=U"


def encode_b32(value: int, length: int) -> str:
    out = []
    for _ in range(length):
        out.append(ALPHABET[value % 32])
        value //= 32
    return "".join(reversed(out))


def check_char(value: int) -> str:
    return CHECK[value % 37]


def random_code(length: int = 8) -> str:
    value = secrets.randbits(5 * length)
    return encode_b32(value, length) + check_char(value)


def valid_code(code: str) -> bool:
    body, chk = code[:-1], code[-1:]
    if len(body) < 1 or any(ch not in ALPHABET for ch in body):
        return False
    value = 0
    for ch in body:
        value = value * 32 + ALPHABET.index(ch)
    return check_char(value) == chk


def member_number(prefix: str) -> str:
    return f"{prefix}-M-{random_code(8)}"


def school_number(prefix: str) -> str:
    return f"{prefix}-S-{random_code(8)}"


def school_code_candidates(name: str):
    words = [w for w in re.split(r"[^A-Za-z]+", name.upper()) if w and w not in {"AND", "OF", "THE", "SCHOOL", "ISLAMIYYA", "ISLAMIYYAH"}]
    base = "".join(w[0] for w in words)[:5]
    if len(base) < 3:
        base = ("".join(words) + "XXX")[:3] if words else "SCH"
    yield base
    for i in range(1, 40):
        yield (base[:4] + chr(64 + i)) if len(base) >= 4 else (base + chr(64 + i))
    while True:
        yield "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(4))


DEFAULT_FORMATS = {
    "student_id": ("STU-{RAND8}", 0, False),
    "admission_no": ("{CODE}/ADM/{YYYY}/{SEQ}", 6, True),
    "application_no": ("APP-{YYYY}-{SEQ}", 6, True),
    "staff_no": ("{CODE}/STF/{YYYY}/{SEQ}", 5, True),
    "receipt": ("RCT-{YYYY}-{SEQ}", 6, True),
    "invoice": ("INV-{YYYY}-{SEQ}", 6, True),
    "payment": ("PAY-{YYYY}-{SEQ}", 6, True),
    "request": ("REQ-{YYYY}-{SEQ}", 5, True),
    "case": ("DSW-{YYYY}-{SEQ}", 4, True),
    "certificate": ("CERT-{YYYY}-{SEQ}", 6, True),
    "document": ("DOC-{YYYY}-{SEQ}", 6, True),
    "transcript": ("TRN-{YYYY}-{SEQ}", 5, True),
    "report_card": ("RPT-{YYYY}-{SEQ}", 6, True),
    "payslip": ("PSL-{YYYY}-{SEQ}", 6, True),
    "asset": ("AST-{SEQ}", 5, False),
    "event": ("EVT-{YYYY}-{SEQ}", 4, True),
    "library_member": ("LIB-{SEQ}", 5, False),
    "sale": ("SAL-{YYYY}-{SEQ}", 6, True),
    "purchase": ("PUR-{YYYY}-{SEQ}", 5, True),
    "trip": ("TRP-{YYYY}-{SEQ}", 6, True),
    "ticket": ("TKT-{YYYY}-{SEQ}", 5, True),
}


def render_pattern(pattern: str, *, code: str, year: int, seq: int, padding: int) -> str:
    return (pattern.replace("{CODE}", code).replace("{YYYY}", str(year)).replace("{YY}", str(year)[-2:])
            .replace("{SEQ}", str(seq).zfill(padding)).replace("{RAND8}", random_code(8)[:8]))


def next_number(school, key: str, year: int | None = None) -> str:
    """Transaction-safe per-school counter."""
    from django.db import transaction
    from django.utils import timezone

    from .models import NumberCounter, NumberFormat
    year = year or timezone.now().year
    default = DEFAULT_FORMATS.get(key, ("{YYYY}-{SEQ}", 6, True))
    with transaction.atomic():
        fmt, _ = NumberFormat.objects.get_or_create(
            school=school, key=key, defaults={"pattern": default[0], "padding": default[1], "reset_yearly": default[2]})
        counter_year = year if fmt.reset_yearly else 0
        counter, _ = NumberCounter.objects.select_for_update().get_or_create(school=school, key=key, year=counter_year)
        counter.value += 1
        counter.save(update_fields=["value"])
    return render_pattern(fmt.pattern, code=school.code, year=year, seq=counter.value, padding=fmt.padding)
