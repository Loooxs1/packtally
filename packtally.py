"""Audit a hiking loadout in whole grams."""
from collections import Counter

FIELDS = "item category grams quantity kind"
KINDS = ("base", "consumable", "worn")
GRAMS_PER_POUND = 453.59237
MAX_DAYS = 366
MAX_BALANCE_ROWS = 12
MAX_BALANCE_PEOPLE = 4


# Core totals

def normalize(name):
    """Match names without regard to case or extra spaces."""
    return " ".join(name.split()).casefold()


def measure(row):
    """Return (unit grams, quantity, kind) or raise ValueError."""
    mass, count, kind = int(row["grams"]), int(row["quantity"]), row["kind"]
    if mass < 0 or count < 1 or kind not in KINDS:
        raise ValueError(f"invalid gear entry {row}")
    return mass, count, kind


def analyze(rows, limit=None, top=3):
    if limit is not None and limit < 0:
        raise ValueError("negative pack limit")
    if top < 0:
        raise ValueError("negative top count")
    weights = dict.fromkeys(KINDS, 0)
    categories = Counter()
    packed = Counter()
    for row in rows:
        mass, count, kind = measure(row)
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
                top_packed_g=dict(packed.most_common(top)))


def count_units(rows):
    units = dict.fromkeys(KINDS, 0)
    for row in rows:
        _, count, kind = measure(row)
        units[kind] += count
    return dict(packed=units["base"] + units["consumable"], **units)


def category_shares(report):
    """Percent of pack weight per category, rounded to one decimal place."""
    pack = report["pack_g"]
    if not pack:
        return {}
    return {name: round(100 * grams / pack, 1)
            for name, grams in report["packed_categories_g"].items()}


# Checks on the gear list

def find_duplicates(rows):
    """Return [(first spelling, [row numbers])] for repeated names."""
    seen = {}
    for number, row in enumerate(rows, 1):
        seen.setdefault(normalize(row["item"]), (row["item"], []))[1].append(number)
    return [entry for entry in seen.values() if len(entry[1]) > 1]


def check_records(rows):
    """Reject one item listed with different unit weights, categories or kinds."""
    first, problems = {}, []
    for number, row in enumerate(rows, 1):
        mass, _, kind = measure(row)
        facts = (mass, row["category"], kind)
        start, expected = first.setdefault(normalize(row["item"]), (number, facts))
        if facts != expected:
            old, new = (f"row {n} ({g} g, {c}, {k})" for n, (g, c, k) in
                        ((start, expected), (number, facts)))
            problems.append(f"{row['item']}: {old} and {new}")
    if problems:
        raise ValueError("conflicting gear records: " + "; ".join(problems))


def missing_required(rows, names):
    have = {normalize(row["item"]) for row in rows}
    missing = {}
    for name in names:
        key = normalize(name)
        if key and key not in have:
            missing.setdefault(key, " ".join(name.split()))
    return list(missing.values())


# Scenarios

def select_activities(rows, tags, activities):
    """Return {row number: row} for untagged, always and matching items.

    rows is {row number: row}. tags is [{"item", "tag"}].
    """
    known = {normalize(row["item"]) for row in rows.values()}
    by_item, tag_names = {}, {"always"}
    for entry in tags:
        item, tag = normalize(entry["item"]), normalize(entry["tag"])
        if item not in known:
            raise ValueError(f"tagged item is not in the gear list: {entry['item']}")
        by_item.setdefault(item, set()).add(tag)
        tag_names.add(tag)
    wanted = {"always"}
    for activity in activities:
        if normalize(activity) not in tag_names:
            raise ValueError(f"unknown activity: {activity}")
        wanted.add(normalize(activity))
    return {number: row for number, row in rows.items()
            if by_item.get(normalize(row["item"]), wanted) & wanted}


