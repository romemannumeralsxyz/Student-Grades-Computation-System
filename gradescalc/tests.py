"""Automated tests. Run with:  python manage.py test

The first six tests (T1 to T6) are the documented cases in docs/TEST_REPORT.md.
"""
import json
from decimal import Decimal

from django.test import SimpleTestCase
from django.urls import reverse

from .grading.assessments import Assessment, ExaminationScore
from .grading.calculators import (CALCULATORS, GradeCalculator,
                                  ImmersionCalculator, RegularCalculator,
                                  SkillsCalculator, build_calculator)
from .grading.catalog import build_layout
from .grading.exceptions import ConfigurationError, GradeError, ScoreError
from .grading.gradebook import evaluate_payload
from .grading.transmutation import (AdjustedTransmuter, ZeroBasedTransmuter,
                                    get_transmuter)


def blank_scores():
    return [["", "", ""], ["", "", ""], ["", "", ""]]


def jhs_payload(**overrides):
    rows = build_layout("jhs")
    for r in rows:
        r["scores"] = blank_scores()
    data = {"level": "jhs", "mode": "adjusted", "rows": rows,
            "student": {"name": "Juan Dela Cruz", "section": "Rizal"}}
    data.update(overrides)
    return data


def assessments(calc, ww, pt, ex):
    out = {}
    for code, raw in zip(("WW", "PT", "EX"), (ww, pt, ex)):
        out[code] = Assessment(code, code, raw)
    return out


class OOPCoreTests(SimpleTestCase):
    def test_T1_normal_operation(self):
        """T1 Normal: English 90/85/80 gives initial 84.50 and term grade 87."""
        calc = RegularCalculator(AdjustedTransmuter())
        a = assessments(calc, "90", "85", "80")
        self.assertEqual(calc.initial_grade(a), Decimal("84.50"))
        self.assertEqual(calc.calculate_grade(a), 87)

    def test_T2_boundary_inputs(self):
        """T2 Boundary: 0 and 100 are accepted; initial 70.00 is 75, 69.99 is 74."""
        calc = RegularCalculator(AdjustedTransmuter())
        self.assertEqual(calc.calculate_grade(assessments(calc, "0", "0", "0")), 60)
        self.assertEqual(calc.calculate_grade(assessments(calc, "100", "100", "100")), 100)
        t = AdjustedTransmuter()
        self.assertEqual(t.transmute(Decimal("70.00")), 75)
        self.assertEqual(t.transmute(Decimal("69.99")), 74)
        self.assertEqual(t.transmute(Decimal("99.50")), 100)
        self.assertEqual(t.transmute(Decimal("0.00")), 60)

    def test_T3_invalid_scores_are_rejected(self):
        """T3 Invalid: missing, nonnumeric, negative and above maximum scores."""
        cases = {"": ScoreError.MISSING, None: ScoreError.MISSING,
                 "abc": ScoreError.NONNUMERIC, "NaN": ScoreError.NONNUMERIC,
                 "1e5": ScoreError.NONNUMERIC, "-5": ScoreError.NEGATIVE,
                 "100.01": ScoreError.ABOVE_MAX, "101": ScoreError.ABOVE_MAX}
        for raw, kind in cases.items():
            with self.assertRaises(ScoreError) as ctx:
                Assessment("WW", "WW", raw)
            self.assertEqual(ctx.exception.kind, kind, raw)
            self.assertTrue(ctx.exception.message)

    def test_T4_polymorphism(self):
        """T4 Polymorphism: same scores, same method, different policy results."""
        scores = ("90", "70", "100")
        regular = RegularCalculator(ZeroBasedTransmuter())
        skills = SkillsCalculator(ZeroBasedTransmuter())
        immersion = ImmersionCalculator(ZeroBasedTransmuter())
        r = regular.calculate_grade(assessments(regular, *scores))      # 18+35+30 = 83
        s = skills.calculate_grade(assessments(skills, *scores))        # 18+42+20 = 80
        i = immersion.calculate_grade(assessments(immersion, *scores))  # 18+56 = 74
        self.assertEqual((r, s, i), (83, 80, 74))

    def test_T5_custom_exception_message_in_browser_api(self):
        """T5 Exception handling: a custom exception becomes a readable message."""
        resp = self.client.post(
            reverse("gradescalc:compute"),
            data=json.dumps(jhs_payload(mode="nonsense")),
            content_type="application/json")
        self.assertEqual(resp.status_code, 400)
        self.assertIn("Unknown grading mode", resp.json()["error"])
        with self.assertRaises(GradeError):
            build_calculator("made-up", get_transmuter("adjusted"))

    def test_T6_boundary_weights_total_100(self):
        """T6 Business rule: every policy's category weights total exactly 100%."""
        for key, cls in CALCULATORS.items():
            self.assertEqual(sum(cls.WEIGHTS.values()), 100, key)
        with self.assertRaises(ConfigurationError):
            GradeCalculator(get_transmuter("adjusted"))  # base class has no weights

    # ----- extra coverage -----
    def test_encapsulation(self):
        a = Assessment("WW", "WW", "50")
        a.score = "75.5"
        self.assertEqual(a.score, Decimal("75.5"))
        with self.assertRaises(ScoreError):
            a.score = "-1"
        self.assertEqual(a.score, Decimal("75.5"))  # bad value never replaces a good one
        calc = RegularCalculator(get_transmuter("adjusted"))
        calc.weights["WW"] = 99  # edits a copy only
        self.assertEqual(calc.weights["WW"], 20)

    def test_no_exam_policy_ignores_ex(self):
        calc = ImmersionCalculator(ZeroBasedTransmuter())
        a = assessments(calc, "80", "90", "0")
        self.assertEqual(calc.calculate_grade(a), 88)  # 16 + 72, EX ignored

    def test_examination_helper(self):
        self.assertEqual(ExaminationScore("80", "90", "70").combined(), Decimal("79.00"))
        with self.assertRaises(ScoreError) as ctx:
            ExaminationScore("80", "", "70")
        self.assertIn("Summative Test 2", ctx.exception.message)

    def test_zero_based_mode(self):
        z = ZeroBasedTransmuter()
        self.assertEqual(z.transmute(Decimal("84.50")), 85)
        self.assertEqual(z.transmute(Decimal("12.00")), 60)


