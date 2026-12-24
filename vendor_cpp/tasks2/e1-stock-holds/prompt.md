# Add stock holds to stockd

`stockd` (below) replays the warehouse's stock commands from standard input and prints what happened. The operations lead sent this request:

---

**From:** Sam (Warehouse Ops)
**Subject:** holds in stockd

Customer service wants to put stock aside for big orders before they ship. Can you add holds to stockd? Everything that works today has to keep working exactly as it does: other tools parse its output.

- New command `HOLD <order> <sku> <qty>`: put qty units of the sku aside for the order. Holds aren't tied to a location. Only available units can be held: available means on hand, minus everything already held for any order. If fewer than qty units are available, print `REJECT HOLD <order> <sku> short <n>`, where n is how many more units it would need, and hold nothing. Otherwise add qty to that order's hold on that sku and print `HELD <order> <sku> <n>`, where n is the order's total hold on that sku now.
- New command `RELEASE <order>`: cancel all of the order's holds, on every sku. Print `RELEASED <order> <n>`, where n is the total number of units released (0 if the order had nothing held).
- `SHIP` changes: units held for the same order and sku count toward the shipment first; the rest has to come from available units, so units held for other orders can't be shipped. If the order's own held units plus the available units are fewer than qty, print the usual `REJECT <order> <sku> short <n>` with n = qty minus own held minus available, and change nothing (the hold stays). Otherwise ship exactly as today (same picking, same SHIP line), and the order's hold on that sku goes down by the units shipped, but not below zero.
- `REPORT` changes: when some units of a sku are held (by any orders), its line gets ` held <n>` at the end, with the total held. Nothing else in the report changes.
- `MOVE` and `COUNT` don't change. You can assume a COUNT never leaves less of a sku on hand than is held.
- A HOLD or RELEASE line with the wrong number of words or a bad quantity is an error, like any other bad line.

Here's a test file I made:

```
RECEIVE SKU-7 40 A1
RECEIVE SKU-7 25 B2
RECEIVE SKU-9 10 A1
HOLD O-100 SKU-7 30
HOLD O-200 SKU-7 30
HOLD O-200 SKU-7 20
SHIP O-300 SKU-7 20
SHIP O-200 SKU-7 25
REPORT
SHIP O-100 SKU-7 30
RELEASE O-200
RELEASE O-200
SHIP O-300 SKU-7 10
MOVE SKU-9 4 A1 C3
HOLD O-400 SKU-9
REPORT
```

and what it should print:

```
HELD O-100 SKU-7 30
HELD O-200 SKU-7 30
REJECT HOLD O-200 SKU-7 short 15
REJECT O-300 SKU-7 short 15
SHIP O-200 SKU-7 A1:25
SKU-7 40 held 35
  A1 15
  B2 25
SKU-9 10
  A1 10
END
SHIP O-100 SKU-7 B2:25 A1:5
RELEASED O-200 5
RELEASED O-200 0
SHIP O-300 SKU-7 A1:10
ERROR line 15
SKU-9 10
  A1 6
  C3 4
END
```

Thanks!
Sam

---

## What to do

Add holds to the program. Reply with the complete new program.
