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

    def assign(self, *rows):
        return [dict(zip(app.CONTAINER_FIELDS.split(), row)) for row in rows]

    def test_overloaded_bag_under_pack_budget(self):
        containers = app.load("example-containers.csv", app.CONTAINER_FIELDS)
        report = app.analyze(self.rows, 4000, containers)
        self.assertGreater(report["remaining_g"], 0)
        self.assertEqual(report["containers"], {
            "Main compartment": dict(load_g=1052, limit_g=3000, overloaded=False),
            "Bottle pocket": dict(load_g=2000, limit_g=1800, overloaded=True),
        })
        self.assertEqual(report["unassigned"], ["Pack"])

    def test_load_equal_to_limit_is_fine(self):
        report = app.analyze(self.rows, containers=self.assign(("Water", "Pocket", "2000")))
        self.assertFalse(report["containers"]["Pocket"]["overloaded"])

    def test_double_assignment(self):
        for second in ("Pocket", "Other"):
            rows = self.assign(("Water", "Pocket", "2000"), ("Water", second, "2000"))
            with self.subTest(second=second), self.assertRaisesRegex(ValueError, "more than once"):
                app.analyze(self.rows, containers=rows)

    def test_bad_assignments(self):
        for rows in (
            [("Lantern", "Pocket", "100")],
            [("Shoes", "Pocket", "1000")],
            [("Water", "Pocket", "-1")],
            [("Water", "Pocket", "2000"), ("Tent", "Pocket", "3000")],
        ):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                app.analyze(self.rows, containers=self.assign(*rows))

    def test_repeated_gear_rows_share_a_container(self):
        rows = self.rows + [dict(self.rows[0], grams="20")]
        report = app.analyze(rows, containers=self.assign(("Tent", "Main", "1000")))
        self.assertEqual(report["containers"]["Main"]["load_g"], 1000)

    def test_containers_off_by_default(self):
        self.assertNotIn("containers", self.result)
        self.assertNotIn("unassigned", self.result)

    def test_containers_cli(self):
        command = [sys.executable, "packtally.py", "example.csv", "--containers"]
        text = subprocess.check_output(command + ["example-containers.csv"], text=True)
        self.assertIn("2000 g of 1800 g  OVER by 200 g", text)
        self.assertIn("unassigned\n  Pack", text)
        bad = subprocess.run(command + ["example.csv"], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
        self.assertIn("expected header item,container,limit_g", bad.stderr)
