"""Audit a hiking loadout in whole grams."""
from collections import Counter

FIELDS = "item category grams quantity kind"
MAX_HIKERS = 6
MAX_SHARED_UNITS = 16


def balance(items, hikers):
    """Split (name, grams) items so the heaviest load is as small as possible."""
    if not 1 <= hikers <= MAX_HIKERS:
        raise ValueError(f"hikers must be between 1 and {MAX_HIKERS}")
    if len(items) > MAX_SHARED_UNITS:
        raise ValueError(f"cannot balance more than {MAX_SHARED_UNITS} shared units")
    items = sorted(items, key=lambda item: -item[1])
    # No split can beat an even share or the heaviest single item.
    floor = max([-(-sum(grams for _, grams in items) // hikers)]
                + [grams for _, grams in items])
    loads = [0] * hikers
    owners = [0] * len(items)
    best = None
    best_owners = []
    seen = set()

    def place(index):
        nonlocal best, best_owners
        if best is not None and max(loads) >= best:
            return
        if index == len(items):
            best, best_owners = max(loads), owners[:]
            return
        # Hikers are interchangeable, so equal sets of loads need one visit.
        state = (index, tuple(sorted(loads)))
        if state in seen:
            return
        seen.add(state)
        tried = set()
        for hiker in sorted(range(hikers), key=loads.__getitem__):
            if loads[hiker] in tried:
                continue
            tried.add(loads[hiker])
            loads[hiker] += items[index][1]
            owners[index] = hiker
            place(index + 1)
            loads[hiker] -= items[index][1]
            if best == floor:
                return

    place(0)
    people = [dict(load_g=0, items={}) for _ in range(hikers)]
    for (name, grams), owner in zip(items, best_owners):
        person = people[owner]
        person["load_g"] += grams
        person["items"][name] = person["items"].get(name, 0) + 1
    return people


def analyze(rows, limit=None, hikers=None):
    if limit is not None and limit < 0:
        raise ValueError("negative pack limit")
    weights = dict(base=0, consumable=0, worn=0)
    categories = Counter()
    packed = Counter()
    shared = []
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
            if hikers is not None:
                if len(shared) + count > MAX_SHARED_UNITS:
                    raise ValueError(
                        f"cannot balance more than {MAX_SHARED_UNITS} shared units")
                shared.extend([(row["item"], mass)] * count)
    pack = weights["base"] + weights["consumable"]
    report = dict(base_g=weights["base"], consumable_g=weights["consumable"],
                  worn_g=weights["worn"], pack_g=pack, total_g=sum(weights.values()),
                  remaining_g=None if limit is None else limit - pack,
                  packed_categories_g=dict(categories.most_common()),
                  top_packed_g=dict(packed.most_common(3)))
    if hikers is not None:
        report["hiker_loads"] = balance(shared, hikers)
    return report


def options(parser):
    parser.add_argument("--limit", type=int, help="pack budget in grams")
    parser.add_argument("--hikers", type=int, metavar="N",
                        help=f"split packed gear between N hikers (1 to {MAX_HIKERS}, "
                             f"up to {MAX_SHARED_UNITS} units)")


def render(report):
    lines = []
    for key, value in report.items():
        if key == "hiker_loads":
            lines.append(key)
            for number, person in enumerate(value, 1):
                lines.append(f"  {f'Hiker {number}':<24} {person['load_g']:>7} g")
                lines.extend(f"    {name} x{count}"
                             for name, count in person["items"].items())
        elif isinstance(value, dict):
            lines.append(key)
            lines.extend(f"  {k:<24} {v:>7} g" for k, v in value.items())
        elif value is not None:
            lines.append(f"{key:<26} {value:>7} g")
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

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file")
    parser.add_argument("--json", action="store_true")
    options(parser)
    args = vars(parser.parse_args())
    path = args.pop("file")
    as_json = args.pop("json")
    try:
        report = analyze(load(path), **args)
    except (OSError, ValueError, csv.Error, OverflowError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2) if as_json else render(report))


if __name__ == "__main__":
    main()
