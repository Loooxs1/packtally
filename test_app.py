import csv
import io
import itertools
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import packtally as app

HEADER = "item,category,grams,quantity,kind\n"


def gear(*rows):
    names = app.FIELDS.split()
    return [dict(zip(names, map(str, row))) for row in rows]


def numbered(rows):
    return dict(enumerate(rows, 1))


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


class CliCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def write(self, name, text):
        path = self.folder / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def gear_file(self, text, name="gear.csv"):
        return self.write(name, HEADER + text)

    def run_app(self, *args, file="example.csv"):
        return subprocess.run([sys.executable, "packtally.py", file, *args],
                              capture_output=True, text=True, encoding="utf-8")

    def text(self, *args, **kwargs):
        done = self.run_app(*args, **kwargs)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def report(self, *args, **kwargs):
        return json.loads(self.text("--json", *args, **kwargs))

    def fails(self, message, *args, **kwargs):
        done = self.run_app(*args, **kwargs)
        self.assertEqual(done.returncode, 2)
        self.assertEqual(done.stdout, "")
        self.assertNotIn("Traceback", done.stderr)
        self.assertIn(message, done.stderr)


class DisplayTests(CliCase):
    def test_imperial(self):
        for grams, text in ((4536, "10 lb 0 oz"), (0, "0 lb 0 oz"), (453, "1 lb 0 oz"),
                            (430, "0 lb 15 oz"), (-1000, "-2 lb 3 oz"), (-1, "0 lb 0 oz")):
            self.assertEqual(app.format_weight(grams, True), text)

    def test_imperial_cli(self):
        self.assertIn("8 lb 6 oz", self.text("--imperial"))
        self.assertEqual(self.report("--imperial"), self.report())

    def test_top(self):
        self.assertEqual(self.report("--top", "1")["top_packed_g"], {"Water": 2000})
        self.assertEqual(self.report("--top", "0")["top_packed_g"], {})
        self.assertEqual(len(self.report("--top", "99")["top_packed_g"]), 4)
        self.assertEqual(len(self.report()["top_packed_g"]), 3)
        self.fails("negative top", "--top", "-1")

    def test_top_ties_and_repeats(self):
        rows = gear(("B", "x", 5, 1, "base"), ("A", "x", 5, 1, "base"),
                    ("C", "x", 3, 1, "base"), ("C", "x", 3, 1, "base"))
        self.assertEqual(list(app.analyze(rows, top=2)["top_packed_g"]), ["C", "B"])

    def test_counts(self):
        expected = dict(packed=10, base=8, consumable=2, worn=1)
        self.assertEqual(self.report("--counts")["unit_counts"], expected)
        self.assertIn("units at departure", self.text("--counts"))

    def test_shares(self):
        path = self.gear_file("A,Small,100,1,base\nB,Large,300,1,base\n"
                              "C,Empty,0,1,base\nD,Worn,900,1,worn\n")
        self.assertEqual(self.report("--shares", file=path)["category_shares_pct"],
                         {"Large": 75.0, "Small": 25.0, "Empty": 0.0})

    def test_shares_with_no_pack_weight(self):
        for row in ("Shoes,Feet,600,1,worn\n", "Note,Paper,0,1,base\n"):
            path = self.gear_file(row)
            self.assertEqual(self.report("--shares", file=path)["category_shares_pct"], {})
            self.assertIn("none", self.text("--shares", file=path))

    def test_budget_text(self):
        self.assertIn("302 g over", self.text("--limit", "3500"))
        self.assertIn("on budget", self.text("--limit", "3802"))
        under = self.text("--limit", "4000")
        self.assertIn("198 g", under)
        self.assertNotIn("budget", under)
        self.assertNotIn("remaining", self.text())
        self.assertEqual(self.report("--limit", "3500")["remaining_g"], -302)

    def test_checklist(self):
        text = self.text("--checklist")
        self.assertEqual(text.count("- [ ]"), 5)
        self.assertIn("- [ ] Stakes x6\n", text)
        self.assertIn("- [ ] Shoes x1 (worn)", text)
        self.assertLess(text.index("## Shelter"), text.index("## Storage"))

    def test_checklist_brackets_and_mixed_category(self):
        path = self.gear_file("Hat [wool],Clothes,80,1,worn\nShirt,Clothes,150,2,base\n")
        self.assertEqual(self.text("--checklist", file=path),
                         "## Clothes\n\n- [ ] Hat \\[wool\\] x1 (worn)\n- [ ] Shirt x2\n")

    def test_category_csv(self):
        path = self.gear_file('Stove,"Food, hot",300,1,base\nMeal,"Food, hot",500,3,consumable\n'
                              "Shoes,Feet,600,1,worn\n")
        table = list(csv.reader(io.StringIO(self.text("--category-csv", file=path))))
        self.assertEqual(table, [["category", "base_g", "consumable_g", "total_g"],
                                 ["Food, hot", "300", "1500", "1800"]])
        self.assertEqual(int(table[1][3]), self.report(file=path)["pack_g"])

    def test_category_csv_all_worn(self):
        path = self.gear_file("Shoes,Feet,600,1,worn\n")
        self.assertEqual(self.text("--category-csv", file=path),
                         "category,base_g,consumable_g,total_g\n")

    def test_modes_reject_report_options(self):
        self.fails("cannot be combined", "--checklist", "--counts")
        self.fails("not allowed with", "--json", "--category-csv")


