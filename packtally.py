"""Audit a hiking loadout in whole grams."""
from collections import Counter

FIELDS = "item category grams quantity kind"
PRICE_FIELDS = "item cents"


def price_list(rows):
    """Map each item name to its unit price in cents."""
    prices = {}
    for row in rows:
        cents = int(row["cents"])
        if cents < 0 or row["item"] in prices:
            raise ValueError(f"negative or repeated price for {row['item']}")
        prices[row["item"]] = cents
    return prices


def replacement(rows, prices):
    """Total the cost of all gear and list items that have no price."""
    cost = 0
    missing = []
    for row in rows:
        if row["item"] in prices:
            cost += prices[row["item"]] * int(row["quantity"])
        elif row["item"] not in missing:
            missing.append(row["item"])
    return dict(replacement_cents=cost, missing_prices=missing)


def analyze(rows, limit=None, prices=None):
    if limit is not None and limit < 0:
        raise ValueError("negative pack limit")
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
    if prices is not None:
        report.update(replacement(rows, prices))
    return report


def options(parser):
    parser.add_argument("--limit", type=int, help="pack budget in grams")
    parser.add_argument("--prices", metavar="FILE",
                        help="CSV of unit prices in cents, to total replacement cost")


def render(report):
    lines = []
    for key, value in report.items():
        if isinstance(value, dict):
            lines.append(key)
            lines.extend(f"  {k:<24} {v:>7} g" for k, v in value.items())
        elif key == "replacement_cents":
            lines.append(f"{key:<26} {value:>7}")
        elif key == "missing_prices":
            if value:
                lines.append(key)
                lines.extend(f"  {name}" for name in value)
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
    prices = args.pop("prices")
    try:
        if prices is not None:
            args["prices"] = price_list(load(prices, PRICE_FIELDS))
        report = analyze(load(path), **args)
    except (OSError, ValueError, csv.Error, OverflowError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2) if as_json else render(report))


if __name__ == "__main__":
    main()