def set_water(rows, name, units):
    """Return a copy of {row number: row} with one consumable's quantity replaced."""
    try:
        after = int(units)
    except ValueError:
        raise ValueError(f"water units must be a whole number: {units}") from None
    if after < 0:
        raise ValueError("water units cannot be negative")
    matches = [n for n, row in rows.items() if normalize(row["item"]) == normalize(name)]
    if not matches:
        raise ValueError(f"no item named {name}")
    if len(matches) > 1:
        raise ValueError(f"{name} is ambiguous, it matches rows "
                         + ", ".join(map(str, matches)))
    row = rows[matches[0]]
    mass, before, kind = measure(row)
    if kind != "consumable":
        raise ValueError(f"{row['item']} is {kind}, not consumable")
    changed = dict(rows)
    changed[matches[0]] = dict(row, quantity=str(after))
    return changed, dict(item=row["item"], before_units=before, after_units=after,
                         pack_change_g=(after - before) * mass)


def compare(rows, other_rows):
    """Second loadout minus the first, with nonzero packed changes per item."""
    before, after = analyze(rows), analyze(other_rows)
    names, changes = {}, Counter()
    for sign, group in ((-1, rows), (1, other_rows)):
        for row in group:
            mass, count, kind = measure(row)
            key = normalize(row["item"])
            names.setdefault(key, row["item"])
            if kind != "worn":
                changes[key] += sign * mass * count
    return dict(pack_before_g=before["pack_g"], pack_after_g=after["pack_g"],
                pack_change_g=after["pack_g"] - before["pack_g"],
                total_change_g=after["total_g"] - before["total_g"],
                item_changes_g={names[key]: grams for key, grams in changes.items() if grams})


def consumable_stock(rows):
    """Return ({name: units}, {name: unit grams}). A quantity of zero is allowed."""
    stock, unit_g = Counter(), {}
    for row in rows:
        if row["kind"] != "consumable":
            continue
        key, mass = normalize(row["item"]), int(row["grams"])
        if unit_g.setdefault(key, mass) != mass:
            raise ValueError(f"{row['item']} has more than one unit weight")
        stock[key] += int(row["quantity"])
    return stock, unit_g


def simulate_days(rows, plan):
    """Pack weight each morning before that day's food is used."""
    stock, unit_g = consumable_stock(rows)
    use = {}
    for entry in plan:
        day = whole(entry["day"], "day", 1)
        if day > MAX_DAYS:
            raise ValueError(f"day must be {MAX_DAYS} or less")
        key = normalize(entry["item"])
        if key not in stock:
            raise ValueError(f"{entry['item']} is not a consumable in the gear list")
        use.setdefault(day, []).append((key, entry["item"], whole(entry["units"], "units", 1)))
    pack = pack_weight(rows)
    mornings = []
    for day in range(1, max(use) + 1):
        mornings.append(dict(day=day, pack_g=pack))
        for key, name, units in use.get(day, ()):
            if units > stock[key]:
                raise ValueError(f"day {day} needs {units} {name} but {stock[key]} left")
            stock[key] -= units
            pack -= units * unit_g[key]
    return dict(mornings=mornings, closing_pack_g=pack)


def simulate_resupply(rows, plan):
    """At each camp: pick up, record departure weight, then use food on the leg."""
    stock, unit_g = consumable_stock(rows)
    stops = []
    for entry in plan:
        key = normalize(entry["item"])
        if key not in stock:
            raise ValueError(f"{entry['item']} is not a consumable in the gear list")
        if not stops or normalize(stops[-1][0]) != normalize(entry["camp"]):
            stops.append((entry["camp"], {}))
        amounts = stops[-1][1].setdefault(key, [entry["item"], 0, 0])
        amounts[1] += whole(entry["pickup_units"], "pickup_units")
        amounts[2] += whole(entry["use_units"], "use_units")
    pack = pack_weight(rows)
    departures, shortage = [], None
    for camp, items in stops:
        for key, (_, pickup, _) in items.items():
            stock[key] += pickup
            pack += pickup * unit_g[key]
        departures.append(dict(camp=camp, pack_g=pack))
        for key, (name, _, used) in items.items():
            if used > stock[key]:
                shortage = dict(camp=camp, item=name, needed_units=used,
                                available_units=stock[key], short_units=used - stock[key])
                break
            stock[key] -= used
            pack -= used * unit_g[key]
        if shortage:
            break
    peak = max(departures, key=lambda stop: stop["pack_g"])
    return dict(departures=departures, peak_camp=peak["camp"], peak_pack_g=peak["pack_g"],
                shortage=shortage, closing_pack_g=None if shortage else pack)


