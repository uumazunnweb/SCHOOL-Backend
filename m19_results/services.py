"""Result compilation pipeline:
Raw scores -> Validation -> Normalisation -> CA/Exam -> Total -> Grade -> GPA -> Average -> Ranking
-> Preview -> Submit -> HOD review -> Approve -> Lock -> Publish. Teachers never calculate."""
from collections import defaultdict
from decimal import Decimal as D

from django.db import transaction
from django.utils import timezone

from core.audit import audit
from core.errors import ApiError
from core.notify import notify
from core.workflow import StateMachine

from . import engine
from .models import (
    FROZEN,
    SHEET_WORKFLOW,
    CalculationLog,
    ResultCorrection,
    ResultReview,
    ResultSheet,
    SubjectResult,
    TermResult,
)

SM = StateMachine("result_sheet", SHEET_WORKFLOW)


# ---------------------------------------------------------------- rule resolution
def resolve_rule(school_class, subject):
    from .models import ResultRule
    cands = list(ResultRule.objects.filter(is_active=True))
    def pick(f):
        m = [r for r in cands if f(r)]
        return sorted(m, key=lambda r: r.created_at, reverse=True)[0] if m else None
    return (pick(lambda r: r.subject_id == subject.pk and r.school_class_id == school_class.pk)
            or pick(lambda r: r.subject_id == subject.pk and not r.school_class_id)
            or (subject.result_rule if subject.result_rule_id and subject.result_rule.is_active else None)
            or pick(lambda r: r.school_class_id == school_class.pk and not r.subject_id)
            or pick(lambda r: school_class.level_id and r.level_id == school_class.level_id and not r.subject_id)
            or pick(lambda r: not r.subject_id and not r.school_class_id and not r.level_id))


def structure_of(rule):
    cfg = dict(rule.config or {})
    cfg.setdefault("version", rule.version or "1.0")
    if rule.grading_system_id and not cfg.get("bands"):
        cfg["bands"] = rule.grading_system.bands or engine.DEFAULT_BANDS
        cfg.setdefault("gpa_enabled", rule.grading_system.gpa_enabled)
    return engine.Structure.from_dict(cfg)


def get_or_create_sheet(school, school_class, subject, term, user=None):
    sheet, created = ResultSheet.objects.get_or_create(school=school, school_class=school_class, subject=subject, term=term,
                                                       defaults={"created_by": user})
    if created or not sheet.rule_id:
        rule = resolve_rule(school_class, subject)
        if rule and sheet.state not in FROZEN:
            sheet.rule, sheet.rule_snapshot = rule, structure_of(rule).to_dict()
            sheet.save()
    return sheet, created


def roster(sheet):
    from m08_students.models import Student
    return list(Student.objects.filter(current_class_id=sheet.school_class_id).exclude(
        lifecycle__in=["WITHDRAWN", "TRANSFERRED", "GRADUATED"]).order_by("last_name", "first_name"))


# ---------------------------------------------------------------- gather raw scores
def collect_scores(sheet, structure, students):
    """Maps assessments (by component_key) to engine component keys. Several assessments for one component are
    averaged as percentages and scaled to the component's maximum."""
    from m18_assessment.models import Assessment, ScoreEntry
    assessments = list(Assessment.objects.filter(school_class_id=sheet.school_class_id, subject_id=sheet.subject_id,
                                                 term_id=sheet.term_id).exclude(status="ARCHIVED"))
    by_comp = defaultdict(list)
    for a in assessments:
        if a.component_key:
            by_comp[a.component_key].append(a)
    entries = defaultdict(dict)
    for e in ScoreEntry.objects.filter(assessment__in=assessments):
        entries[(str(e.student_id), e.assessment_id)] = e
    out, config_issues = {}, []
    for c in structure.components:
        if c.key not in by_comp:
            config_issues.append({"code": "no_assessment", "component": c.key, "message": f"No assessment is linked to component '{c.name}'."})
    for s in students:
        sc = {}
        for c in structure.components:
            lst = by_comp.get(c.key, [])
            if not lst:
                sc[c.key] = None
                continue
            parts, status = [], "OK"
            for a in lst:
                e = entries.get((str(s.pk), a.pk))
                if e is None:
                    status = "MISSING"
                elif e.score_status != "OK":
                    status = e.score_status
                elif e.raw is None:
                    status = "MISSING"
                else:
                    parts.append((e.raw, a.max_score))
            if status != "OK" or not parts:
                sc[c.key] = {"status": status if status != "OK" else "MISSING", "raw": None}
            elif len(parts) == 1 and lst[0].max_score == c.max_score:
                sc[c.key] = {"status": "OK", "raw": parts[0][0]}
            else:
                avg = sum(D(r) / D(m) for r, m in parts) / len(parts)
                sc[c.key] = {"status": "OK", "raw": avg * c.max_score}
        out[str(s.pk)] = sc
    return out, config_issues


