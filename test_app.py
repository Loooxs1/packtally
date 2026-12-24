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

    def test_balance_acceptance(self):
        people = app.balance([("Tent", 800), ("Stove", 500), ("Rope", 300)], 2)
        self.assertEqual([p["load_g"] for p in people], [800, 800])

    def test_balance_matches_every_split(self):
        rng = random.Random(17)
        for _ in range(60):
            hikers = rng.randint(1, 4)
            grams = [rng.randint(0, 900) for _ in range(rng.randint(0, 6))]
            best = min(
                max(sum(g for g, o in zip(grams, owners) if o == h) for h in range(hikers))
                for owners in itertools.product(range(hikers), repeat=len(grams)))
            people = app.balance([(f"Item {i}", g) for i, g in enumerate(grams)], hikers)
            self.assertEqual(max(p["load_g"] for p in people), best)
            self.assertEqual(sum(p["load_g"] for p in people), sum(grams))
            self.assertEqual(sum(sum(p["items"].values()) for p in people), len(grams))

    def test_hikers_split_units_and_skip_worn(self):
        people = app.analyze(self.rows, hikers=2)["hiker_loads"]
        self.assertEqual([p["load_g"] for p in people], [1980, 1822])
        names = [name for p in people for name in p["items"]]
        self.assertNotIn("Shoes", names)
        self.assertEqual(sum(p["items"].get("Stakes", 0) for p in people), 6)

    def test_hikers_limits(self):
        for hikers in (0, -1, app.MAX_HIKERS + 1):
            with self.assertRaises(ValueError):
                app.analyze(self.rows, hikers=hikers)
        row = dict(self.rows[0], quantity=str(app.MAX_SHARED_UNITS))
        app.analyze([row], hikers=2)
        with self.assertRaises(ValueError):
            app.analyze([row, self.rows[1]], hikers=2)

    def test_hikers_off_by_default(self):
        self.assertNotIn("hiker_loads", self.result)

    def test_hikers_text(self):
        text = app.render(app.analyze(self.rows, hikers=2))
        self.assertIn("Hiker 1", text)
        self.assertIn("Stakes x6", text)