def pack_weight(rows):
    return sum(int(row["grams"]) * int(row["quantity"])
               for row in rows if row["kind"] != "worn")


# Joins with companion files. In these, rows is {row number: row}.

def replacement_cost(rows, prices):
    known = {}
    for entry in prices:
        cents = whole(entry["cents"], "cents")
        if known.setdefault(normalize(entry["item"]), cents) != cents:
            raise ValueError(f"conflicting prices for {entry['item']}")
    subtotal, items, names, missing = 0, Counter(), {}, {}
    for row in rows:
        _, count, _ = measure(row)
        key = normalize(row["item"])
        names.setdefault(key, row["item"])
        if key in known:
            items[key] += known[key] * count
            subtotal += known[key] * count
        else:
            missing.setdefault(key, row["item"])
    return dict(known_cents=subtotal, complete=not missing,
                items_cents={names[key]: cents for key, cents in items.items()},
                missing_prices=list(missing.values()))


def fill_containers(rows, assignments, row_count):
    bags, placed = {}, set()
    for entry in assignments:
        number = row_number(entry["row"], row_count)
        limit = whole(entry["limit_g"], "limit_g")
        bag = bags.setdefault(normalize(entry["container"]), dict(
            container=entry["container"], load_g=0, limit_g=limit, rows=[]))
        if bag["limit_g"] != limit:
            raise ValueError(f"container {entry['container']} has more than one limit")
        if number in placed:
            raise ValueError(f"row {number} is assigned to a container twice")
        placed.add(number)
        if number not in rows:
            continue
        mass, count, kind = measure(rows[number])
        if kind == "worn":
            raise ValueError(f"row {number} ({rows[number]['item']}) is worn, not packed")
        bag["load_g"] += mass * count
        bag["rows"].append(number)
    for bag in bags.values():
        bag["overloaded"] = bag["load_g"] > bag["limit_g"]
    loose = []
    for number, row in rows.items():
        mass, count, kind = measure(row)
        if kind != "worn" and number not in placed:
            loose.append(dict(row=number, item=row["item"], grams=mass * count))
    return dict(containers=list(bags.values()), unassigned=loose)