class CheckTests(CliCase):
    def test_duplicates(self):
        path = self.gear_file("Tent,A,1,1,base\n tent ,A,1,1,base\nCup,A,1,1,base\n"
                              "TENT,A,1,1,base\n")
        done = self.run_app("--warn-duplicates", "--json", file=path)
        self.assertEqual(json.loads(done.stdout), self.report(file=path))
        self.assertEqual(done.stderr, "warning: Tent is listed 3 times, rows 1, 2, 4\n")

    def test_no_duplicates(self):
        self.assertEqual(self.run_app("--warn-duplicates").stderr, "")

    def test_required(self):
        path = self.write("need.txt", "tent\n\n Head  Lamp \nSHOES\nhead lamp\nMap\n")
        self.assertEqual(self.report("--required", path)["missing_required"],
                         ["Head Lamp", "Map"])
        path = self.write("done.txt", "Tent\nShoes\n")
        self.assertEqual(self.report("--required", path)["missing_required"], [])
        self.assertIn("none", self.text("--required", path))

    def test_conflicting_records(self):
        path = self.gear_file("Tent,Shelter,900,1,base\nCup,Kitchen,50,1,base\n"
                              "tent,Shelter,950,1,base\nCup,Kitchen,50,1,worn\n")
        self.fails("row 1 (900 g, Shelter, base) and row 3 (950 g", "--check-records", file=path)
        self.fails("row 2 (50 g, Kitchen, base) and row 4", "--check-records", file=path)

    def test_repeated_records_are_valid(self):
        path = self.gear_file("Tent,Shelter,900,1,base\nTent,Shelter,900,2,base\n")
        self.text("--check-records", file=path)


