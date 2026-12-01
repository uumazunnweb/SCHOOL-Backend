"""Score Understanding Engine: turns spoken/typed text (Hausa, English, mixed) into PROPOSED score entries.

Never writes anything. Output always needs human confirmation. Ambiguity is returned, never guessed
(better a Missing input than a wrong result)."""
from __future__ import annotations

import difflib
import re
import unicodedata

EN_UNITS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
            "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
            "seventeen": 17, "eighteen": 18, "nineteen": 19}
EN_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
# Hausa (ɗ->d, ƙ->k normalised; ' removed)
HA_UNITS = {"sifili": 0, "daya": 1, "biyu": 2, "uku": 3, "hudu": 4, "biyar": 5, "shida": 6, "bakwai": 7, "takwas": 8,
            "tara": 9, "goma": 10}
HA_TENS = {"ashirin": 20, "talatin": 30, "arbain": 40, "hamsin": 50, "sittin": 60, "sabain": 70, "tamanin": 80,
           "casain": 90, "tasain": 90}
HA_HUNDRED = {"dari": 100}
EN_HUNDRED = {"hundred": 100}
FILLER = {"ya", "ta", "samu", "got", "scored", "score", "scores", "has", "shine", "dinsa", "dinta", "is", "was", "na",
          "to", "ne", "ce", "mark", "marks", "result", "a", "the", "gyara", "change", "set"}
OUT_OF = {"cikin", "out", "over", "of"}
ABSENT_WORDS = {"absent", "ab"}
ABSENT_PHRASES = [("bai", "zo"), ("ba", "ya", "nan"), ("ba", "ta", "nan"), ("bata", "zo"), ("bai", "halarta")]
UNCLEAR_PHRASES = [("bai", "yi"), ("bata", "yi"), ("did", "not"), ("didnt",), ("missing",), ("babu",)]
EXEMPT_WORDS = {"exempt", "excused"}


def norm(text: str) -> str:
    t = unicodedata.normalize("NFKD", text.lower().replace("ɗ", "d").replace("ƙ", "k").replace("ƴ", "y"))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    t = t.replace("'", "").replace("’", "").replace("`", "")
    return t


def tokenize(text: str) -> list[str]:
    text = norm(text)
    text = re.sub(r"(\d)\s*/\s*(\d)", r"\1 cikin \2", text)
    return re.findall(r"[a-z]+|\d+(?:\.\d+)?", text)


def _is_num_start(tok: str) -> bool:
    return (tok.replace(".", "", 1).isdigit() or tok in EN_UNITS or tok in EN_TENS or tok in HA_UNITS or tok in HA_TENS
            or tok in HA_HUNDRED or tok == "sha")


def parse_number(tokens: list[str], i: int):
    """Parse a number phrase starting at tokens[i]. Returns (value, next_index) or (None, i)."""
    n = len(tokens)
    if i >= n:
        return None, i
    t = tokens[i]
    if t.replace(".", "", 1).isdigit():
        v = float(t)
        return (int(v) if v == int(v) else v), i + 1
    # Hausa: "sha X" (11-19) / "goma sha X"
    if t == "goma" and i + 2 < n + 0 and i + 1 < n and tokens[i + 1] == "sha" and i + 2 < n and tokens[i + 2] in HA_UNITS:
        return 10 + HA_UNITS[tokens[i + 2]], i + 3
    if t == "sha" and i + 1 < n and tokens[i + 1] in HA_UNITS and HA_UNITS[tokens[i + 1]] < 10:
        return 10 + HA_UNITS[tokens[i + 1]], i + 2
    if t in HA_TENS:
        base, j = HA_TENS[t], i + 1
        if j + 1 < n and tokens[j] == "da" and tokens[j + 1] in HA_UNITS and HA_UNITS[tokens[j + 1]] < 10:
            return base + HA_UNITS[tokens[j + 1]], j + 2
        return base, j
    if t in HA_HUNDRED:
        base, j = 100, i + 1
        if j < n and tokens[j] == "da":
            v, k = parse_number(tokens, j + 1)
            if v is not None and v < 100:
                return base + v, k
        return base, j
    if t in HA_UNITS:
        return HA_UNITS[t], i + 1
    # English
    if t in EN_TENS:
        base, j = EN_TENS[t], i + 1
        if j < n and tokens[j] in EN_UNITS and EN_UNITS[tokens[j]] < 10:
            return base + EN_UNITS[tokens[j]], j + 1
        return base, j
    if t in EN_UNITS:
        if i + 1 < n and tokens[i + 1] in EN_HUNDRED:
            return EN_UNITS[t] * 100, i + 2
        return EN_UNITS[t], i + 1
    return None, i


def _match_roster(name_tokens: list[str], roster: list[dict]):
    """roster: [{'id','name'}]. Returns (matches, suggestions)."""
    if not name_tokens:
        return [], []
    want = set(name_tokens)
    exact, partial = [], []
    for r in roster:
        rt = norm(r["name"]).split()
        rset = set(re.findall(r"[a-z]+", " ".join(rt)))
        if want == rset:
            exact.append(r)
        elif want <= rset:
            partial.append(r)
    if len(exact) == 1:
        return exact, []
    if exact:
        return exact, []
    if partial:
        return partial, []
    joined = " ".join(name_tokens)
    sugg = [r for r in roster if difflib.SequenceMatcher(None, joined, norm(r["name"])).ratio() >= 0.8
            or any(difflib.SequenceMatcher(None, joined, p).ratio() >= 0.85 for p in re.findall(r"[a-z]+", norm(r["name"])))]
    return [], sugg