def balance(rows, people):
    """Exact search for the split with the lightest heaviest load."""
    names, start = {}, []
    for entry in people:
        if normalize(entry["person"]) in names:
            raise ValueError(f"{entry['person']} is listed twice")
        names[normalize(entry["person"])] = entry["person"]
        start.append(whole(entry["initial_g"], "initial_g"))
    bundles = []
    for number, row in rows.items():
        mass, count, kind = measure(row)
        if kind != "worn":
            bundles.append((mass * count, number))
    if len(bundles) > MAX_BALANCE_ROWS or len(start) > MAX_BALANCE_PEOPLE:
        raise ValueError(f"balancing supports up to {MAX_BALANCE_ROWS} packed rows "
                         f"and {MAX_BALANCE_PEOPLE} people")
    bundles.sort(key=lambda bundle: (-bundle[0], bundle[1]))
    total = sum(start) + sum(grams for grams, _ in bundles)
    floor = max(max(start), -(-total // len(start)))
    best_peak, best_choice = None, None
    loads, choice, seen = list(start), [], set()

    def search(index):
        nonlocal best_peak, best_choice
        if best_peak == floor:
            return
        if index == len(bundles):
            best_peak, best_choice = max(loads), list(choice)
            return
        # The same set of loads at the same depth leads to the same peak.
        state = (index, tuple(sorted(loads)))
        if state in seen:
            return
        seen.add(state)
        for person in range(len(loads)):
            grams = bundles[index][0]
            if best_peak is not None and max(loads[person] + grams, *loads) >= best_peak:
                continue
            loads[person] += grams
            choice.append(person)
            search(index + 1)
            choice.pop()
            loads[person] -= grams

    search(0)
    result = [dict(person=name, initial_g=grams, load_g=grams, rows=[])
              for name, grams in zip(names.values(), start)]
    for (grams, number), person in zip(bundles, best_choice):
        result[person]["load_g"] += grams
        result[person]["rows"].append(number)
    for entry in result:
        entry["rows"].sort()
    return dict(heaviest_g=best_peak, people=result)


def choose_upgrades(rows, offers, budget, row_count):
    """Exact choice of at most one replacement per row. Ties go to the lower cost."""
    if budget < 0:
        raise ValueError("negative upgrade budget")
    options, seen = {}, set()
    for entry in offers:
        number = row_number(entry["row"], row_count)
        unit = whole(entry["new_unit_g"], "new_unit_g")
        cost = whole(entry["cost_cents"], "cost_cents")
        if (number, normalize(entry["option"])) in seen:
            raise ValueError(f"row {number} lists {entry['option']} twice")
        seen.add((number, normalize(entry["option"])))
        if number not in rows:
            continue
        mass, count, _ = measure(rows[number])
        saved = (mass - unit) * count
        if saved > 0 and cost <= budget:
            options.setdefault(number, []).append((cost, saved, entry["option"]))
    # Keep only plans that save more than every cheaper plan.
    plans = [(0, 0, ())]
    for number in sorted(options):
        grown = list(plans)
        for cost, saved, option in options[number]:
            grown += [(c + cost, s + saved, picks + ((number, option, cost, saved),))
                      for c, s, picks in plans if c + cost <= budget]
        plans, best = [], -1
        for plan in sorted(grown, key=lambda plan: (plan[0], -plan[1])):
            if plan[1] > best:
                plans.append(plan)
                best = plan[1]
    cost, saved, picks = plans[-1]
    return dict(budget_cents=budget, cost_cents=cost, saved_g=saved,
                pack_saved_g=sum(p[3] for p in picks if rows[p[0]]["kind"] != "worn"),
                choices=[dict(row=n, item=rows[n]["item"], option=o, cost_cents=c, saved_g=s)
                         for n, o, c, s in picks])


def weight_bounds(rows, estimates, row_count, limit=None):
    given = {}
    for entry in estimates:
        number = row_number(entry["row"], row_count)
        low, high = whole(entry["low_g"], "low_g"), whole(entry["high_g"], "high_g")
        if low > high:
            raise ValueError(f"row {number} has low_g above high_g")
        if number in given:
            raise ValueError(f"row {number} has bounds listed twice")
        given[number] = low, high
    totals = dict(pack_low_g=0, pack_high_g=0, worn_low_g=0, worn_high_g=0)
    for number, row in rows.items():
        mass, count, kind = measure(row)
        low, high = given.get(number, (mass, mass))
        group = "worn" if kind == "worn" else "pack"
        totals[f"{group}_low_g"] += low * count
        totals[f"{group}_high_g"] += high * count
    if limit is None:
        budget = None
    elif totals["pack_high_g"] <= limit:
        budget = "within"
    elif totals["pack_low_g"] > limit:
        budget = "over"
    else:
        budget = "uncertain"
    return dict(totals, budget=budget)


# Output

def format_weight(grams, imperial=False):
    if not imperial:
        return f"{grams} g"
    ounces = round(abs(grams) * 16 / GRAMS_PER_POUND)
    pounds, ounces = divmod(ounces, 16)
    sign = "-" if grams < 0 and (pounds or ounces) else ""
    return f"{sign}{pounds} lb {ounces} oz"


def format_cents(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def render(report, imperial=False):
    def weight(grams):
        return format_weight(grams, imperial)

    def signed(grams):
        text = weight(grams)
        return "+" + text if grams > 0 else text

    def line(name, value, indent=0):
        pad = "  " * indent
        lines.append(f"{pad}{name:<{26 - len(pad)}} {value:>9}".rstrip())

    def label(key):
        return key.removesuffix("_g") if imperial else key

    lines = []
    for key in ("base_g", "consumable_g", "worn_g", "pack_g", "total_g"):
        line(label(key), weight(report[key]))
    remaining = report["remaining_g"]
    if remaining is not None:
        if remaining > 0:
            line(label("remaining_g"), weight(remaining))
        elif remaining == 0:
            line("budget", "on budget")
        else:
            line("budget", f"{weight(-remaining)} over")
    for key in ("packed_categories_g", "top_packed_g"):
        lines.append(label(key))
        for name, grams in report[key].items():
            line(name, weight(grams), 1)

    if "unit_counts" in report:
        lines.append("units at departure")
        for name, count in report["unit_counts"].items():
            line(name, count, 1)
    if "category_shares_pct" in report:
        lines.append("share of pack weight")
        for name, share in report["category_shares_pct"].items():
            line(name, f"{share:.1f} %", 1)
        if not report["category_shares_pct"]:
            lines.append("  none, nothing packed has weight")
    if "water" in report:
        water = report["water"]
        lines.append("water scenario")
        line(water["item"], f"{water['before_units']} -> {water['after_units']} units", 1)
        line("pack change", signed(water["pack_change_g"]), 1)
    if "missing_required" in report:
        lines.append("missing required items")
        lines.extend(f"  {name}" for name in report["missing_required"] or ["none"])
    if "comparison" in report:
        change = report["comparison"]
        lines.append("comparison, second minus first")
        line("pack before", weight(change["pack_before_g"]), 1)
        line("pack after", weight(change["pack_after_g"]), 1)
        line("pack change", signed(change["pack_change_g"]), 1)
        line("total change", signed(change["total_change_g"]), 1)
        lines.append("  packed changes by item")
        for name, grams in change["item_changes_g"].items():
            line(name, signed(grams), 2)
        if not change["item_changes_g"]:
            lines.append("    none")
    if "consumption" in report:
        lines.append("pack weight each morning")
        for morning in report["consumption"]["mornings"]:
            line(f"day {morning['day']}", weight(morning["pack_g"]), 1)
        line("after last day", weight(report["consumption"]["closing_pack_g"]), 1)
    if "replacement_cost" in report:
        cost = report["replacement_cost"]
        lines.append("replacement cost")
        for name, cents in cost["items_cents"].items():
            line(name, format_cents(cents), 1)
        line("total" if cost["complete"] else "known subtotal",
             format_cents(cost["known_cents"]), 1)
        if cost["missing_prices"]:
            lines.append("  no price for")
            lines.extend(f"    {name}" for name in cost["missing_prices"])
    if "containers" in report:
        lines.append("containers")
        for bag in report["containers"]["containers"]:
            text = f"{weight(bag['load_g'])} of {weight(bag['limit_g'])}"
            line(bag["container"], text + (" OVERLOADED" if bag["overloaded"] else ""), 1)
        if report["containers"]["unassigned"]:
            lines.append("  unassigned")
            for entry in report["containers"]["unassigned"]:
                line(f"row {entry['row']} {entry['item']}", weight(entry["grams"]), 2)
    if "balance" in report:
        lines.append("group loads")
        for person in report["balance"]["people"]:
            numbers = ", ".join(map(str, person["rows"])) or "none"
            line(person["person"], f"{weight(person['load_g'])}  rows {numbers}", 1)
        line("heaviest load", weight(report["balance"]["heaviest_g"]), 1)
    if "upgrades" in report:
        plan = report["upgrades"]
        lines.append("upgrades")
        for pick in plan["choices"]:
            line(f"row {pick['row']} {pick['item']}", f"{pick['option']}, saves "
                 f"{weight(pick['saved_g'])} for {format_cents(pick['cost_cents'])}", 1)
        if not plan["choices"]:
            lines.append("  none")
        line("total saved", weight(plan["saved_g"]), 1)
        line("saved from pack", weight(plan["pack_saved_g"]), 1)
        line("cost", f"{format_cents(plan['cost_cents'])} of "
             f"{format_cents(plan['budget_cents'])}", 1)
    if "weight_bounds" in report:
        bounds = report["weight_bounds"]
        lines.append("weight range")
        for name in ("pack", "worn"):
            line(name, f"{weight(bounds[name + '_low_g'])} to "
                 f"{weight(bounds[name + '_high_g'])}", 1)
        text = dict(within="within budget", over="over budget",
                    uncertain="budget falls inside the range").get(bounds["budget"])
        if text:
            line("budget", text, 1)
    if "resupply" in report:
        trip = report["resupply"]
        lines.append("pack weight leaving each camp")
        for stop in trip["departures"]:
            line(stop["camp"], weight(stop["pack_g"]), 1)
        line("peak", f"{weight(trip['peak_pack_g'])} leaving {trip['peak_camp']}", 1)
        short = trip["shortage"]
        if short:
            lines.append(f"  first shortage: {short['item']} after {short['camp']}, need "
                         f"{short['needed_units']}, have {short['available_units']}")
        else:
            lines.append("  no shortage")
            line("after last leg", weight(trip["closing_pack_g"]), 1)
    return "\n".join(lines)


def escape_markdown(text):
    return "".join("\\" + c if c in "\\`*_[]<>#|~&" else c for c in " ".join(text.split()))


def render_checklist(rows):
    groups = {}
    for row in rows:
        _, count, kind = measure(row)
        worn = " (worn)" if kind == "worn" else ""
        groups.setdefault(row["category"], []).append(
            f"- [ ] {escape_markdown(row['item'])} x{count}{worn}")
    return "\n\n".join(f"## {escape_markdown(name)}\n\n" + "\n".join(entries)
                       for name, entries in groups.items())


def render_category_csv(rows):
    import csv
    import io

    totals = {}
    for row in rows:
        mass, count, kind = measure(row)
        if kind != "worn":
            group = totals.setdefault(row["category"], dict(base=0, consumable=0))
            group[kind] += mass * count
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["category", "base_g", "consumable_g", "total_g"])
    for name, group in totals.items():
        writer.writerow([name, group["base"], group["consumable"], sum(group.values())])
    return stream.getvalue().rstrip("\n")


# Input

def whole(text, name, minimum=0):
    try:
        value = int(text)
    except ValueError:
        raise ValueError(f"{name} must be a whole number: {text}") from None
    if value < minimum:
        raise ValueError(f"{name} must be {minimum} or more: {text}")
    return value


def row_number(text, row_count):
    number = whole(text, "row", 1)
    if number > row_count:
        raise ValueError(f"row {number} is not in the gear list")
    return number


def load(path, fields=FIELDS):
    import csv

    fields = fields.split()
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != fields:
            raise ValueError(f"{path}: expected header {','.join(fields)}")
        rows = []
        for row in reader:
            if None in row or not all(v and v.strip() for v in row.values()):
                raise ValueError(f"{path}: missing or extra field near line {reader.line_num}")
            rows.append({k: v.strip() for k, v in row.items()})
        if not rows:
            raise ValueError(f"{path}: no data rows")
        return rows


def load_names(path):
    with open(path, encoding="utf-8-sig") as stream:
        return stream.read().splitlines()


def options(parser):
    add = parser.add_argument
    add("--limit", type=int, help="pack budget in grams")
    add("--top", type=int, default=3, metavar="N", help="heaviest packed items to list")
    add("--imperial", action="store_true", help="show pounds and ounces in text output")
    add("--counts", action="store_true", help="count units by kind")
    add("--shares", action="store_true", help="show each category's share of pack weight")
    add("--warn-duplicates", action="store_true", help="warn about repeated names on stderr")
    add("--check-records", action="store_true", help="reject conflicting rows for one item")
    add("--required", metavar="FILE", help="text file of required items, one per line")
    add("--tags", metavar="FILE", help="CSV of item,tag")
    add("--activity", action="append", metavar="TAG", help="pack for this tag, repeatable")
    add("--water", nargs=2, metavar=("ITEM", "UNITS"), help="try another quantity")
    add("--compare", metavar="FILE", help="second gear list to compare with")
    add("--consumption", metavar="FILE", help="CSV of day,item,units")
    add("--resupply", metavar="FILE", help="CSV of camp,item,pickup_units,use_units")
    add("--prices", metavar="FILE", help="CSV of item,cents")
    add("--containers", metavar="FILE", help="CSV of row,container,limit_g")
    add("--balance", metavar="FILE", help="CSV of person,initial_g")
    add("--upgrades", metavar="FILE", help="CSV of row,option,new_unit_g,cost_cents")
    add("--budget-cents", type=int, metavar="N", help="spending limit for --upgrades")
    add("--bounds", metavar="FILE", help="CSV of row,low_g,high_g")


REPORT_ONLY = ("counts", "shares", "required", "compare", "consumption", "resupply",
               "prices", "containers", "balance", "upgrades", "bounds")


def check_options(args):
    if bool(args.tags) != bool(args.activity):
        raise ValueError("--tags and --activity must be used together")
    if bool(args.upgrades) != (args.budget_cents is not None):
        raise ValueError("--upgrades and --budget-cents must be used together")
    if args.compare and args.activity:
        raise ValueError("--compare cannot be combined with --activity")
    if args.checklist or args.category_csv:
        used = [f"--{name}" for name in REPORT_ONLY if getattr(args, name)]
        if used:
            mode = "--checklist" if args.checklist else "--category-csv"
            raise ValueError(f"{mode} cannot be combined with {', '.join(used)}")


def build_report(args, selected, row_count, water):
    """selected is {row number: row} and may hold a row emptied by --water."""
    supply = list(selected.values())
    numbered = {n: row for n, row in selected.items() if int(row["quantity"])}
    rows = list(numbered.values())
    report = analyze(rows, limit=args.limit, top=args.top)
    if args.counts:
        report["unit_counts"] = count_units(rows)
    if args.shares:
        report["category_shares_pct"] = category_shares(report)
    if water:
        report["water"] = water
    if args.required:
        report["missing_required"] = missing_required(rows, load_names(args.required))
    if args.compare:
        report["comparison"] = compare(rows, load(args.compare))
    if args.consumption:
        report["consumption"] = simulate_days(supply, load(args.consumption, "day item units"))
    if args.prices:
        report["replacement_cost"] = replacement_cost(rows, load(args.prices, "item cents"))
    if args.containers:
        report["containers"] = fill_containers(
            numbered, load(args.containers, "row container limit_g"), row_count)
    if args.balance:
        report["balance"] = balance(numbered, load(args.balance, "person initial_g"))
    if args.upgrades:
        report["upgrades"] = choose_upgrades(
            numbered, load(args.upgrades, "row option new_unit_g cost_cents"),
            args.budget_cents, row_count)
    if args.bounds:
        report["weight_bounds"] = weight_bounds(
            numbered, load(args.bounds, "row low_g high_g"), row_count, args.limit)
    if args.resupply:
        report["resupply"] = simulate_resupply(
            supply, load(args.resupply, "camp item pickup_units use_units"))
    return report


def main():
    import argparse
    import csv
    import json
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true")
    mode.add_argument("--checklist", action="store_true", help="print a Markdown checklist")
    mode.add_argument("--category-csv", action="store_true", help="print category totals as CSV")
    options(parser)
    args = parser.parse_args()
    try:
        check_options(args)
        rows = load(args.file)
        for row in rows:
            measure(row)
        if args.check_records:
            check_records(rows)
        selected, water = dict(enumerate(rows, 1)), None
        if args.activity:
            selected = select_activities(selected, load(args.tags, "item tag"), args.activity)
        if args.water:
            selected, water = set_water(selected, *args.water)
        report = build_report(args, selected, len(rows), water)
    except (OSError, ValueError, csv.Error, OverflowError) as error:
        parser.error(str(error))
    if args.warn_duplicates:
        for name, numbers in find_duplicates(rows):
            print(f"warning: {name} is listed {len(numbers)} times, rows "
                  + ", ".join(map(str, numbers)), file=sys.stderr)
    carried = [row for row in selected.values() if int(row["quantity"])]
    if args.checklist:
        print(render_checklist(carried))
    elif args.category_csv:
        print(render_category_csv(carried))
    elif args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render(report, args.imperial))


if __name__ == "__main__":
    main()
