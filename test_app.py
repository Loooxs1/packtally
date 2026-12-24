import json
import subprocess
import sys
import unittest
import packtally as app


class Tests(unittest.TestCase):
    def setUp(self):
        self.rows = app.load("example.csv")
        self.result = app.analyze(self.rows)

    def test_json(self):
        raw = subprocess.check_output([sys.executable, "packtally.py", "example.csv", "--json"])
        self.assertEqual(json.loads(raw), self.result)

    def test_wrong_header(self):
        with self.assertRaises(ValueError):
            app.load("README.md")

    def test_pack(self):
        self.assertEqual(self.result["pack_g"], 3802)

    def test_quantity(self):
        self.assertEqual(self.result["packed_categories_g"]["Shelter"], 1052)

    def test_worn(self):
        self.assertEqual(self.result["total_g"], 4422)

    def test_over(self):
        self.assertEqual(app.analyze(self.rows, 3500)["remaining_g"], -302)

    def test_bad_count(self):
        with self.assertRaises(ValueError):
            app.analyze([dict(self.rows[0], quantity="0")])

    def estimate(self, *estimates, rows=None, limit=None):
        estimates = [dict(zip(app.ESTIMATE_FIELDS.split(), row)) for row in estimates]
        return app.analyze(rows or self.rows, limit, estimates)

    def test_two_uncertain_units(self):
        rows = [dict(item="Bottle", category="Water", grams="100", quantity="2", kind="base")]
        ranges = self.estimate(("Bottle", "90", "110"), rows=rows)["ranges_g"]
        self.assertEqual(ranges["base"], dict(low=180, high=220))
        self.assertEqual(ranges["pack"], dict(low=180, high=220))

    def test_example_estimates(self):
        estimates = app.load("example-estimates.csv", app.ESTIMATE_FIELDS)
        report = app.analyze(self.rows, 4000, estimates)
        self.assertEqual(report["ranges_g"], dict(
            base=dict(low=950 + 750 + 60, high=1010 + 750 + 84),
            consumable=dict(low=1800, high=2200), worn=dict(low=620, high=620),
            pack=dict(low=3560, high=4044), total=dict(low=4180, high=4664)))
        self.assertEqual(report["budget_check"], "uncertain")
        self.assertEqual(report["pack_g"], self.result["pack_g"])

    def test_budget_edges(self):
        for limit, expected in ((3601, "over"), (3602, "uncertain"), (4001, "uncertain"),
                                (4002, "fits")):
            with self.subTest(limit=limit):
                report = self.estimate(("Water", "900", "1100"), limit=limit)
                self.assertEqual(report["budget_check"], expected)

    def test_worn_range_only_changes_total(self):
        ranges = self.estimate(("Shoes", "600", "700"))["ranges_g"]
        self.assertEqual(ranges["pack"], dict(low=3802, high=3802))
        self.assertEqual(ranges["total"], dict(low=4402, high=4502))

    def test_bad_estimates(self):
        for rows, message in (
            ([("Tent", "1010", "950")], "low to high"),
            ([("Tent", "-1", "1000")], "low to high"),
            ([("Tent", "900", "950")], "outside its estimate"),
            ([("Lantern", "1", "2")], "no gear named Lantern"),
            ([("Tent", "950", "1010")] * 2, "more than one estimate"),
        ):
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, message):
                self.estimate(*rows)

    def test_estimates_cli(self):
        command = [sys.executable, "packtally.py", "example.csv"]
        flags = ["--limit", "4000", "--estimates", "example-estimates.csv"]
        text = subprocess.check_output(command + flags, text=True)
        self.assertIn("3560 to 4044 g", text)
        self.assertRegex(text, "budget_check +uncertain")

    def test_estimates_off_by_default(self):
        self.assertNotIn("ranges_g", self.result)
        self.assertNotIn("budget_check", self.estimate(("Tent", "950", "1010")))
