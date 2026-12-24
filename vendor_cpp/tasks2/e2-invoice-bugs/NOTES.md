# e2-invoice-bugs: what it tests, and fairness audit

Everyday request: a bug report from Finance against a ~110-line program (naive/buggy.cpp, shown verbatim in
prompt_cpp.md). Three bugs, none pointed at by line:

1. **Tier limits sorted as text.** `std::map<std::string, double>` orders "10000" before "500". *Derivable:*
   report item 1 (800 calls should be 11.25, prints 10.00) and "tiers can be listed in any order".
2. **Floating-point money.** Doubles, `%.2f` on unrounded lines, TOTAL from unrounded amounts. The fix needs
   exact arithmetic: e.g. 67 x 0.0150 = 1.005 exactly, which must print 1.01, but the double is just below
   1.005. *Derivable:* report item 2 and the Output section ("the exact cost of its units rounded to the
   nearest cent, exact half cents rounding up; the TOTAL is the sum of the rounded line amounts"); prices
   have at most 4 decimals, so cost is an exact integer in 1/10000 dollar.
3. **Idle customers dropped.** *Derivable:* report item 3 and "One invoice per customer".

Expected outputs come from dev/model.py (exact integers; independent of the C++ reference). Its
`float_money` switch reproduces the shipped program in Python and matches the compiled buggy program on the
sample (checked by hand) and in check-tasks (identical pass/fail pattern).

## Groups (weight); each of tiers, rounding and no-usage triggers only its own bug

- **sample (1):** the prompt's example (all three bugs fire).
- **unchanged (1):** prefix-ordered tiers, no half cents, every customer active, other months, unknown
  customers and products, comments, CRLF, prices like `1.00` and `0.5`. The shipped program passes.
- **tiers (1):** limits of different lengths in any order (500/10000; 50/200/1500/12000; 9/10/100), quantities
  on boundaries. No half cents; every customer active.
- **rounding (1):** prefix-safe tiers, every customer active; exact half cents that doubles round down;
  totals that differ when taken from unrounded amounts; a line spanning tiers (rounded once per line).
- **no-usage (1):** customers with nothing billable (no lines, other months only, unknown product only).
- **combined (2):** random price lists (shuffled tiers of mixed lengths), 8 to 300 customers (15% idle), up to
  40,000 usage lines.

## Partial and wrong fixes (dev/model.py VARIANTS)

See dev/variant_matrix.txt. Fixing any two bugs scores 0.43; llround on doubles, rounding the total instead
of summing rounded lines, rounding per tier, and half-even rounding each fail the rounding group.

- After Codex review: unchanged has `listed_order_and_big_month` (customers listed Z-9, A-1, M-5; one month of
  2,148,000,000 units, over 2^31); random cases list customers in shuffled order.