def _json_scores(sc):
    return {k: (None if v is None else {"status": v["status"], "raw": None if v["raw"] is None else str(v["raw"])}) for k, v in sc.items()}


# ---------------------------------------------------------------- compile
def compile_sheet(sheet, user, *, preview=False, reason="compile"):
    if sheet.state in FROZEN:
        raise ApiError("locked", "This sheet is locked. Use a correction request.", 423)
    if not sheet.rule_id:
        rule = resolve_rule(sheet.school_class, sheet.subject)
        if not rule:
            raise ApiError("validation_error", "No result rule is configured for this class/subject.", fields={"rule": ["Required."]})
        sheet.rule, sheet.rule_snapshot = rule, structure_of(rule).to_dict()
    structure = engine.Structure.from_dict(sheet.rule_snapshot) if sheet.rule_snapshot else structure_of(sheet.rule)
    cfg_issues = engine.validate_structure(structure)
    students = roster(sheet)
    raw, link_issues = collect_scores(sheet, structure, students)
    results, issues = [], list(cfg_issues) + link_issues
    for s in students:
        scores = {k: (None if v is None else {"status": v["status"], "raw": v["raw"]}) for k, v in raw[str(s.pk)].items()}
        calc = engine.calculate_subject(structure, scores)
        for i in calc["issues"]:
            issues.append({**i, "student_id": str(s.pk), "student": f"{s.first_name} {s.last_name}"})
        results.append((s, scores, calc))
    totals = [D(c["total"]) for _, _, c in results if c["total"] is not None]
    stats = {**engine.class_stats(totals), "students": len(students), "complete": len(totals), "incomplete": len(students) - len(totals),
             "issues": len(issues)}
    if preview:
        return {"preview": True, "stats": stats, "issues": issues, "rows": [
            {"student_id": str(s.pk), "name": f"{s.first_name} {s.last_name}", "ca": c["ca"], "exam": c["exam"], "total": c["total"],
             "grade": c["grade"], "complete": c["complete"], "components": c["components"]} for s, _, c in results]}
    with transaction.atomic():
        sheet.calc_version += 1
        for s, scores, calc in results:
            sr, _ = SubjectResult.objects.get_or_create(school=sheet.school, sheet=sheet, student=s, defaults={
                "school_class": sheet.school_class, "subject": sheet.subject, "term": sheet.term, "created_by": user})
            sr.scores, sr.calc = _json_scores(scores), calc
            sr.ca = D(calc["ca"]) if calc["ca"] is not None else None
            sr.exam = D(calc["exam"]) if calc["exam"] is not None else None
            sr.total = D(calc["total"]) if calc["total"] is not None else None
            sr.grade, sr.remark = calc["grade"] or "", calc["remark"] or ""
            sr.grade_point = D(calc["grade_point"]) if calc["grade_point"] is not None else None
            sr.complete, sr.passed, sr.calc_version, sr.rule_version = calc["complete"], calc["passed"], sheet.calc_version, structure.version
            sr._allow_frozen_write = False
            sr.save()
            CalculationLog.objects.create(school=sheet.school, sheet=sheet, student=s, subject=sheet.subject, term=sheet.term,
                                          rule_version=structure.version, calc_version=sheet.calc_version,
                                          inputs=_json_scores(scores), output={k: v for k, v in calc.items() if k != "snapshot"},
                                          reason=reason, created_by=user)
        sheet.summary = stats
        if sheet.state in ("DRAFT", "SCORES_ENTERING", "VALIDATION_PENDING", "CALCULATED"):
            sheet.state = "CALCULATED"
        sheet.save()
        audit("result.compiled", actor=user, school=sheet.school_id, obj=sheet, after=stats, reason=reason)
    return {"preview": False, "stats": stats, "issues": issues, "state": sheet.state, "calc_version": sheet.calc_version}


