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

## Choose upgrades

Use `--upgrades` with a CSV of lighter replacements and `--spend` with a limit in cents. The tool picks the set that saves the most grams.

```sh
python packtally.py example.csv --upgrades example-upgrades.csv --spend 40000
```

```csv
item,replacement,grams,cents
Tent,Light tent,700,22000
Tent,Ultralight tent,500,40000
Pack,Frameless pack,450,15000
Stakes,Titanium stakes,6,300
Shoes,Trail runners,500,11000
```

With 40,000 cents it picks the light tent, frameless pack and titanium stakes. They save 616 g for 38,800 cents. The ultralight tent would use the whole limit and save only 480 g.

Each item gets at most one replacement. Grams and cents are per unit, and every unit of the item is replaced, so six stakes cost six times the price. Worn items can be upgraded too, so the savings are for total weight. If two choices save the same amount, the cheaper one wins. Item names must match the gear file exactly.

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
