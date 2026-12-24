# PackTally

See which gear contributes most to your hiking pack weight.

## Try it locally

Use Python 3.10 or newer from this folder. No dependencies, accounts or network access are required. Use python3 or py if your system needs it.

```sh
python packtally.py example.csv --limit 4000
python packtally.py example.csv --json
python packtally.py --help
```

The sample pack weighs 3,802 g, leaving 198 g under the chosen budget. The six stakes contribute 72 g to Shelter.

## Estimate uncertain weights

Use `--estimates` with a CSV of the lowest and highest grams per unit for items you are not sure about.

```sh
python packtally.py example.csv --limit 4000 --estimates example-estimates.csv
```

```csv
item,low_g,high_g
Tent,950,1010
Water,900,1100
Stakes,10,14
```

The sample pack weighs 3,560 to 4,044 g. The 4,000 g budget is inside that range, so `budget_check` says `uncertain`. It says `fits` if even the highest weight is within the budget and `over` if even the lowest weight is above it. It only appears with `--limit`.

Items not in the file count as exact. The other figures still use the grams in your gear file, which must be within the estimate. Reversed, repeated or unknown estimates give an error.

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