class GradeBookTests(SimpleTestCase):
    def test_full_year_and_mapeh_group(self):
        data = jhs_payload()
        for row in data["rows"]:
            row["scores"] = [["90", "90", "90"]] * 3
        book, res = evaluate_payload(data)
        self.assertTrue(res["general"]["complete"])
        self.assertEqual(res["general"]["status"], "PASSED")
        self.assertIn("MAPEH", res["groups"])
        self.assertEqual(res["groups"]["MAPEH"]["final"], res["rows"][6]["final"])
        self.assertEqual(res["general"]["units"], 8)  # 7 subjects + MAPEH counted once

    def test_failed_in_three_subjects_note(self):
        data = jhs_payload()
        for i, row in enumerate(data["rows"]):
            v = "30" if i in (0, 1, 2) else "90"
            row["scores"] = [[v, v, v]] * 3
        _, res = evaluate_payload(data)
        self.assertEqual(res["general"]["below"], 3)
        self.assertIn("retains", res["general"]["note"])

    def test_partial_term_reports_missing_field(self):
        data = jhs_payload()
        data["rows"][0]["scores"][0] = ["90", "", ""]
        _, res = evaluate_payload(data)
        fields = [e["field"] for e in res["rows"][0]["errors"]]
        self.assertEqual(fields, ["PT", "EX"])
        self.assertTrue(res["has_errors"])

    def test_blank_sheet_is_empty_not_error(self):
        _, res = evaluate_payload(jhs_payload())
        self.assertFalse(res["has_errors"])
        self.assertEqual(res["general"]["status"], "EMPTY")

    def test_bad_payloads(self):
        for bad in ({}, {"level": "x"}, {"level": "jhs", "rows": []},
                    {"level": "shs", "track": "acad", "grade_level": 10, "rows": [{}]}):
            with self.assertRaises(ConfigurationError):
                evaluate_payload(bad)

    def test_shs_academic_elective_runs_one_term(self):
        rows = build_layout("shs", "acad")
        for r in rows:
            r["scores"] = blank_scores()
        elective = [r for r in rows if r["slot"]][1]  # Academic Elective 2 -> T2 only
        elective["name"] = "Pre-Calculus"
        elective["scores"][1] = ["80", "80", "80"]
        _, res = evaluate_payload({"level": "shs", "track": "acad", "grade_level": 11, "rows": rows})
        row = [r for r in res["rows"] if r["name"] == "Pre-Calculus"][0]
        self.assertEqual(row["active_terms"], [False, True, False])
        self.assertTrue(row["complete"])