def sheet_issues(sheet):
    structure = engine.Structure.from_dict(sheet.rule_snapshot) if sheet.rule_snapshot else None
    if not structure:
        return [{"code": "no_rule", "message": "No rule configured."}]
    raw, link = collect_scores(sheet, structure, roster(sheet))
    issues = engine.validate_structure(structure) + link
    for s in roster(sheet):
        for i in engine.validate_scores(structure, {k: v for k, v in raw[str(s.pk)].items() if v is not None}):
            issues.append({**i, "student_id": str(s.pk), "student": f"{s.first_name} {s.last_name}"})
    return issues


# ---------------------------------------------------------------- workflow
def submit(sheet, user):
    if sheet.state not in ("CALCULATED", "VALIDATION_PENDING"):
        raise ApiError("conflict", "Compile the sheet first.", 409)
    incomplete = SubjectResult.objects.filter(sheet=sheet, complete=False).count()
    if incomplete:
        raise ApiError("validation_error", f"{incomplete} student(s) have incomplete results. Fix missing scores first.",
                       extra={"incomplete": incomplete, "issues": sheet_issues(sheet)[:50]})
    SM.apply(sheet, "SUBMITTED", field="state", user=user, extra={"submitted_by": user, "submitted_at": timezone.now()})
    ResultReview.objects.create(school=sheet.school, sheet=sheet, reviewer=user, decision="SUBMITTED", created_by=user)
    return sheet


def start_review(sheet, user):
    SM.apply(sheet, "UNDER_REVIEW", field="state", user=user)
    return sheet


def review(sheet, user, decision, note=""):
    if sheet.state == "SUBMITTED":
        SM.apply(sheet, "UNDER_REVIEW", field="state", user=user, save=True)
    if decision == "approve":
        SM.apply(sheet, "APPROVED", field="state", user=user, extra={"approved_by": user, "approved_at": timezone.now()}, reason=note)
    elif decision == "return":
        SM.apply(sheet, "SCORES_ENTERING", field="state", user=user, reason=note)
    else:
        raise ApiError("validation_error", "decision must be approve or return.")
    ResultReview.objects.create(school=sheet.school, sheet=sheet, reviewer=user, decision="APPROVED" if decision == "approve" else "RETURNED", note=note, created_by=user)
    return sheet


def lock(sheet, user):
    if SubjectResult.objects.filter(sheet=sheet, complete=False).exists():
        raise ApiError("validation_error", "Cannot lock a sheet with incomplete results.")
    SM.apply(sheet, "LOCKED", field="state", user=user, extra={"locked_at": timezone.now()})
    return sheet


def publish(sheet, user):
    SM.apply(sheet, "PUBLISHED", field="state", user=user, extra={"published_at": timezone.now()})
    return sheet


