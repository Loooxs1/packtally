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

    def test_replacement_cost(self):
        prices = app.price_list(app.load("example-prices.csv", app.PRICE_FIELDS))
        report = app.analyze(self.rows, prices=prices)
        # Tent, pack, worn shoes and six stakes at 350 cents each.
        self.assertEqual(report["replacement_cents"], 24999 + 17950 + 12000 + 6 * 350)
        self.assertEqual(report["missing_prices"], ["Water"])

    def test_no_prices_match(self):
        report = app.analyze(self.rows * 2, prices={"Lantern": 900})
        self.assertEqual(report["replacement_cents"], 0)
        self.assertEqual(report["missing_prices"], ["Tent", "Pack", "Water", "Shoes", "Stakes"])

    def test_free_item_is_not_missing(self):
        report = app.analyze(self.rows[:1], prices={"Tent": 0})
        self.assertEqual((report["replacement_cents"], report["missing_prices"]), (0, []))
        self.assertNotIn("missing_prices", app.render(report))

    def test_bad_prices(self):
        tent = dict(item="Tent", cents="100")
        for rows in ([dict(tent, cents="-1")], [dict(tent, cents="1.50")], [tent, tent]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                app.price_list(rows)

    def test_prices_off_by_default(self):
        self.assertNotIn("replacement_cents", self.result)
        self.assertNotIn("missing_prices", self.result)

    def test_prices_cli(self):
        command = [sys.executable, "packtally.py", "example.csv", "--prices"]
        text = subprocess.check_output(command + ["example-prices.csv"], text=True)
        self.assertRegex(text, r"replacement_cents +57049\n")
        self.assertIn("missing_prices\n  Water", text)
        bad = subprocess.run(command + ["example.csv"], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
        self.assertIn("expected header item,cents", bad.stderr)
