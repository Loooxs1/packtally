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

## Split gear between hikers

Use `--hikers N` to share the packed gear between N people.

```sh
python packtally.py example.csv --hikers 2
```

Everyone starts with an empty pack. Each unit goes to one person and is never split. The result keeps the heaviest load as low as possible. For the sample gear the loads are 1,980 g and 1,822 g. Worn items are left out. With `--limit`, the budget still applies to the whole pack and not to each hiker.

The tool searches for the exact best split, so it only handles small trips. It accepts 1 to 6 hikers and up to 16 packed units. Six stakes count as six units. Larger inputs give an error.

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
