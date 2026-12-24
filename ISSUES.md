# PackTally contribution board

Choose a proposal and check for an existing pull request before starting. Each section can be copied into a GitHub issue.

## 01 · Display pounds and ounces

**Beginner** · Start in `packtally.py`.

Add --imperial for human-readable totals.

**Acceptance test**

4536 g displays about 10 lb 0 oz. Carry rounded 16 oz into a pound and preserve JSON grams.

## 02 · Choose how many items to rank

**Beginner** · Start in `packtally.py`.

Add --top N to customize the heaviest gear list.

**Acceptance test**

N=1 selects water in the example. Reject negative values and allow zero.

## 03 · Count items by kind

**Beginner** · Start in `packtally.py`.

Show units packed, worn and consumed at departure by summing quantities.

**Acceptance test**

Six stakes count as six. Sample has ten packed units and one worn unit.

## 04 · Show category percentages

**Beginner** · Start in `packtally.py`.

Display each category's share of pack weight.

**Acceptance test**

An all-worn load shows no shares and never divides by zero.

## 05 · Explain the pack budget

**Beginner** · Start in `packtally.py`.

Replace negative remaining grams in text with an explicit overage message.

**Acceptance test**

Sample with limit 3500 shows 302 g over. Exact equality reads on budget.

## 06 · Flag duplicate items

**Beginner** · Start in `packtally.py`.

Add optional warnings for repeated names ignoring case and edge spaces.

**Acceptance test**

Tent and tent trigger a warning on stderr without changing totals.

## 07 · Print a checklist

**Beginner** · Start in `packtally.py`.

Render a Markdown checklist grouped by category for packing day.

**Acceptance test**

Six stakes produce one checkbox with quantity six. Mark worn items distinctly.

## 08 · Check required items

**Intermediate** · Start in `packtally.py`.

Compare the list with a plain-text personal checklist.

**Acceptance test**

Report missing names once and allow a worn item to satisfy a requirement.

## 09 · Compare loadouts

**Intermediate** · Start in `packtally.py`.

Show pack-weight changes between two files broken down by item.

**Acceptance test**

Moving a 200 g jacket to worn reduces pack weight by 200 g and leaves total unchanged.

## 10 · Model daily food use

**Intermediate** · Start in `packtally.py`.

Read a separate daily consumption plan and show pack weight each morning.

**Acceptance test**

Three 500 g meals consumed one per day remove 1500 g. Refuse consumption beyond stock.

## 11 · Export a category CSV

**Intermediate** · Start in `packtally.py`.

Write category,base_g,consumable_g,total_g rows.

**Acceptance test**

A mixed category sums correctly. Quoted commas round-trip and worn gear is excluded.

## 12 · Add a water scenario

**Intermediate** · Start in `packtally.py`.

Preview replacing the current water quantity for a named consumable.

**Acceptance test**

Reducing two 1000 g units to one saves 1000 g. Reject ambiguous names.

## 13 · Validate conflicting gear records

**Intermediate** · Start in `packtally.py`.

Detect the same item listed with different unit weights or classifications.

**Acceptance test**

Report both row locations. Repeated identical records remain valid.

## 14 · Filter by activity

**Intermediate** · Start in `packtally.py`.

Read a sidecar file of item tags for trip-specific packing.

**Acceptance test**

Selecting rain includes always-packed items plus rain items once. Unknown tags fail clearly.

## 15 · Estimate replacement cost

**Intermediate** · Start in `packtally.py`.

Join a price list in integer cents by item name.

**Acceptance test**

Multiply unit price by quantity including worn gear. List missing prices separately.

## 16 · Track container capacity

**Intermediate** · Start in `packtally.py`.

Assign items to containers with weight limits in a companion file.

**Acceptance test**

Flag an overloaded bag even when overall pack weight is under budget. Reject double assignment.

## 17 · Balance group gear

**Advanced** · Start in `packtally.py`.

Assign indivisible shared items to minimize the heaviest person's load on small trips.

**Acceptance test**

With empty packs and 800,500,300 g items, two hikers get 800 g each. Document size limits.

## 18 · Optimize upgrades

**Advanced** · Start in `packtally.py`.

Select gear replacements that maximize grams saved within a spending limit.

**Acceptance test**

Allow only one replacement per item. Verify a small case against exhaustive enumeration.

## 19 · Estimate uncertain weights

**Advanced** · Start in `packtally.py`.

Accept per-unit lower and upper mass estimates and propagate bounds.

**Acceptance test**

Two 90–110 g units contribute 180–220 g. Reject inverted bounds and show when a budget falls inside the range.

## 20 · Plan resupply stops

**Advanced** · Start in `packtally.py`.

Simulate a sequence of food pickups and consumption between camps.

**Acceptance test**

Report peak departure weight and the first shortage. Test a pickup that prevents a later shortage.
