"""Audit a hiking loadout in whole grams."""
from collections import Counter

FIELDS = "item category grams quantity kind"
ESTIMATE_FIELDS = "item low_g high_g"


def weigh_ranges(rows, estimates, limit=None):
    """Add up the lowest and highest weights, treating other items as exact."""
    bounds = {}
    for row in estimates:
        item, low, high = row["item"], int(row["low_g"]), int(row["high_g"])
        if item in bounds:
            raise ValueError(f"{item} has more than one estimate")
        if not 0 <= low <= high:
            raise ValueError(f"estimate for {item} must go from low to high")
        bounds[item] = low, high
    unknown = set(bounds) - {row["item"] for row in rows}
    if unknown:
        raise ValueError(f"no gear named {', '.join(sorted(unknown))}")
    ranges = {kind: dict(low=0, high=0) for kind in ("base", "consumable", "worn")}
    for row in rows:
        mass, count = int(row["grams"]), int(row["quantity"])
        low, high = bounds.get(row["item"], (mass, mass))
        if not low <= mass <= high:
            raise ValueError(f"grams for {row['item']} are outside its estimate")
        ranges[row["kind"]]["low"] += low * count
        ranges[row["kind"]]["high"] += high * count
    for name, parts in (("pack", ("base", "consumable")), ("total", ("pack", "worn"))):
        ranges[name] = {end: sum(ranges[part][end] for part in parts) for end in ("low", "high")}
    result = dict(ranges_g=ranges)
    if limit is not None:
        pack = ranges["pack"]
        result["budget_check"] = ("fits" if pack["high"] <= limit else
                                  "over" if pack["low"] > limit else "uncertain")
    return result


def analyze(rows, limit=None, estimates=None):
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
    if estimates is not None:
        report.update(weigh_ranges(rows, estimates, limit))
    return report


def options(parser):
    parser.add_argument("--limit", type=int, help="pack budget in grams")
    parser.add_argument("--estimates", metavar="FILE",
                        help="CSV of lowest and highest grams per unit for uncertain items")


def render(report):
    lines = []
    for key, value in report.items():
        if key == "ranges_g":
            lines.append(key)
            lines.extend(f"  {k:<24} {v['low']:>7} to {v['high']} g" for k, v in value.items())
        elif key == "budget_check":
            lines.append(f"{key:<26} {value}")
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
        if args["estimates"] is not None:
            args["estimates"] = load(args["estimates"], ESTIMATE_FIELDS)
        report = analyze(load(path), **args)
    except (OSError, ValueError, csv.Error, OverflowError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2) if as_json else render(report))


if __name__ == "__main__":
    main()
