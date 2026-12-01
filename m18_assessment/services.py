"""Score entry: every input method (typed, voice, Excel, OCR rows, LMS quiz, import) ends in the same
propose -> validate -> confirm -> write path. Nothing is written from voice/OCR/Excel without confirmation."""
import csv
import io
from decimal import Decimal as D

from django.db import transaction

from core.audit import audit
from core.errors import ApiError
from m19_results import engine, understanding

STATUS_MAP = {"ABSENT": "ABSENT", "EXEMPT": "EXEMPT", "MISSING": "MISSING", "NOT_SUBMITTED": "NOT_SUBMITTED", "OK": "OK"}


def roster_for(assessment):
    from m08_students.models import Student
    qs = Student.objects.filter(current_class_id=assessment.school_class_id).exclude(lifecycle__in=["WITHDRAWN", "TRANSFERRED", "GRADUATED"])
    return [{"id": str(s.pk), "name": f"{s.first_name} {s.other_names} {s.last_name}".replace("  ", " ").strip(),
             "admission_no": s.admission_no} for s in qs.order_by("last_name", "first_name")]


def locked_sheet_for(assessment):
    from m19_results.models import ResultSheet
    return ResultSheet.objects.filter(school_class_id=assessment.school_class_id, subject_id=assessment.subject_id,
                                      term_id=assessment.term_id, state__in=["LOCKED", "PUBLISHED"]).first()


def validate_entry(assessment, raw, status):
    issues = []
    if status == "OK":
        if raw is None:
            issues.append({"code": "missing_value", "message": "Score value missing."})
        else:
            if raw < 0:
                issues.append({"code": "negative", "message": "Score cannot be negative."})
            if raw > assessment.max_score:
                issues.append({"code": "above_max", "message": f"{raw} is above the maximum {assessment.max_score}."})
    return issues


@transaction.atomic
def write_scores(assessment, entries, user, method="MANUAL", allow_replace=False):
    """entries: [{student_id, raw, status, note}]. Returns {applied, skipped, replaced_needing_confirmation}."""
    from m08_students.models import Student

    from .models import ScoreEntry
    if assessment.state == "CLOSED":
        raise ApiError("locked", "This assessment is closed.", 423)
    sheet = locked_sheet_for(assessment)
    if sheet:
        raise ApiError("locked", "Results for this class/subject/term are locked. Use a correction request.", 423)
    applied, skipped, needs_confirm = [], [], []
    valid_ids = set(map(str, Student.objects.filter(current_class_id=assessment.school_class_id).values_list("id", flat=True)))
    for e in entries:
        sid, status = str(e.get("student_id") or ""), STATUS_MAP.get(e.get("status", "OK"), "OK")
        raw = None if e.get("raw") is None else D(str(e["raw"]))
        if sid not in valid_ids:
            skipped.append({"student_id": sid, "reason": "not_enrolled_in_class"})
            continue
        problems = validate_entry(assessment, raw, status)
        if problems:
            skipped.append({"student_id": sid, "reason": problems[0]["code"], "message": problems[0]["message"]})
            continue
        existing = ScoreEntry.objects.filter(assessment=assessment, student_id=sid).first()
        if existing and (existing.raw != raw or existing.score_status != status) and not allow_replace:
            needs_confirm.append({"student_id": sid, "current": None if existing.raw is None else str(existing.raw),
                                  "current_status": existing.score_status, "new": None if raw is None else str(raw), "new_status": status})
            continue
        before = None
        if existing:
            before = {"raw": None if existing.raw is None else str(existing.raw), "status": existing.score_status}
            existing.raw, existing.score_status, existing.method, existing.entered_by = (raw if status == "OK" else None), status, method, user
            existing.note = e.get("note", existing.note)
            existing.save()
            obj = existing
        else:
            obj = ScoreEntry.objects.create(school=assessment.school, assessment=assessment, student_id=sid, raw=raw if status == "OK" else None,
                                            score_status=status, method=method, note=e.get("note", ""), entered_by=user, created_by=user)
        audit("score.entered" if not before else "score.changed", actor=user, school=assessment.school_id, obj=obj,
              before=before, after={"raw": None if raw is None else str(raw), "status": status},
              reason=f"method={method}")
        applied.append(sid)
    if applied and assessment.state in ("DRAFT", "OPEN"):
        assessment.state = "SCORES_ENTERED"
        assessment.save(update_fields=["state"])
    return {"applied": len(applied), "skipped": skipped, "needs_confirmation": needs_confirm}


