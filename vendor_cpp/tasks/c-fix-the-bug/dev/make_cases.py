#!/usr/bin/env python3
"""Writes the committed cases of c-fix-the-bug (sample, small, overflow, invalidation).
Expected outputs come from this file's own straightforward oracle (independent of both
reference programs); dev/verify.py then checks both references against them.

Design rule: each group triggers one bug of naive/buggy.cpp and not the other.
- sample, small: totals < 2^31, and the biggest sale happens after the last new store has
  appeared, with stores first seen in increasing id order (so the stale pointer neither
  dangles nor moves). The buggy C++ passes these.
- overflow: same pointer-safe shape, but a store total and/or the day total exceed 2^31-1.
- invalidation: totals small, but the biggest sale's store pointer is invalidated, either by
  later push_backs (reallocation; caught by AddressSanitizer) or by std::sort moving the
  element (prints the wrong store id even without a sanitizer).
"""
from pathlib import Path

root = Path(__file__).resolve().parent.parent / "cases"


def oracle(lines):
    totals, grand, best, best_store = {}, 0, 0, None
    for store, cents in lines:
        totals[store] = totals.get(store, 0) + cents
        grand += cents
        if cents > best:
            best, best_store = cents, store
    out = [f"{s} {totals[s]}" for s in sorted(totals)]
    out += [f"count {len(lines)}", f"total {grand}", f"biggest {best_store} {best}"]
    return "\n".join(out) + "\n"


def write(group, name, lines):
    d = root / group
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.in").write_text(f"{len(lines)}\n" + "".join(f"{s} {c}\n" for s, c in lines))
    (d / f"{name}.out").write_text(oracle(lines))


# sample (the example in prompt.md)
write("sample", "1", [(3, 250), (7, 500), (12, 100), (7, 1000), (12, 1000), (3, 50)])

# small
write("small", "one_transaction", [(5, 77)])
write("small", "one_store_many", [(42, 100 + 37 * i) for i in range(20)])
stores = [10 * (k + 1) for k in range(50)]
write("small", "fifty_stores_late_max",
      [(s, 1000 + s) for s in stores] + [(stores[i % 50], 500 + i) for i in range(100)]
      + [(250, 999999), (40, 12345)])
write("small", "tie_earliest_wins",
      [(1, 5), (2, 5), (3, 5), (2, 900), (3, 900), (1, 900), (3, 10)])
write("small", "big_store_ids",
      [(999999001, 1), (999999002, 2), (1000000000, 3), (999999002, 400), (1000000000, 400)])

# overflow (pointer-safe shape, totals past 2^31 - 1)
write("overflow", "one_store_three_billion", [(7, 1000000000)] * 3)
write("overflow", "just_past_int_max", [(9, 1000000000), (9, 1000000000), (9, 147483648)])
write("overflow", "day_total_only",
      [(1, 600000000), (2, 600000000), (3, 600000000), (4, 600000000), (4, 700000000)])
write("overflow", "one_store_mixed",
      [(11, 5), (22, 6), (33, 7), (44, 8), (55, 9)] + [(33, 900000000)] * 3 + [(22, 1)])

# invalidation (totals small)
write("invalidation", "sorted_away",
      [(30, 10), (20, 20), (10, 30), (30, 5000), (20, 40)])
write("invalidation", "reallocated_after_biggest",
      [(500, 999999)] + [(1000 + k, 1 + k % 97) for k in range(1000)])
write("invalidation", "reallocated_and_sorted",
      [(9999, 888888)] + [(9999 - 7 * (k + 1), 3 + k % 50) for k in range(300)] + [(9999, 1)])
print("cases written")