class ScenarioTests(CliCase):
    def test_compare(self):
        first = self.gear_file("Jacket,Clothes,200,1,base\nCup,Kitchen,50,1,base\n")
        second = self.gear_file("Jacket,Clothes,200,1,worn\nCup,Kitchen,50,1,base\n", "b.csv")
        change = self.report("--compare", second, file=first)["comparison"]
        self.assertEqual((change["pack_change_g"], change["total_change_g"]), (-200, 0))
        self.assertEqual(change["item_changes_g"], {"Jacket": -200})

    def test_compare_added_and_removed(self):
        first = gear(("A", "x", 10, 1, "base"), ("a", "x", 5, 2, "base"))
        change = app.compare(first, gear(("B", "x", 7, 3, "base")))
        self.assertEqual(change["item_changes_g"], {"A": -20, "B": 21})
        self.assertEqual(sum(change["item_changes_g"].values()), change["pack_change_g"])

    def test_consumption(self):
        path = self.gear_file("Pot,Kitchen,100,1,base\nMeal,Food,500,3,consumable\n")
        plan = self.write("plan.csv", "day,item,units\n1,Meal,1\n2,meal,1\n4,Meal,1\n")
        result = self.report("--consumption", plan, file=path)["consumption"]
        self.assertEqual([m["pack_g"] for m in result["mornings"]], [1600, 1100, 600, 600])
        self.assertEqual(result["closing_pack_g"], 100)

    def test_consumption_errors(self):
        path = self.gear_file("Pot,Kitchen,100,1,base\nMeal,Food,500,3,consumable\n")
        for row, message in (("1,Meal,4", "3 left"), ("1,Pot,1", "not a consumable"),
                             ("1,Meal,0", "1 or more"), ("0,Meal,1", "1 or more")):
            plan = self.write("plan.csv", f"day,item,units\n{row}\n")
            self.fails(message, "--consumption", plan, file=path)

    def test_water(self):
        before = Path("example.csv").read_bytes()
        result = self.report("--water", "water", "1", "--limit", "4000")
        self.assertEqual((result["pack_g"], result["remaining_g"]), (2802, 1198))
        self.assertEqual(result["water"]["pack_change_g"], -1000)
        empty = self.report("--water", "Water", "0")
        self.assertEqual((empty["consumable_g"], empty["pack_g"]), (0, 1802))
        self.assertNotIn("Water", empty["top_packed_g"])
        self.assertEqual(Path("example.csv").read_bytes(), before)

    def test_water_errors(self):
        self.fails("cannot be negative", "--water", "Water", "-1")
        self.fails("no item named", "--water", "Soup", "1")
        self.fails("not consumable", "--water", "Tent", "1")
        path = self.gear_file("Water,A,1000,1,consumable\nwater,A,500,1,consumable\n")
        self.fails("ambiguous", "--water", "Water", "1", file=path)

    def test_activities(self):
        path = self.gear_file("Tent,A,1,1,base\nCoat,A,10,1,base\nBoots,A,100,1,base\n"
                              "Fan,A,1000,1,base\nCup,A,10000,1,base\n")
        tags = self.write("tags.csv", "item,tag\nTent,always\nCoat,rain\nCoat,cold\n"
                                      "Boots,cold\nFan,heat\n")
        def pack(*names):
            flags = [part for name in names for part in ("--activity", name)]
            return self.report("--tags", tags, *flags, file=path)["pack_g"]
        self.assertEqual(pack("rain"), 10011)
        self.assertEqual(pack("Rain", "cold"), 10111)
        self.assertEqual(pack("always"), 10001)
        self.fails("unknown activity", "--tags", tags, "--activity", "snow", file=path)
        self.fails("used together", "--activity", "rain", file=path)
        bad = self.write("bad.csv", "item,tag\nKite,wind\n")
        self.fails("not in the gear list", "--tags", bad, "--activity", "wind", file=path)

    def test_row_numbers_survive_activity_filter(self):
        tags = self.write("tags.csv", "item,tag\nTent,overnight\nPack,day\n")
        bags = self.write("bags.csv", "row,container,limit_g\n1,Main,900\n2,Main,900\n")
        bag = self.report("--tags", tags, "--activity", "day",
                          "--containers", bags)["containers"]["containers"][0]
        self.assertEqual((bag["rows"], bag["load_g"]), ([2], 750))

    def test_resupply(self):
        path = self.gear_file("Pot,Kitchen,100,1,base\nMeal,Food,500,2,consumable\n")
        head = "camp,item,pickup_units,use_units\n"
        plan = self.write("ok.csv", head + "Start,Meal,0,2\nTown,Meal,3,2\nHut,Meal,0,1\n")
        trip = self.report("--resupply", plan, file=path)["resupply"]
        self.assertIsNone(trip["shortage"])
        self.assertEqual((trip["peak_camp"], trip["peak_pack_g"]), ("Town", 1600))
        self.assertEqual(trip["closing_pack_g"], 100)
        plan = self.write("short.csv", head + "Start,Meal,0,1\nTown,Meal,0,2\nHut,Meal,9,1\n")
        trip = self.report("--resupply", plan, file=path)["resupply"]
        self.assertEqual(trip["shortage"], dict(camp="Town", item="Meal", needed_units=2,
                                                available_units=1, short_units=1))
        self.assertEqual(len(trip["departures"]), 2)
        self.assertIn("first shortage", self.text("--resupply", plan, file=path))
        plan = self.write("bad.csv", head + "Start,Meal,-1,1\n")
        self.fails("0 or more", "--resupply", plan, file=path)

    def test_resupply_from_empty(self):
        result = self.report("--water", "Water", "0", "--resupply", "examples/resupply.csv")
        self.assertEqual(result["resupply"]["shortage"]["available_units"], 0)


