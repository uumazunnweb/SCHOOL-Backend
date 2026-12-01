import os
import sys
import unittest
from decimal import Decimal as D

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from m19_results import engine as E  # noqa: E402
from m19_results import understanding as U  # noqa: E402

STRUCT = E.Structure.from_dict({"components": [
    {"key": "assignment", "max_score": 10, "weight": 10, "group": "CA"},
    {"key": "test1", "max_score": 10, "weight": 10, "group": "CA"},
    {"key": "test2", "max_score": 10, "weight": 10, "group": "CA"},
    {"key": "classwork", "max_score": 5, "weight": 5, "group": "CA"},
    {"key": "practical", "max_score": 5, "weight": 5, "group": "CA"},
    {"key": "exam", "max_score": 60, "weight": 60, "group": "EXAM"}], "version": "2.1"})


class EngineTests(unittest.TestCase):
    def test_structure_valid(self):
        self.assertEqual(E.validate_structure(STRUCT), [])

    def test_spec_example_81_grade_A(self):
        r = E.calculate_subject(STRUCT, {"assignment": 8, "test1": 7, "test2": 9, "classwork": 4, "practical": 5, "exam": 48})
        self.assertEqual(r["ca"], "33.00")
        self.assertEqual(r["total"], "81.00")
        self.assertEqual(r["grade"], "A")
        self.assertTrue(r["complete"])
        self.assertEqual(r["snapshot"]["rule_version"], "2.1")

    def test_normalisation_scales_to_weight(self):
        s = E.Structure.from_dict({"components": [{"key": "ca", "max_score": 30, "weight": 40, "group": "CA"},
                                                  {"key": "exam", "max_score": 60, "weight": 60, "group": "EXAM"}]})
        r = E.calculate_subject(s, {"ca": 24, "exam": 48})
        self.assertEqual(r["ca"], "32.00")        # 24/30 x 40
        self.assertEqual(r["total"], "80.00")

    def test_absent_is_not_zero(self):
        r = E.calculate_subject(STRUCT, {"assignment": 8, "test1": 7, "test2": 9, "classwork": 4, "practical": 5, "exam": "AB"})
        self.assertIsNone(r["total"])
        self.assertFalse(r["complete"])
        self.assertEqual([c for c in r["components"] if c["key"] == "exam"][0]["display"], "AB")

    def test_makeup_recalculates(self):
        sc = {"assignment": 8, "test1": 7, "test2": 9, "classwork": 4, "practical": 5, "exam": "AB"}
        self.assertIsNone(E.calculate_subject(STRUCT, sc)["total"])
        sc["exam"] = 40
        self.assertEqual(E.calculate_subject(STRUCT, sc)["total"], "73.00")

    def test_missing_not_auto_zero_unless_school_says_so(self):
        sc = {"assignment": 8, "test1": 7, "test2": 9, "classwork": 4, "exam": 48}
        self.assertIsNone(E.calculate_subject(STRUCT, sc)["total"])
        s2 = E.Structure.from_dict({**STRUCT.to_dict(), "missing_policy": "zero"})
        self.assertEqual(E.calculate_subject(s2, sc)["total"], "76.00")

    def test_above_max_blocks(self):
        r = E.calculate_subject(STRUCT, {"assignment": 15, "test1": 7, "test2": 9, "classwork": 4, "practical": 5, "exam": 48})
        self.assertIsNone(r["total"])
        self.assertIn("above_max", [i["code"] for i in r["issues"]])

    def test_exempt_rescales(self):
        s = E.Structure.from_dict({"components": [{"key": "ca", "max_score": 40, "weight": 40, "group": "CA"},
                                                  {"key": "prac", "max_score": 10, "weight": 10, "group": "CA"},
                                                  {"key": "exam", "max_score": 50, "weight": 50, "group": "EXAM"}]})
        r = E.calculate_subject(s, {"ca": 30, "prac": {"status": "EXEMPT"}, "exam": 40})
        self.assertEqual(r["total"], "77.78")  # 70/90 x 100

    def test_grade_boundaries(self):
        b = E.DEFAULT_BANDS
        self.assertEqual(E.grade_for(D("69.5"), b)["grade"], "B")
        self.assertEqual(E.grade_for(D("70"), b)["grade"], "A")
        self.assertEqual(E.grade_for(D("39.99"), b)["grade"], "F")

    def test_overall_gpa_and_ranking(self):
        s = E.Structure.from_dict({**STRUCT.to_dict(), "gpa_enabled": True})
        rows = [{"subject": "m", "total": "81", "grade_point": "4.0"}, {"subject": "e", "total": "65", "grade_point": "3.0"},
                {"subject": "b", "total": None, "grade_point": None}]
        o = E.calculate_overall(rows, s)
        self.assertEqual(o["average"], "73.00")
        self.assertEqual(o["gpa"], "3.50")
        self.assertFalse(o["complete"])
        self.assertEqual(E.rank([("a", D(90)), ("b", D(80)), ("c", D(80)), ("d", D(70)), ("x", None)], "competition"),
                         {"a": 1, "b": 2, "c": 2, "d": 4})
        self.assertEqual(E.rank([("a", D(90)), ("b", D(80)), ("c", D(80)), ("d", D(70))], "dense")["d"], 3)
        self.assertEqual(E.rank([("a", D(1))], "none"), {})

    def test_rounding_half_up(self):
        self.assertEqual(E.q(D("2.675")), D("2.68"))


