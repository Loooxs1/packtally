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

## Estimate replacement cost

Use `--prices` with a second CSV that lists unit prices in whole cents.

```sh
python packtally.py example.csv --prices example-prices.csv
```

```csv
item,cents
Tent,24999
Pack,17950
Shoes,12000
Stakes,350
```

Item names must match the gear file exactly, including case. Each price is multiplied by the quantity, and worn gear counts too. The sample gear costs 57,049 cents to replace. Water has no price, so it is listed under `missing_prices` and left out of the total. Prices for gear you did not list are ignored. Negative, repeated or fractional prices give an error.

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
