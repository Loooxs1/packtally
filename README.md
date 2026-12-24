# PackTally

See which gear contributes most to your hiking pack weight.

It is one Python file that reads a CSV of your gear. It uses the standard library only and works offline.

## Try it

Use Python 3.10 or newer from this folder. Use `python3` or `py` if your system needs it.

```sh
python packtally.py example.csv --limit 4000
python packtally.py example.csv --json
python packtally.py --help
```

The sample pack weighs 3,802 g, which leaves 198 g under a 4,000 g budget.

## Your gear list

Copy the header exactly and replace the rows. Save as UTF-8 CSV.

```csv
item,category,grams,quantity,kind
Tent,Shelter,980,1,base
Pack,Storage,750,1,base
Water,Hydration,1000,2,consumable
Shoes,Footwear,620,1,worn
Stakes,Shelter,12,6,base
```

Weights are whole grams per unit and quantities are positive integers. Each row is `base`, `consumable` or `worn`. Pack weight is base plus consumable. Total weight also includes worn items.

## Display

```sh
python packtally.py example.csv --imperial
python packtally.py example.csv --top 1
python packtally.py example.csv --counts --shares
python packtally.py example.csv --checklist
python packtally.py example.csv --category-csv
```

- `--limit N` sets a budget in grams. The text says how much is left, `on budget`, or how far over you are. JSON keeps `remaining_g` as a signed number.
- `--imperial` shows pounds and ounces, rounded to the nearest ounce. It only changes the text report.
- `--top N` sets how many of the heaviest packed items to list. The default is 3 and 0 lists none.
- `--counts` counts units by kind as you leave. Six stakes count as six.
- `--shares` shows each category's percent of pack weight to one decimal place. Rounded shares may not add up to exactly 100.
- `--checklist` prints a Markdown checklist grouped by category.
- `--category-csv` prints packed grams by category as CSV.

`--json`, `--checklist` and `--category-csv` can't be used together. The last two also can't be mixed with options that add a section to the report.

## Check the list

```sh
python packtally.py example.csv --warn-duplicates --check-records
python packtally.py example.csv --required examples/required.txt
```

- `--warn-duplicates` prints a warning to stderr for each repeated name. Totals don't change.
- `--check-records` stops with an error if one item is listed with different weights, categories or kinds. Different quantities are fine.
- `--required FILE` reports items from a text file, one per line, that are not in the list. Worn items count.

Names are matched without regard to case or extra spaces here and in every option below.

## Try a different trip

```sh
python packtally.py example.csv --water Water 1
python packtally.py example.csv --tags examples/tags.csv --activity overnight
python packtally.py example.csv --compare examples/daytrip.csv
python packtally.py example.csv --consumption examples/consumption.csv
python packtally.py example.csv --resupply examples/resupply.csv
```

- `--water ITEM UNITS` replaces the quantity of one consumable for this run. Zero is allowed. Your file isn't changed.
- `--tags FILE --activity TAG` packs items with that tag. Repeat `--activity` for more tags. Items tagged `always` and items with no tags are always packed.
- `--compare FILE` shows the second list minus the first, by item.
- `--consumption FILE` shows pack weight each morning before that day's food is used. Days with no entry stay the same. Using more than you have is an error. Day numbers go up to 366.
- `--resupply FILE` walks through camps in file order. At each camp you pick up, leave, then use food on the way to the next one. It reports the heaviest departure and stops at the first shortage. Back to back rows for one camp count as one stop.

## Plan with more files

```sh
python packtally.py example.csv --prices examples/prices.csv
python packtally.py example.csv --containers examples/containers.csv
python packtally.py example.csv --balance examples/people.csv
python packtally.py example.csv --upgrades examples/upgrades.csv --budget-cents 25000
python packtally.py example.csv --bounds examples/bounds.csv --limit 3800
```

| Option | Header | What it does |
| --- | --- | --- |
| `--prices` | `item,cents` | Replacement cost, worn gear included. Items with no price are listed and the total becomes a known subtotal. |
| `--containers` | `row,container,limit_g` | Weight in each bag against its limit. Flags overloaded bags and lists packed rows with no bag. |
| `--balance` | `person,initial_g` | Splits packed rows so the heaviest load is as light as possible. |
| `--upgrades` | `row,option,new_unit_g,cost_cents` | Saves the most grams within `--budget-cents`, with at most one replacement per row. |
| `--bounds` | `row,low_g,high_g` | Low and high pack weight. Says if the budget falls inside the range. |

`row` is the gear row number, starting at 1 for the first row under the header. It stays the same when you filter with `--activity`.

Balancing keeps each row together, so six stakes go to one person. It tries every useful split, so it is limited to 12 packed rows and 4 people. Ties always give the same answer.

Upgrade cost covers the whole row, not one unit. Worn rows can be upgraded too, and the pack saving is shown separately. If two plans save the same weight, the cheaper one wins.

## Tests

```sh
python -m unittest -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) if you want to change something.
