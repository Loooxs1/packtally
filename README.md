# PackTally

See which gear contributes most to your hiking pack weight.

## Try it locally

Use Python 3.10 or newer from this folder. No dependencies, accounts or network access are required. Use python3 or py if your system needs it.

```sh
python packtally.py example.csv --limit 4000
python packtally.py example.csv --counts
python packtally.py example.csv --shares
python packtally.py example.csv --json
python packtally.py example.csv --warn-duplicates --json
python packtally.py --help
```

The sample pack weighs 3,802 g, leaving 198 g under the chosen budget. The six stakes contribute 72 g to Shelter.

Use `--counts` to sum quantities by kind. The six stakes count as six units. The sample has 10 packed units (8 base plus 2 consumables carried at departure) and 1 worn unit. This option affects text output only. JSON stays unchanged.

Use `--shares` to show each packed category's weight as a percentage of total pack weight, excluding worn gear. Each percentage rounds independently to one decimal place, so the sum may differ slightly from 100%. A zero-weight pack, including an all-worn load, shows no percentages. JSON stays unchanged.

Use `--warn-duplicates` to print one warning to stderr per repeated item name. PackTally ignores surrounding whitespace and case when comparing names. For example, `Tent`, ` tent ` and `TENT` produce one warning. Every row still contributes to the totals, and stdout stays unchanged even with `--json`. A quantity above one in a single row does not trigger a warning.

## Bring your own data

Copy the header exactly and replace the example rows. Use UTF-8 CSV.

```csv
item,category,grams,quantity,kind
Tent,Shelter,980,1,base
Pack,Storage,750,1,base
Water,Hydration,1000,2,consumable
Shoes,Footwear,620,1,worn
Stakes,Shelter,12,6,base
```

Enter whole grams per unit and positive integer quantities. Classify each row as base, consumable or worn. Pack weight includes base gear and consumables. Total weight also includes worn items. Identical packed names combine for ranking. The optional limit is a personal budget in grams. Negative remaining grams indicate an overage.

## Contribute

Browse [20 improvement ideas](ISSUES.md) and the [contribution guide](CONTRIBUTING.md). Run `python -m unittest -v` before submitting changes.

[MIT license](LICENSE)