def propose_from_text(assessment, text, start=0):
    roster = roster_for(assessment)
    result = understanding.parse_scores(text, roster, max_score=D(str(assessment.max_score)) if assessment.max_score else None, sequential_start=start)
    from .models import ScoreEntry
    existing = {str(s.student_id): s for s in ScoreEntry.objects.filter(assessment=assessment)}
    for e in result["entries"]:
        cur = existing.get(e["student_id"] or "")
        if cur and e["status"] == "OK" and cur.raw is not None and (e["raw"] is None or D(str(e["raw"])) != cur.raw):
            e["replaces"] = str(cur.raw)
    return {**result, "assessment_max": str(assessment.max_score), "roster_size": len(roster),
            "confirmation_text_en": understanding.confirmation_text(result, "en"), "confirmation_text_ha": understanding.confirmation_text(result, "ha")}


def propose_from_rows(assessment, rows, name_key="name", id_key="admission_no", score_key="score"):
    """Excel / OCR rows -> proposal. Matching by admission number first, then exact name; never fuzzy-applied."""
    roster = roster_for(assessment)
    by_adm = {r["admission_no"].lower(): r for r in roster if r["admission_no"]}
    entries, issues = [], []
    for i, row in enumerate(rows):
        adm = str(row.get(id_key) or "").strip().lower()
        name = str(row.get(name_key) or "").strip()
        raw_score = row.get(score_key)
        e = {"student_id": None, "matched_name": None, "name_heard": name or adm, "raw": None, "denominator": None, "status": "OK", "issues": [], "candidates": [], "suggestions": [], "row": i + 1}
        match = by_adm.get(adm)
        if not match and name:
            ms, sg = understanding._match_roster(understanding.norm(name).split(), roster)
            if len(ms) == 1:
                match = ms[0]
            elif len(ms) > 1:
                e["candidates"] = ms
                e["issues"].append({"code": "ambiguous_name", "message": f"{len(ms)} students match '{name}'."})
            else:
                e["suggestions"] = sg
        if match:
            e["student_id"], e["matched_name"] = match["id"], match["name"]
        elif not e["issues"]:
            e["issues"].append({"code": "unknown_student", "message": f"No student matches row {i + 1}."})
        sv = str(raw_score).strip() if raw_score is not None else ""
        if sv.upper() in ("AB", "ABSENT"):
            e["status"] = "ABSENT"
        elif sv == "":
            e["status"], e["issues"] = "MISSING", e["issues"] + [{"code": "missing_value", "message": "Empty score."}]
        else:
            try:
                e["raw"] = float(sv)
                if e["raw"] > float(assessment.max_score):
                    e["issues"].append({"code": "above_max", "message": f"{sv} is above the maximum {assessment.max_score}."})
            except ValueError:
                e["issues"].append({"code": "not_a_number", "message": f"'{sv}' is not a number."})
        entries.append(e)
    return {"entries": entries, "issues": issues, "needs_confirmation": True, "ready": all(not e["issues"] and e["student_id"] for e in entries)}


def rows_from_upload(upload):
    """xlsx or csv -> (rows, columns). First non-empty row is the header."""
    name = upload.name.lower()
    data = upload.read()
    if name.endswith(".csv"):
        text = data.decode("utf-8-sig", errors="replace")
        reader = list(csv.reader(io.StringIO(text)))
    elif name.endswith((".xlsx", ".xlsm")):
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        reader = [["" if c is None else str(c) for c in r] for r in wb.active.iter_rows(values_only=True)]
    else:
        raise ApiError("validation_error", "Upload a .xlsx or .csv file.", fields={"file": ["Unsupported."]})
    reader = [r for r in reader if any(str(c).strip() for c in r)]
    if len(reader) < 2:
        raise ApiError("validation_error", "The file has no data rows.")
    header = [str(h).strip() for h in reader[0]]
    return [dict(zip(header, r)) for r in reader[1:]], header


def detect_columns(header):
    low = {h: h.lower() for h in header}
    name = next((h for h, l in low.items() if "name" in l), None)
    adm = next((h for h, l in low.items() if "adm" in l or l in ("id", "student id", "student_id", "reg no")), None)
    score = next((h for h, l in low.items() if "score" in l or "mark" in l or l in ("ca", "exam", "test")), None)
    return {"name": name, "id": adm, "score": score}
