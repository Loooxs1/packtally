"""Audit a hiking loadout in whole grams."""
from collections import Counter

FIELDS = "item category grams quantity kind"
UPGRADE_FIELDS = "item replacement grams cents"


def choose_upgrades(rows, upgrades, spend):
    """Pick at most one replacement per item to save the most grams."""
    if spend < 0:
        raise ValueError("negative spending limit")
    grams, units = Counter(), Counter()
    for row in rows:
        grams[row["item"]] += int(row["grams"]) * int(row["quantity"])
        units[row["item"]] += int(row["quantity"])
    choices = {}
    for row in upgrades:
        item, mass, cents = row["item"], int(row["grams"]), int(row["cents"])
        if item not in units or mass < 0 or cents < 0:
            raise ValueError(f"invalid upgrade {row}")
        choices.setdefault(item, []).append(
            dict(item=item, replacement=row["replacement"],
                 saved_g=grams[item] - mass * units[item], cents=cents * units[item]))
    plans = [(0, 0, ())]
    for options in choices.values():
        grown = plans + [
            (cost + new["cents"], saved + new["saved_g"], picks + (new,))
            for cost, saved, picks in plans for new in options
            if new["saved_g"] > 0 and cost + new["cents"] <= spend
        ]
        # Drop plans that cost at least as much as another without saving more.
        plans = []
        for plan in sorted(grown, key=lambda plan: (plan[0], -plan[1])):
            if not plans or plan[1] > plans[-1][1]:
                plans.append(plan)
    cost, saved, picks = plans[-1]
    return dict(upgrades=list(picks), upgrade_saved_g=saved, upgrade_cents=cost)


def analyze(rows, limit=None, upgrades=None, spend=None):
    if limit is not None and limit < 0:
        raise ValueError("negative pack limit")
    if (upgrades is None) != (spend is None):
        raise ValueError("use --upgrades and --spend together")
    weights = dict(base=0, consumable=0, worn=0)
    categories = Counter()
    packed = Counter()
    for row in rows:
        mass, count = int(row["grams"]), int(row["quantity"])
        kind = row["kind"]
        if mass < 0 or count < 1 or kind not in weights:
            raise ValueError(f"invalid gear entry {row}")
        total = mass * count
        weights[kind] += total
        if kind != "worn":
            categories[row["category"]] += total
            packed[row["item"]] += total
    pack = weights["base"] + weights["consumable"]
    report = dict(base_g=weights["base"], consumable_g=weights["consumable"],
                  worn_g=weights["worn"], pack_g=pack, total_g=sum(weights.values()),
                  remaining_g=None if limit is None else limit - pack,
                  packed_categories_g=dict(categories.most_common()),
                  top_packed_g=dict(packed.most_common(3)))
    if upgrades is not None:
        report.update(choose_upgrades(rows, upgrades, spend))
    return report


def options(parser):
    parser.add_argument("--limit", type=int, help="pack budget in grams")
    parser.add_argument("--upgrades", metavar="FILE",
                        help="CSV of possible replacements, used with --spend")
    parser.add_argument("--spend", type=int, metavar="CENTS",
                        help="most to spend on upgrades, in cents")


def render(report):
    lines = []
    for key, value in report.items():
        if key == "upgrades":
            lines.append(key)
            lines.extend(f"  {new['item']} -> {new['replacement']}: saves {new['saved_g']} g "
                         f"for {new['cents']} cents" for new in value)
            if not value:
                lines.append("  none")
        elif key == "upgrade_cents":
            lines.append(f"{key:<26} {value:>7}")
        elif isinstance(value, dict):
            lines.append(key)
            lines.extend(f"  {k:<24} {v:>7} g" for k, v in value.items())
        elif value is not None:
            lines.append(f"{key:<26} {value:>7} g")
    return "\n".join(lines)


def load(path, fields=FIELDS):
    import csv

    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != fields.split():
            raise ValueError(f"expected header {','.join(fields.split())}")
        rows = []
        for row in reader:
            if None in row or not all(v and v.strip() for v in row.values()):
                raise ValueError(f"missing or extra field near line {reader.line_num}")
            rows.append({k: v.strip() for k, v in row.items()})
        if not rows:
            raise ValueError("no data rows")
        return rows


def main():
    import argparse
    import csv
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file")
    parser.add_argument("--json", action="store_true")
    options(parser)
    args = vars(parser.parse_args())
    path = args.pop("file")
    as_json = args.pop("json")
    try:
        if args["upgrades"] is not None:
            args["upgrades"] = load(args["upgrades"], UPGRADE_FIELDS)
        report = analyze(load(path), **args)
    except (OSError, ValueError, csv.Error, OverflowError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2) if as_json else render(report))


if __name__ == "__main__":
    main()