class WebTests(SimpleTestCase):
    def test_pages_open(self):
        for name, args in (("home", []), ("jhs", []), ("shs_track", []),
                           ("shs_grade", ["acad"]), ("shs_grade", ["techpro"]),
                           ("shs_workspace", ["acad", 11]), ("shs_workspace", ["techpro", 12])):
            resp = self.client.get(reverse(f"gradescalc:{name}", args=args))
            self.assertEqual(resp.status_code, 200, name)

    def test_jhs_has_no_grade_picker(self):
        resp = self.client.get(reverse("gradescalc:jhs"))
        self.assertContains(resp, "Junior High School")
        self.assertNotContains(resp, "Grade 7")

    def test_unknown_routes_404(self):
        self.assertEqual(self.client.get("/shs/robotics/").status_code, 404)
        self.assertEqual(self.client.get("/shs/acad/10/").status_code, 404)

    def test_compute_requires_post(self):
        self.assertEqual(self.client.get(reverse("gradescalc:compute")).status_code, 405)

    def test_compute_api_returns_grades_and_errors(self):
        data = jhs_payload()
        data["rows"][0]["scores"][0] = ["90", "85", "80"]
        data["rows"][1]["scores"][0] = ["x", "85", "80"]
        resp = self.client.post(reverse("gradescalc:compute"), json.dumps(data),
                                content_type="application/json")
        body = resp.json()
        self.assertEqual(body["rows"][0]["term_grades"][0], 87)
        self.assertTrue(body["has_errors"])
        self.assertIn("not a number", body["errors"][0])

    def test_pdf_report(self):
        data = jhs_payload()
        data["rows"][0]["scores"][0] = ["90", "85", "80"]
        resp = self.client.post(reverse("gradescalc:report"), {"payload": json.dumps(data)})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "application/pdf")
        self.assertTrue(resp.content.startswith(b"%PDF"))

    def test_pdf_refused_for_bad_or_empty_data(self):
        bad = jhs_payload()
        bad["rows"][0]["scores"][0] = ["200", "85", "80"]
        r1 = self.client.post(reverse("gradescalc:report"), {"payload": json.dumps(bad)})
        self.assertEqual(r1.status_code, 400)
        r2 = self.client.post(reverse("gradescalc:report"), {"payload": json.dumps(jhs_payload())})
        self.assertEqual(r2.status_code, 400)
        r3 = self.client.post(reverse("gradescalc:report"), {"payload": "not json"})
        self.assertEqual(r3.status_code, 400)

    def test_static_assets_present(self):
        from django.contrib.staticfiles import finders
        for f in ("css/main.css", "js/app.js", "image/logo.png", "image/background.jpg",
                  "fonts/montserrat-latin-700-normal.woff2", "fonts/bebas-neue-latin-400-normal.woff2"):
            self.assertIsNotNone(finders.find(f), f)
