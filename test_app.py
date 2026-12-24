import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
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

    def category_csv(self, rows):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "gear.csv"
            path.write_text("item,category,grams,quantity,kind\n" + rows, encoding="utf-8")
            raw = subprocess.check_output(
                [sys.executable, "packtally.py", str(path), "--category-csv"], text=True
            )
        return list(csv.reader(raw.splitlines()))

    def test_category_csv(self):
        result = self.category_csv(
            'Torch,Tools,30,1,base\n'
            'Mug,"Food, drink",50,2,base\n'
            'Tea,"Food, drink",5,3,consumable\n'
            'Watch,Tools,60,1,worn\n'
            'Boots,Footwear,700,1,worn\n'
        )
        self.assertEqual(result, [
            ["category", "base_g", "consumable_g", "total_g"],
            ["Food, drink", "100", "15", "115"],
            ["Tools", "30", "0", "30"],
        ])

    def test_category_csv_only_worn(self):
        self.assertEqual(self.category_csv("Boots,Footwear,700,1,worn\n"),
                         [["category", "base_g", "consumable_g", "total_g"]])
