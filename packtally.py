"""Audit a hiking loadout in whole grams."""
from collections import Counter

FIELDS = "item category grams quantity kind"
CONTAINER_FIELDS = "item container limit_g"


def fill(packed, assignments):
    """Add up the load in each container and list packed items left out."""
    containers = {}
    assigned = set()
    for row in assignments:
        item, name, limit = row["item"], row["container"], int(row["limit_g"])
        if item in assigned:
            raise ValueError(f"{item} is assigned more than once")
        if item not in packed:
            raise ValueError(f"{item} is not packed gear")
        if limit < 0:
            raise ValueError(f"negative limit for {name}")
        bag = containers.setdefault(name, dict(load_g=0, limit_g=limit))
        if bag["limit_g"] != limit:
            raise ValueError(f"{name} has two different limits")
        assigned.add(item)
        bag["load_g"] += packed[item]
    for bag in containers.values():
        bag["overloaded"] = bag["load_g"] > bag["limit_g"]
    return dict(containers=containers,
                unassigned=[item for item in packed if item not in assigned])


def analyze(rows, limit=None, containers=None):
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
    if containers is not None:
        report.update(fill(packed, containers))
    return report


def options(parser):
    parser.add_argument("--limit", type=int, help="pack budget in grams")
    parser.add_argument("--containers", metavar="FILE",
                        help="CSV that puts items in containers with weight limits")


def render(report):
    lines = []
    for key, value in report.items():
        if key == "containers":
            lines.append(key)
            for name, bag in value.items():
                over = f"  OVER by {bag['load_g'] - bag['limit_g']} g" if bag["overloaded"] else ""
                lines.append(f"  {name:<24} {bag['load_g']:>7} g of {bag['limit_g']} g{over}")
        elif key == "unassigned":
            if value:
                lines.append(key)
                lines.extend(f"  {item}" for item in value)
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
        if args["containers"] is not None:
            args["containers"] = load(args["containers"], CONTAINER_FIELDS)
        report = analyze(load(path), **args)
    except (OSError, ValueError, csv.Error, OverflowError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2) if as_json else render(report))


if __name__ == "__main__":
    main()
