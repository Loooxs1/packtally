import itertools
import json
import random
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

    def upgrade(self, spend, *options):
        rows = [dict(zip(app.UPGRADE_FIELDS.split(), option)) for option in options]
        return app.analyze(self.rows, upgrades=rows, spend=spend)

    def test_best_upgrades(self):
        upgrades = app.load("example-upgrades.csv", app.UPGRADE_FIELDS)
        report = app.analyze(self.rows, upgrades=upgrades, spend=40000)
        # The ultralight tent uses the whole limit but saves only 480 g.
        self.assertEqual([new["replacement"] for new in report["upgrades"]],
                         ["Light tent", "Frameless pack", "Titanium stakes"])
        self.assertEqual(report["upgrade_saved_g"], 280 + 300 + 36)
        self.assertEqual(report["upgrade_cents"], 22000 + 15000 + 6 * 300)

    def test_one_replacement_per_item(self):
        report = self.upgrade(10**6, ("Tent", "A", "900", "100"), ("Tent", "B", "800", "100"))
        self.assertEqual([new["replacement"] for new in report["upgrades"]], ["B"])
        self.assertEqual(report["upgrade_saved_g"], 180)

    def test_matches_every_choice(self):
        rng = random.Random(18)
        for _ in range(100):
            names = [f"Item {i}" for i in range(rng.randint(1, 4))]
            rows = [dict(item=name, category="Test", grams=str(rng.randint(0, 50)),
                         quantity=str(rng.randint(1, 3)), kind="base") for name in names]
            upgrades = [dict(item=name, replacement=f"New {i}", grams=str(rng.randint(0, 50)),
                             cents=str(rng.randint(0, 30)))
                        for name in names for i in range(rng.randint(0, 3))]
            spend = rng.randint(0, 120)
            best = (0, 0)
            groups = [[None] + [u for u in upgrades if u["item"] == row["item"]] for row in rows]
            for picks in itertools.product(*groups):
                pairs = [(row, new) for row, new in zip(rows, picks) if new]
                cost = sum(int(row["quantity"]) * int(new["cents"]) for row, new in pairs)
                saved = sum(int(row["quantity"]) * (int(row["grams"]) - int(new["grams"]))
                            for row, new in pairs)
                if cost <= spend:
                    best = max(best, (saved, -cost))
            report = app.analyze(rows, upgrades=upgrades, spend=spend)
            self.assertEqual((report["upgrade_saved_g"], -report["upgrade_cents"]), best)
            chosen = [new["item"] for new in report["upgrades"]]
            self.assertEqual(len(chosen), len(set(chosen)))

    def test_nothing_worth_buying(self):
        report = self.upgrade(500, ("Tent", "Heavy", "2000", "0"), ("Pack", "Pricey", "1", "501"))
        self.assertEqual((report["upgrades"], report["upgrade_saved_g"]), ([], 0))
        self.assertIn("upgrades\n  none", app.render(report))

    def test_bad_upgrades(self):
        for spend, option in (
            (-1, ("Tent", "A", "1", "1")),
            (10, ("Lantern", "A", "1", "1")),
            (10, ("Tent", "A", "-1", "1")),
            (10, ("Tent", "A", "1", "-1")),
        ):
            with self.subTest(option=option), self.assertRaises(ValueError):
                self.upgrade(spend, option)

    def test_upgrades_cli(self):
        command = [sys.executable, "packtally.py", "example.csv"]
        flags = ["--upgrades", "example-upgrades.csv", "--spend", "40000"]
        text = subprocess.check_output(command + flags, text=True)
        self.assertIn("Tent -> Light tent: saves 280 g for 22000 cents", text)
        for alone in (flags[:2], flags[2:]):
            result = subprocess.run(command + alone, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("together", result.stderr)

    def test_upgrades_off_by_default(self):
        self.assertFalse(any("upgrade" in key for key in self.result))