ROSTER = [{"id": "1", "name": "Ahmad Musa"}, {"id": "2", "name": "Aisha Ibrahim"}, {"id": "3", "name": "Musa Bello"},
          {"id": "4", "name": "Fatima Yusuf"}]


class UnderstandingTests(unittest.TestCase):
    def test_hausa_numbers(self):
        cases = {"takwas": 8, "sha takwas": 18, "goma sha biyu": 12, "ashirin": 20, "ashirin da biyar": 25,
                 "hamsin": 50, "casa'in da tara": 99, "dari": 100, "sifili": 0, "goma": 10, "twenty five": 25}
        for text, want in cases.items():
            toks = U.tokenize(text)
            self.assertEqual(U.parse_number(toks, 0)[0], want, text)

    def test_basic_entry(self):
        r = U.parse_scores("Ahmad 8, Aisha 9, Musa Bello 7, Fatima 10", ROSTER, max_score=10)
        self.assertEqual([(e["student_id"], e["raw"]) for e in r["entries"]], [("1", 8), ("2", 9), ("3", 7), ("4", 10)])
        self.assertTrue(r["needs_confirmation"])

    def test_hausa_sentence(self):
        r = U.parse_scores("Ahmad ya samu takwas cikin goma. Aisha ta samu sha takwas cikin ashirin", ROSTER)
        e = r["entries"]
        self.assertEqual((e[0]["raw"], e[0]["denominator"]), (8, 10))
        self.assertEqual((e[1]["raw"], e[1]["denominator"]), (18, 20))

    def test_ambiguous_name_never_guessed(self):
        r = U.parse_scores("Musa 7", ROSTER)
        e = r["entries"][0]
        self.assertIsNone(e["student_id"]) if len(e["candidates"]) > 1 else self.assertEqual(e["student_id"], "3")

    def test_ambiguous_two_ahmads(self):
        roster = ROSTER + [{"id": "9", "name": "Ahmad Bello"}]
        r = U.parse_scores("Ahmad 8", roster)
        self.assertIsNone(r["entries"][0]["student_id"])
        self.assertEqual(len(r["entries"][0]["candidates"]), 2)
        self.assertFalse(r["ready"])

    def test_above_max_flagged_not_fixed(self):
        r = U.parse_scores("Ahmad 15", ROSTER, max_score=10)
        self.assertEqual(r["entries"][0]["raw"], 15)
        self.assertIn("above_max", [i["code"] for i in r["entries"][0]["issues"]])

    def test_absent_vs_unclear(self):
        r = U.parse_scores("Ahmad absent, Aisha bai yi ba", ROSTER)
        self.assertEqual(r["entries"][0]["status"], "ABSENT")
        self.assertEqual(r["entries"][1]["status"], "UNCLEAR")
        self.assertIn("absent_or_missing", [i["code"] for i in r["entries"][1]["issues"]])

    def test_sequential_mode(self):
        r = U.parse_scores("8, 9, 7, 10", ROSTER)
        self.assertEqual([(e["student_id"], e["raw"]) for e in r["entries"]], [("1", 8), ("2", 9), ("3", 7), ("4", 10)])

    def test_denominator_mismatch(self):
        r = U.parse_scores("Aisha 17 cikin 20", ROSTER, max_score=10)
        self.assertIn("denominator_mismatch", [i["code"] for i in r["entries"][0]["issues"]])

    def test_duplicate_in_input(self):
        r = U.parse_scores("Ahmad 8, Ahmad 9", ROSTER)
        self.assertIn("duplicate_in_input", [i["code"] for i in r["entries"][0]["issues"]])


if __name__ == "__main__":
    unittest.main()