# ---------------------------------------------------------------- class / term compilation
def compile_term(school_class, term, user, *, ranking_mode=None, scope="class"):
    """Aggregates all subject results of a class for a term into TermResult rows (overall, average, GPA, position)."""
    sheets = list(ResultSheet.objects.filter(school_class=school_class, term=term))
    if not sheets:
        raise ApiError("validation_error", "No result sheets exist for this class and term.")
    structure = engine.Structure.from_dict(sheets[0].rule_snapshot) if sheets[0].rule_snapshot else None
    if not structure:
        raise ApiError("validation_error", "Sheets have no rule configured.")
    mode = ranking_mode or structure.ranking_mode
    credits = {str(s.subject_id): D(str(s.subject.credit or 1)) for s in sheets}
    per_student = defaultdict(list)
    for sr in SubjectResult.objects.filter(sheet__in=sheets).select_related("subject"):
        per_student[str(sr.student_id)].append({"subject": str(sr.subject_id), "subject_name": sr.subject.name,
                                                "total": None if sr.total is None else str(sr.total), "grade": sr.grade,
                                                "grade_point": None if sr.grade_point is None else str(sr.grade_point), "sheet_state": sr.sheet.state if hasattr(sr, "sheet") else ""})
    rows = {}
    for sid, subs in per_student.items():
        rows[sid] = engine.calculate_overall(subs, structure, credits)
        rows[sid]["subjects_detail"] = subs
    expected = len(sheets)
    ranks = engine.rank([(sid, D(r["average"]) if r["average"] and r["complete"] and r["subjects"] == expected else None) for sid, r in rows.items()], mode)
    out = []
    with transaction.atomic():
        for sid, r in rows.items():
            tr, _ = TermResult.objects.get_or_create(school=school_class.school, student_id=sid, term=term, defaults={"school_class": school_class, "created_by": user})
            if tr.published and not user:
                continue
            tr.school_class, tr.subjects = school_class, r["subjects_detail"]
            tr.total = D(r["total"]) if r["total"] else None
            tr.average = D(r["average"]) if r["average"] else None
            tr.gpa = D(r["gpa"]) if r["gpa"] else None
            tr.subjects_count, tr.passed_count, tr.failed_count = r["subjects"], r["passed"], r["failed"]
            tr.complete = bool(r["complete"] and r["subjects"] == expected)
            tr.position, tr.class_size = ranks.get(sid), len(rows)
            tr.snapshot = {"ranking_mode": mode, "rule_version": structure.version, "scope": scope, "expected_subjects": expected}
            tr.save()
            out.append(tr)
        audit("result.term_compiled", actor=user, school=school_class.school_id, obj=school_class, after={"term": str(term.pk), "students": len(out)})
    return out


def compile_class(school_class, term, user, only_lockable=False):
    """'Compile all': every subject sheet of the class, then the term results."""
    summary = []
    for sh in ResultSheet.objects.filter(school_class=school_class, term=term):
        if sh.state in FROZEN:
            summary.append({"subject": sh.subject.name, "state": sh.state, "skipped": "locked"})
            continue
        res = compile_sheet(sh, user)
        summary.append({"subject": sh.subject.name, "state": res["state"], "stats": res["stats"], "issues": len(res["issues"])})
    terms = compile_term(school_class, term, user)
    return {"sheets": summary, "students": len(terms), "complete": sum(1 for t in terms if t.complete)}


def publish_class(school_class, term, user):
    """Publish locked sheets -> parent/student portals; notify linked guardians."""
    from m09_family.models import StudentGuardian
    published = 0
    for sh in ResultSheet.objects.filter(school_class=school_class, term=term, state="LOCKED"):
        publish(sh, user)
        published += 1
    TermResult.objects.filter(school_class=school_class, term=term, complete=True).update(published=True)
    for tr in TermResult.objects.filter(school_class=school_class, term=term, published=True).select_related("student"):
        for g in StudentGuardian.objects.filter(student=tr.student, state="LINKED").select_related("guardian_account"):
            if g.guardian_account and g.permissions.get("results", True):
                notify(g.guardian_account, "result.published", school=school_class.school, student=tr.student.first_name,
                       term=term.name, data={"student_id": str(tr.student_id), "term_id": str(term.pk)})
    audit("result.published", actor=user, school=school_class.school_id, obj=school_class, after={"sheets": published, "term": str(term.pk)})
    return {"published_sheets": published}


# ---------------------------------------------------------------- corrections
def request_correction(sr, user, reason, new_scores=None, new_rule=None):
    if not reason:
        raise ApiError("validation_error", "A reason is required.", fields={"reason": ["Required."]})
    if sr.sheet.state not in FROZEN:
        raise ApiError("conflict", "Sheet is not locked; edit scores directly and recompile.", 409)
    c = ResultCorrection.objects.create(school=sr.school, subject_result=sr, reason=reason, new_scores=new_scores or {}, new_rule=new_rule,
                                        old_calc=sr.calc, requested_by=user, created_by=user)
    audit("result.correction_requested", actor=user, school=sr.school_id, obj=c, reason=reason)
    return c