def parse_scores(text: str, roster: list[dict], *, max_score=None, sequential_start: int = 0) -> dict:
    """Returns {'entries': [...], 'issues': [...], 'needs_confirmation': True}.
    entry = {student_id, name_heard, raw, denominator, status, matched_name}"""
    tokens = tokenize(text)
    entries, issues = [], []
    i, n = 0, len(tokens)
    name_buf: list[str] = []
    seq = sequential_start
    while i < n:
        tok = tokens[i]
        # absent / unclear phrases
        status = None
        for ph in ABSENT_PHRASES:
            if tuple(tokens[i:i + len(ph)]) == ph:
                status, i2 = "ABSENT", i + len(ph)
        if status is None and tok in ABSENT_WORDS:
            status, i2 = "ABSENT", i + 1
        if status is None and tok in EXEMPT_WORDS:
            status, i2 = "EXEMPT", i + 1
        unclear = None
        if status is None:
            for ph in UNCLEAR_PHRASES:
                if tuple(tokens[i:i + len(ph)]) == ph:
                    unclear, i2 = True, i + len(ph)
                    break
        if status or unclear:
            entries.append(_resolve(name_buf, roster, None, None, status or "UNCLEAR", issues))
            name_buf, i = [], i2
            continue
        if _is_num_start(tok):
            val, j = parse_number(tokens, i)
            if val is None:
                name_buf.append(tok)
                i += 1
                continue
            denom = None
            if j < n and tokens[j] in OUT_OF:
                j2 = j + 1 + (1 if j + 1 < n and tokens[j + 1] == "of" else 0)
                d, k = parse_number(tokens, j2)
                if d is not None:
                    denom, j = d, k
            if not name_buf and not any(e for e in entries if e.get("student_id") is None and False):
                entry = _sequential(roster, seq, val, denom, issues)
                seq += 1
            else:
                entry = _resolve(name_buf, roster, val, denom, "OK", issues)
            entries.append(entry)
            name_buf, i = [], j
            continue
        if tok not in FILLER:
            name_buf.append(tok)
        i += 1
    if name_buf:
        issues.append({"code": "trailing_text", "message": "Some words had no score: " + " ".join(name_buf)})
    for e in entries:
        if e["status"] == "OK" and e["raw"] is not None:
            if max_score is not None and e["raw"] > max_score:
                e["issues"].append({"code": "above_max", "message": f"{e['raw']} is above the maximum {max_score}."})
            if e["denominator"] is not None and max_score is not None and e["denominator"] != max_score:
                e["issues"].append({"code": "denominator_mismatch",
                                    "message": f"You said out of {e['denominator']} but this assessment is out of {max_score}."})
    seen = {}
    for e in entries:
        if e["student_id"]:
            seen.setdefault(e["student_id"], []).append(e)
    for sid, es in seen.items():
        if len(es) > 1:
            for e in es:
                e["issues"].append({"code": "duplicate_in_input", "message": "This student was mentioned more than once."})
    return {"entries": entries, "issues": issues, "needs_confirmation": True,
            "ready": bool(entries) and all(not e["issues"] and e["student_id"] for e in entries) and not issues}


def _blank(name, raw, denom, status):
    return {"student_id": None, "matched_name": None, "name_heard": name, "raw": raw, "denominator": denom,
            "status": status, "issues": [], "candidates": [], "suggestions": []}


def _resolve(name_buf, roster, raw, denom, status, issues):
    e = _blank(" ".join(name_buf), raw, denom, status)
    if not name_buf:
        e["issues"].append({"code": "no_name", "message": "No student name was heard."})
        return e
    matches, sugg = _match_roster(name_buf, roster)
    if len(matches) == 1:
        e["student_id"], e["matched_name"] = matches[0]["id"], matches[0]["name"]
    elif len(matches) > 1:
        e["candidates"] = [{"id": m["id"], "name": m["name"]} for m in matches]
        e["issues"].append({"code": "ambiguous_name", "message": f"{len(matches)} students match '{e['name_heard']}'. Which one?"})
    else:
        e["suggestions"] = [{"id": m["id"], "name": m["name"]} for m in sugg]
        e["issues"].append({"code": "unknown_student", "message": f"No student matches '{e['name_heard']}'."})
    if status == "UNCLEAR":
        e["issues"].append({"code": "absent_or_missing", "message": "Is this student Absent or Missing? (not recorded as zero)"})
    return e


def _sequential(roster, pos, raw, denom, issues):
    e = _blank("", raw, denom, "OK")
    if 0 <= pos < len(roster):
        e["student_id"], e["matched_name"], e["name_heard"] = roster[pos]["id"], roster[pos]["name"], f"#{pos + 1}"
        e["sequential"] = True
    else:
        e["issues"].append({"code": "beyond_roster", "message": "More scores than students on the list."})
    return e


def confirmation_text(result: dict, lang: str = "en") -> str:
    ok = [e for e in result["entries"] if e["student_id"] and not e["issues"]]
    parts = [f"{e['matched_name']} {('AB' if e['status'] == 'ABSENT' else e['raw'])}" for e in ok]
    bad = len(result["entries"]) - len(ok)
    if lang == "ha":
        s = f"Na karɓi scores {len(ok)}: " + ", ".join(parts) + "."
        if bad:
            s += f" {bad} suna buƙatar gyara."
        return s + " Zan ci gaba?"
    s = f"I heard {len(ok)} scores: " + ", ".join(parts) + "."
    if bad:
        s += f" {bad} need attention."
    return s + " Shall I continue?"
