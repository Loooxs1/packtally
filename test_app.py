import json
import subprocess
import sys
import tempfile
from pathlib import Path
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

    def test_counts_cli(self):
        output = subprocess.check_output(
            [sys.executable, "packtally.py", "example.csv", "--counts"], text=True)
        self.assertEqual(output.splitlines()[-1],
                         "Units at departure: 10 packed (8 base + 2 consumable), 1 worn")

    def test_worn_only_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "gear.csv"
            path.write_text("item,category,grams,quantity,kind\n"
                            "Gloves,Clothing,40,2,worn\n", encoding="utf-8")
            output = subprocess.check_output(
                [sys.executable, "packtally.py", str(path), "--counts"], text=True)
        self.assertIn("0 packed (0 base + 0 consumable), 2 worn", output)

    def test_counts_preserve_json(self):
        command = [sys.executable, "packtally.py", "example.csv", "--json"]
        self.assertEqual(subprocess.check_output(command + ["--counts"]),
                         subprocess.check_output(command))
