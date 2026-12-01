"""Result Calculation Engine (pure Python, Decimal arithmetic, no Django imports).

Raw Scores -> Validation -> Normalisation -> CA / Exam -> Total -> Grade -> GPA -> Average -> Ranking.
Teachers enter RAW scores only; this module does every calculation. Each calculation returns a snapshot
(the rule used + inputs) so historical results never change when a school edits its rules later.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from typing import Iterable

D = Decimal

OK, MISSING, ABSENT, EXEMPT, NOT_SUBMITTED = "OK", "MISSING", "ABSENT", "EXEMPT", "NOT_SUBMITTED"
SCORE_STATUSES = (OK, MISSING, ABSENT, EXEMPT, NOT_SUBMITTED)
ABSENT_CODE = "AB"

DEFAULT_BANDS = [
    {"min": 70, "grade": "A", "point": 4.0, "remark": "Excellent"},
    {"min": 60, "grade": "B", "point": 3.0, "remark": "Very Good"},
    {"min": 50, "grade": "C", "point": 2.0, "remark": "Good"},
    {"min": 40, "grade": "D", "point": 1.0, "remark": "Pass"},
    {"min": 0, "grade": "F", "point": 0.0, "remark": "Fail"},
]


def q(value, places=2) -> Decimal:
    return D(value).quantize(D(1).scaleb(-places), rounding=ROUND_HALF_UP)


def dec(v) -> Decimal | None:
    return None if v is None else D(str(v))


@dataclass
class Component:
    key: str
    name: str
    max_score: Decimal          # raw maximum of the assessment
    weight: Decimal             # points this component contributes to the 100-point total
    group: str = "CA"           # CA | EXAM | PRACTICAL | custom
    required: bool = True

    @staticmethod
    def from_dict(d):
        return Component(d["key"], d.get("name", d["key"]), D(str(d["max_score"])), D(str(d["weight"])),
                         d.get("group", "CA"), d.get("required", True))


@dataclass
class Structure:
    """A configured result rule (versioned by the caller)."""
    components: list[Component]
    bands: list[dict] = field(default_factory=lambda: list(DEFAULT_BANDS))
    total_points: Decimal = D(100)
    pass_mark: Decimal = D(40)
    decimals: int = 2
    missing_policy: str = "incomplete"   # incomplete | zero   (zero only if the school explicitly chooses it)
    absent_policy: str = "incomplete"    # incomplete | zero
    exempt_policy: str = "rescale"       # rescale | zero
    gpa_enabled: bool = False
    ranking_mode: str = "none"           # none | competition | dense | same
    version: str = "1.0"

    @staticmethod
    def from_dict(d):
        return Structure(
            components=[Component.from_dict(c) for c in d["components"]],
            bands=d.get("bands") or list(DEFAULT_BANDS), total_points=D(str(d.get("total_points", 100))),
            pass_mark=D(str(d.get("pass_mark", 40))), decimals=int(d.get("decimals", 2)),
            missing_policy=d.get("missing_policy", "incomplete"), absent_policy=d.get("absent_policy", "incomplete"),
            exempt_policy=d.get("exempt_policy", "rescale"), gpa_enabled=bool(d.get("gpa_enabled", False)),
            ranking_mode=d.get("ranking_mode", "none"), version=str(d.get("version", "1.0")))

    def to_dict(self):
        return {"components": [{"key": c.key, "name": c.name, "max_score": str(c.max_score), "weight": str(c.weight),
                                "group": c.group, "required": c.required} for c in self.components],
                "bands": self.bands, "total_points": str(self.total_points), "pass_mark": str(self.pass_mark),
                "decimals": self.decimals, "missing_policy": self.missing_policy, "absent_policy": self.absent_policy,
                "exempt_policy": self.exempt_policy, "gpa_enabled": self.gpa_enabled,
                "ranking_mode": self.ranking_mode, "version": self.version}


@dataclass
class ScoreInput:
    status: str = OK
    raw: Decimal | None = None

    @staticmethod
    def of(value):
        """Accepts a number, 'AB', None, a dict or a ScoreInput."""
        if isinstance(value, ScoreInput):
            return value
        if isinstance(value, dict):
            return ScoreInput(value.get("status", OK), dec(value.get("raw")))
        if value is None:
            return ScoreInput(MISSING, None)
        if isinstance(value, str) and value.strip().upper() == ABSENT_CODE:
            return ScoreInput(ABSENT, None)
        return ScoreInput(OK, D(str(value)))


# ---------------------------------------------------------------- validation
def validate_structure(s: Structure) -> list[dict]:
    issues = []
    if not s.components:
        issues.append({"code": "no_components", "message": "No assessment components configured."})
    keys = [c.key for c in s.components]
    if len(keys) != len(set(keys)):
        issues.append({"code": "duplicate_component", "message": "Component keys must be unique."})
    total = sum((c.weight for c in s.components), D(0))
    if total != s.total_points:
        issues.append({"code": "weights_not_total", "message": f"Weights add up to {total}, expected {s.total_points}."})
    for c in s.components:
        if c.max_score <= 0:
            issues.append({"code": "bad_max", "component": c.key, "message": "Maximum score must be above zero."})
        if c.weight < 0:
            issues.append({"code": "bad_weight", "component": c.key, "message": "Weight cannot be negative."})
    mins = [b["min"] for b in s.bands]
    if not s.bands or min(mins) > 0:
        issues.append({"code": "grade_scale_gap", "message": "Grade scale must cover 0."})
    if len(mins) != len(set(mins)):
        issues.append({"code": "grade_scale_duplicate", "message": "Duplicate band minimums."})
    return issues


def validate_scores(s: Structure, scores: dict) -> list[dict]:
    issues, known = [], {c.key: c for c in s.components}
    for key, val in scores.items():
        if key not in known:
            issues.append({"code": "unknown_component", "component": key, "message": f"Unknown component {key}."})
            continue
        si = ScoreInput.of(val)
        if si.status == OK:
            if si.raw is None:
                issues.append({"code": "missing_value", "component": key, "message": "Score value missing."})
            elif si.raw < 0:
                issues.append({"code": "negative", "component": key, "message": "Score cannot be negative."})
            elif si.raw > known[key].max_score:
                issues.append({"code": "above_max", "component": key,
                               "message": f"Score {si.raw} is above the maximum {known[key].max_score}."})
    for c in s.components:
        if c.required and c.key not in scores:
            issues.append({"code": "missing_score", "component": c.key, "message": f"{c.name} has no score."})
    return issues


# ---------------------------------------------------------------- grading
def grade_for(total: Decimal | None, bands: list[dict]):
    if total is None:
        return None
    for b in sorted(bands, key=lambda b: -D(str(b["min"]))):
        if total >= D(str(b["min"])):
            return {"grade": b["grade"], "point": b.get("point"), "remark": b.get("remark", "")}
    return None


# ---------------------------------------------------------------- calculation
def calculate_subject(s: Structure, scores: dict) -> dict:
    """scores: {component_key: number | 'AB' | None | {'status':..,'raw':..}}"""
    comps, issues = [], validate_scores(s, scores)
    blocking = {i["component"] for i in issues if i["code"] in ("above_max", "negative", "unknown_component")}
    group_pts: dict[str, Decimal] = {}
    group_max: dict[str, Decimal] = {}
    earned, available = D(0), D(0)
    incomplete = bool(blocking)
    for c in s.components:
        si = ScoreInput.of(scores[c.key]) if c.key in scores else ScoreInput(MISSING)
        status, contribution, counted_weight = si.status, None, c.weight
        if status == EXEMPT and s.exempt_policy == "rescale":
            counted_weight = D(0)
        elif status == EXEMPT:
            contribution = D(0)
        elif status == OK and si.raw is not None and c.key not in blocking:
            contribution = si.raw / c.max_score * c.weight
        elif status in (MISSING, NOT_SUBMITTED) and s.missing_policy == "zero":
            contribution = D(0)
        elif status == ABSENT and s.absent_policy == "zero":
            contribution = D(0)
        else:
            incomplete = True if c.required else incomplete
        if contribution is not None:
            earned += contribution
        available += counted_weight
        if counted_weight:
            group_max[c.group] = group_max.get(c.group, D(0)) + counted_weight
        if contribution is not None:
            group_pts[c.group] = group_pts.get(c.group, D(0)) + contribution
        comps.append({"key": c.key, "name": c.name, "group": c.group, "status": status,
                      "raw": None if si.raw is None else str(si.raw), "max": str(c.max_score), "weight": str(c.weight),
                      "points": None if contribution is None else str(q(contribution, s.decimals + 2)),
                      "display": ABSENT_CODE if status == ABSENT else None})
    total = None
    if not incomplete and available > 0:
        total = q(earned / available * s.total_points, s.decimals) if available != s.total_points else q(earned, s.decimals)
    g = grade_for(total, s.bands)
    groups = {k: {"points": str(q(group_pts.get(k, D(0)), s.decimals)), "max": str(q(group_max[k], s.decimals))}
              for k in group_max}
    return {
        "components": comps, "groups": groups,
        "ca": groups.get("CA", {}).get("points"), "ca_max": groups.get("CA", {}).get("max"),
        "exam": groups.get("EXAM", {}).get("points"), "exam_max": groups.get("EXAM", {}).get("max"),
        "total": None if total is None else str(total), "grade": g["grade"] if g else None,
        "grade_point": None if not g or g["point"] is None else str(g["point"]), "remark": g["remark"] if g else "",
        "passed": None if total is None else total >= s.pass_mark,
        "complete": total is not None, "issues": issues,
        "snapshot": {"rule_version": s.version, "structure": s.to_dict()},
    }


def calculate_overall(subjects: Iterable[dict], s: Structure, credits: dict | None = None) -> dict:
    """subjects: [{'subject': id, 'total': '81.00'|None, 'grade_point': '4.0'|None, ...}]"""
    rows = list(subjects)
    done = [r for r in rows if r.get("total") is not None]
    total = sum((D(str(r["total"])) for r in done), D(0))
    out = {"subjects": len(rows), "completed": len(done), "incomplete": len(rows) - len(done),
           "total": str(q(total, s.decimals)),
           "average": str(q(total / len(done), s.decimals)) if done else None,
           "passed": sum(1 for r in done if D(str(r["total"])) >= s.pass_mark),
           "failed": sum(1 for r in done if D(str(r["total"])) < s.pass_mark), "gpa": None, "complete": len(done) == len(rows) and bool(rows)}
    if s.gpa_enabled and done:
        pts = [(D(str(r["grade_point"])), D(str((credits or {}).get(r["subject"], 1)))) for r in done if r.get("grade_point") is not None]
        if pts:
            out["gpa"] = str(q(sum(p * c for p, c in pts) / sum(c for _, c in pts), 2))
    return out


def rank(entries: list[tuple[str, Decimal | None]], mode: str = "competition") -> dict:
    """entries: [(id, average)] -> {id: position}. Incomplete (None) results get no position."""
    if mode == "none":
        return {}
    scored = sorted(((i, D(str(a))) for i, a in entries if a is not None), key=lambda t: -t[1])
    pos, out, last, dense = 0, {}, None, 0
    for idx, (i, a) in enumerate(scored, start=1):
        if a != last:
            pos, dense, last = idx, dense + 1, a
        out[i] = dense if mode == "dense" else pos
    return out


def ordinal(n: int) -> str:
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def class_stats(totals: list[Decimal]) -> dict:
    if not totals:
        return {"count": 0}
    return {"count": len(totals), "average": str(q(sum(totals) / len(totals), 2)), "highest": str(max(totals)),
            "lowest": str(min(totals))}
