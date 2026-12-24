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

## Check container limits

Use `--containers` with a second CSV that says which container each item goes in.

```sh
python packtally.py example.csv --limit 4000 --containers example-containers.csv
```

```csv
item,container,limit_g
Tent,Main compartment,3000
Stakes,Main compartment,3000
Water,Bottle pocket,1800
```

The sample pack is under its 4,000 g budget, but the bottle pocket is over its own limit by 200 g. Pack is not in the file, so it is listed under `unassigned`.

List each item once. Its full quantity goes in that container. Repeat the same limit on every row for a container. Item names must match the gear file exactly, including case. Repeated items, unknown items, worn items and mismatched limits give an error.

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