@transaction.atomic
def apply_correction(c, user):
    sr, sheet = c.subject_result, c.subject_result.sheet
    structure = engine.Structure.from_dict(sheet.rule_snapshot)
    if c.new_rule_id:
        structure = structure_of(c.new_rule)
    scores = {k: (None if v is None else dict(v)) for k, v in sr.scores.items()}
    for key, v in (c.new_scores or {}).items():
        scores[key] = {"status": v.get("status", "OK"), "raw": v.get("raw")}
    calc = engine.calculate_subject(structure, scores)
    blocking = [i for i in calc["issues"] if i["code"] in ("above_max", "negative", "unknown_component")]
    if blocking:
        raise ApiError("validation_error", blocking[0]["message"])
    before = {"total": str(sr.total) if sr.total is not None else None, "grade": sr.grade, "calc_version": sr.calc_version}
    sr._allow_frozen_write = True
    sr.scores, sr.calc = _json_scores({k: (None if v is None else {"status": v["status"], "raw": v["raw"]}) for k, v in scores.items()}), calc
    sr.ca = D(calc["ca"]) if calc["ca"] is not None else None
    sr.exam = D(calc["exam"]) if calc["exam"] is not None else None
    sr.total = D(calc["total"]) if calc["total"] is not None else None
    sr.grade, sr.remark = calc["grade"] or "", calc["remark"] or ""
    sr.grade_point = D(calc["grade_point"]) if calc["grade_point"] is not None else None
    sr.complete, sr.passed, sr.calc_version, sr.rule_version = calc["complete"], calc["passed"], sr.calc_version + 1, structure.version
    sr.save()
    # keep the raw score entries consistent for component edits
    from m18_assessment.models import Assessment, ScoreEntry
    for key, v in (c.new_scores or {}).items():
        for a in Assessment.objects.filter(school_class_id=sheet.school_class_id, subject_id=sheet.subject_id, term_id=sheet.term_id, component_key=key):
            ScoreEntry.objects.filter(assessment=a, student_id=sr.student_id).update(
                raw=v.get("raw") if v.get("status", "OK") == "OK" else None, score_status=v.get("status", "OK"))
    CalculationLog.objects.create(school=sr.school, sheet=sheet, student_id=sr.student_id, subject_id=sr.subject_id, term_id=sr.term_id,
                                  rule_version=structure.version, calc_version=sr.calc_version, inputs=sr.scores,
                                  output={k: v for k, v in calc.items() if k != "snapshot"}, reason=f"correction:{c.pk}", created_by=user)
    c.new_calc, c.state, c.decided_by, c.decided_at = calc, "APPLIED", user, timezone.now()
    c.save()
    audit("result.correction_applied", actor=user, school=sr.school_id, obj=c, before=before,
          after={"total": calc["total"], "grade": calc["grade"], "calc_version": sr.calc_version}, reason=c.reason)
    ResultSheet.all_tenants.filter(pk=sheet.pk).update(calc_version=sheet.calc_version + 1)
    compile_term(sheet.school_class, sheet.term, user)
    return c


def explain(sr):
    """Parent/student friendly 'How was this calculated?' - no internal admin data."""
    c = sr.calc or {}
    return {"subject": sr.subject.name, "components": [{"name": x["name"], "score": x["raw"], "out_of": x["max"], "points": x["points"], "status": x["status"]} for x in c.get("components", [])],
            "ca": c.get("ca"), "ca_out_of": c.get("ca_max"), "exam": c.get("exam"), "exam_out_of": c.get("exam_max"),
            "total": c.get("total"), "grade": c.get("grade"), "remark": c.get("remark")}


def preview_rule_change(sheet, new_rule, user):
    """What would change if the sheet used another rule? Never applied here (locked sheets need corrections)."""
    new_struct = structure_of(new_rule)
    changes = []
    for sr in SubjectResult.objects.filter(sheet=sheet).select_related("student"):
        scores = {k: (None if v is None else {"status": v["status"], "raw": v["raw"]}) for k, v in sr.scores.items()}
        c = engine.calculate_subject(new_struct, scores)
        if c["total"] != (None if sr.total is None else str(sr.total)) or c["grade"] != sr.grade:
            changes.append({"student": f"{sr.student.first_name} {sr.student.last_name}", "old": None if sr.total is None else str(sr.total), "new": c["total"], "old_grade": sr.grade, "new_grade": c["grade"]})
    return {"rule_version": new_struct.version, "changed": len(changes), "changes": changes}
