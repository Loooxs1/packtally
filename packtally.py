"""Audit a hiking loadout in whole grams."""
from collections import Counter

FIELDS = "item category grams quantity kind"


def analyze(rows, limit=None):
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
    return dict(base_g=weights["base"], consumable_g=weights["consumable"],
                worn_g=weights["worn"], pack_g=pack, total_g=sum(weights.values()),
                remaining_g=None if limit is None else limit - pack,
                packed_categories_g=dict(categories.most_common()),
                top_packed_g=dict(packed.most_common(3)))


def options(parser):
    parser.add_argument("--limit", type=int, help="pack budget in grams")


def count_units(rows):
    counts = Counter()
    for row in rows:
        counts[row["kind"]] += int(row["quantity"])
    return counts


def render(report, counts=None, *, shares=False):
    lines = []
    for key, value in report.items():
        if isinstance(value, dict):
            lines.append(key)
            for name, grams in value.items():
                line = f"  {name:<24} {grams:>7} g"
                if shares and key == "packed_categories_g" and report["pack_g"]:
                    line += f" ({grams / report['pack_g']:.1%})"
                lines.append(line)
        elif key == "remaining_g":
            if value is None:
                continue
            if value == 0:
                lines.append("on budget")
            else:
                direction = "over" if value < 0 else "under"
                lines.append(f"{abs(value)} g {direction} budget")
        elif value is not None:
            lines.append(f"{key:<26} {value:>7} g")
    if counts is not None:
        base, consumable = counts["base"], counts["consumable"]
        lines.append(f"Units at departure: {base + consumable} packed "
                     f"({base} base + {consumable} consumable), {counts['worn']} worn")
    return "\n".join(lines)


def load(path):
    import csv

    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != FIELDS.split():
            raise ValueError(f"expected header {','.join(FIELDS.split())}")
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
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--counts", action="store_true",
                        help="show unit counts at departure in text output")
    parser.add_argument("--shares", action="store_true",
                        help="show each packed category's percentage of pack weight in text output")
    parser.add_argument("--warn-duplicates", action="store_true",
                        help="warn on stderr about repeated item names, ignoring case and edge spaces")
    options(parser)
    args = vars(parser.parse_args())
    path = args.pop("file")
    as_json = args.pop("json")
    show_counts = args.pop("counts")
    shares = args.pop("shares")
    warn_duplicates = args.pop("warn_duplicates")
    try:
        rows = load(path)
        report = analyze(rows, **args)
    except (OSError, ValueError, csv.Error, OverflowError) as error:
        parser.error(str(error))
    if warn_duplicates:
        names = Counter(row["item"].strip().casefold() for row in rows)
        for name, occurrences in names.items():
            if occurrences > 1:
                print(f"warning: duplicate item {name!r}", file=sys.stderr)
    if as_json:
        print(json.dumps(report, indent=2))
    else:
        print(render(report, count_units(rows) if show_counts else None, shares=shares))


if __name__ == "__main__":
    main()