class CompanionFileTests(CliCase):
    def test_prices(self):
        path = self.write("p.csv", "item,cents\nstakes,150\nShoes,9000\nWater,0\n")
        cost = self.report("--prices", path)["replacement_cost"]
        self.assertEqual(cost["items_cents"], {"Water": 0, "Shoes": 9000, "Stakes": 900})
        self.assertEqual((cost["known_cents"], cost["complete"]), (9900, False))
        self.assertEqual(cost["missing_prices"], ["Tent", "Pack"])
        text = self.text("--prices", path)
        self.assertIn("known subtotal", text)
        self.assertIn("99.00", text)

    def test_price_errors(self):
        for rows, message in (("Tent,1\ntent,2\n", "conflicting"), ("Tent,-1\n", "0 or more"),
                              ("Tent,1.5\n", "whole number")):
            self.fails(message, "--prices", self.write("p.csv", "item,cents\n" + rows))

    def test_containers(self):
        path = self.write("c.csv", "row,container,limit_g\n1,Main,1000\n5,main,1000\n2,Lid,750\n")
        result = self.report("--containers", path, "--limit", "9000")
        self.assertGreater(result["remaining_g"], 0)
        main, lid = result["containers"]["containers"]
        self.assertEqual((main["load_g"], main["overloaded"]), (1052, True))
        self.assertEqual((lid["load_g"], lid["overloaded"]), (750, False))
        self.assertEqual([u["row"] for u in result["containers"]["unassigned"]], [3])
        self.assertIn("OVERLOADED", self.text("--containers", path))

    def test_container_errors(self):
        for rows, message in (("1,A,9\n1,B,9\n", "twice"), ("1,A,9\n2,A,8\n", "more than one"),
                              ("4,A,9\n", "worn"), ("6,A,9\n", "not in the gear list")):
            path = self.write("c.csv", "row,container,limit_g\n" + rows)
            self.fails(message, "--containers", path)

    def test_balance(self):
        path = self.gear_file("A,x,800,1,base\nB,x,500,1,base\nC,x,300,1,base\nD,x,9,1,worn\n")
        people = self.write("people.csv", "person,initial_g\nSam,0\nAlex,0\n")
        result = self.report("--balance", people, file=path)["balance"]
        self.assertEqual([p["load_g"] for p in result["people"]], [800, 800])
        self.assertEqual([p["rows"] for p in result["people"]], [[1], [2, 3]])
        again = self.write("again.csv", "person,initial_g\nSam,0\nsam,0\n")
        self.fails("listed twice", "--balance", again, file=path)

    def test_balance_matches_brute_force(self):
        rng = random.Random(7)
        for _ in range(60):
            weights = [rng.randint(0, 9) for _ in range(rng.randint(1, 6))]
            start = [rng.randint(0, 12) for _ in range(rng.randint(1, 3))]
            best = min(max(s + sum(w for w, p in zip(weights, pick) if p == i)
                           for i, s in enumerate(start))
                       for pick in itertools.product(range(len(start)), repeat=len(weights)))
            rows = numbered(gear(*((f"i{n}", "x", w, 1, "base") for n, w in enumerate(weights))))
            people = [dict(person=f"p{n}", initial_g=str(s)) for n, s in enumerate(start)]
            result = app.balance(rows, people)
            self.assertEqual(result["heaviest_g"], best)
            self.assertEqual(max(p["load_g"] for p in result["people"]), best)
            self.assertEqual(result, app.balance(rows, people))

    def test_balance_size_limit(self):
        rows = numbered(gear(*((f"i{n}", "x", 1, 1, "base") for n in range(13))))
        with self.assertRaises(ValueError):
            app.balance(rows, [dict(person="Sam", initial_g="0")])

    def test_upgrades(self):
        path = self.write("u.csv", "row,option,new_unit_g,cost_cents\n1,Light,700,200\n"
                                   "1,Lighter,600,500\n5,Titanium,7,100\n2,Heavy,900,0\n")
        def plan(budget):
            result = self.report("--upgrades", path, "--budget-cents", str(budget))["upgrades"]
            return [c["option"] for c in result["choices"]], result["saved_g"]
        self.assertEqual(plan(0), ([], 0))
        self.assertEqual(plan(300), (["Light", "Titanium"], 310))
        self.assertEqual(plan(599), (["Lighter"], 380))
        self.assertEqual(plan(600), (["Lighter", "Titanium"], 410))
        self.fails("used together", "--upgrades", path)
        self.fails("negative upgrade budget", "--upgrades", path, "--budget-cents", "-1")

    def test_upgrades_match_enumeration(self):
        rng = random.Random(3)
        for _ in range(60):
            rows = numbered(gear(*((f"i{n}", "x", rng.randint(0, 20), rng.randint(1, 3), "base")
                                   for n in range(4))))
            offers = [dict(row=str(n), option=str(o), new_unit_g=str(rng.randint(0, 20)),
                           cost_cents=str(rng.randint(0, 9))) for n in rows for o in range(2)]
            budget = rng.randint(0, 20)
            best = 0
            for pick in itertools.product((None, 0, 1), repeat=4):
                used = [offers[2 * i + o] for i, o in enumerate(pick) if o is not None]
                if sum(int(o["cost_cents"]) for o in used) <= budget:
                    best = max(best, sum(
                        (int(rows[int(o["row"])]["grams"]) - int(o["new_unit_g"]))
                        * int(rows[int(o["row"])]["quantity"]) for o in used))
            result = app.choose_upgrades(rows, offers, budget, 4)
            self.assertEqual(result["saved_g"], best)
            self.assertLessEqual(result["cost_cents"], budget)

    def test_bounds(self):
        path = self.gear_file("Bar,Food,100,2,consumable\nCup,Kitchen,50,1,base\n"
                              "Hat,Clothes,80,1,worn\n")
        bounds = self.write("b.csv", "row,low_g,high_g\n1,90,110\n3,70,90\n")
        for limit, state in ((229, "over"), (230, "uncertain"), (269, "uncertain"),
                             (270, "within")):
            result = self.report("--bounds", bounds, "--limit", str(limit), file=path)
            self.assertEqual(result["weight_bounds"], dict(
                pack_low_g=230, pack_high_g=270, worn_low_g=70, worn_high_g=90, budget=state))
        self.assertIn("falls inside", self.text("--bounds", bounds, "--limit", "250", file=path))

    def test_bounds_errors(self):
        for rows, message in (("1,5,4\n", "above"), ("1,-1,4\n", "0 or more"),
                              ("1,1,2\n1,1,2\n", "twice")):
            self.fails(message, "--bounds", self.write("b.csv", "row,low_g,high_g\n" + rows))


if __name__ == "__main__":
    unittest.main()
