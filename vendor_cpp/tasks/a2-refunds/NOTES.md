# a2-refunds: fairness audit

The model gets a finance lead's note (prompt.md) with a five-line sample and a worked example.
Every rule below is stated in the note; the hidden cases test its consequences. Quotes are from
prompt.md.

The correct reading, in one place (d = days in the cancel month, u = d - cancel day):
- Day number = cancel date - join date + 1. If it is 14 or less: annual -> setup + price;
  monthly -> setup + price x (1 + number of 1sts after the join month up to the cancel date).
- Otherwise monthly -> floor(price x u / d).
- Otherwise annual -> plan year starts on the 1st of the join month in the most recent year where
  that 1st is on or before the cancel date; m = whole months after the cancel month to the end of
  that plan year; refund = floor(price/12 x (m + u/d)), computed exactly.

Every input line obeys the stated limits (checked by tools/build_cases.py): plan monthly/annual,
price and setup 0..10,000,000 cents, dates 2024-01-01..2035-12-31, cancelled >= joined.

Group isolation: tools/build_cases.py checks every hand-written line outside `sample` and
`exact-arithmetic` against six common wrong-arithmetic formulas (doubles in several orders,
per-part flooring, dividing the annual price by 12 in integers first, 32-bit overflow) and refuses
any line where they would change the answer. So arithmetic mistakes show up in
`exact-arithmetic` (and `sample`/`mixed`) only. Rule mistakes are not isolated as strictly: the
`fourteen-days` group also holds day-15 lines that use the normal rules, so a model with a
month-length error fails it too.

Three hand values I first wrote were wrong (L3008, A5007, A5008: I miscounted the plan year). The
builder's oracle check caught them; I recomputed each by hand and the oracle was right. Every
hand value in build_cases.py now matches the oracle.

## Groups

### sample (weight 1)
The five sample lines from prompt.md, with the worked C1002 example. Shows the monthly formula
(C1001), the annual formula (C1002, C1005), day 14 inside the window (C1003), and the last day of
a month giving 0 (C1004).

### month-length (weight 1)
- Trap: refunds in 30-, 31- and 28-day months.
- Naive readings caught: 30-day months (`thirty-day-months`); refunding the cancel day
  (`cancel-day-refunded`).
- Derivable from: "the monthly price x (days left in the month after the cancel day) / (number of
  days in that month)" and "the cancel day counts as used".
- Competing interpretations considered: (a) "days left" includes the cancel day. Ruled out by "after
  the cancel day" and "the cancel day counts as used". (b) a standard 30-day month. Ruled out by
  "number of days in that month".

### leap-year (weight 1)
- Trap: February 2028 and 2032 have 29 days, 2026/2027/2031 have 28; annual refunds in a leap
  February; an annual customer who joined on 29 February 2028 (plan year starts 1 February).
- Naive readings caught: 28-day February always; anniversary arithmetic that breaks on 29 February.
- Derivable from: "number of days in that month"; "An annual customer's plan year starts on the 1st
  of the month they joined, whatever day of that month they joined (even the 31st, or 29 February)".
- Competing interpretations considered: (a) a 29 February joiner renews on 28 February or 1 March.
  Ruled out by the sentence above: renewal is on the 1st of the join month.

### billing-day (weight 1)
- Trap: cancelling on the 1st (monthly: d-1 days refunded; annual on the renewal 1st: a new plan
  year has started, so 11 months + (d-1)/d); cancelling on the last day of the month or of the plan
  year gives 0 for that part.
- Naive readings caught: cancelling on the 1st refunds the whole month, as if not yet charged
  (`first-is-free`); treating the renewal day as the end of the old plan year.
- Derivable from: "Charges go out at midnight at the start of the 1st, so someone who cancels on the
  1st has already been charged for that month." "They're charged the annual price again on that same
  1st every year, which starts their next plan year." "So cancelling on the last day of a month gets
  nothing back."
- Competing interpretations considered: (a) the charge on the 1st happens after a same-day
  cancellation. Ruled out by "at midnight at the start of the 1st". (b) on the renewal day the
  customer is still in the old plan year. Ruled out by "which starts their next plan year".

### annual (weight 1)
- Trap: whole months are counted to the end of the plan year, not the calendar year (a November
  joiner cancelling in January has 9 months left, not 11); later plan years (renewed in October);
  joining on the 31st.
- Naive readings caught: counting months to December (`calendar-year`); pro-rating by days left in
  a year anchored on the join date (`daily-annual`).
- Derivable from: "every whole month left in their current plan year after the month they cancel
  in, at one twelfth of the annual price per month, plus the days of the cancel month after the
  cancel day, worked out like a monthly plan" and the worked C1002 example.
- Competing interpretations considered: (a) the plan year is anchored on the join date (17 March
  -> 17 March). Ruled out by "starts on the 1st of the month they joined" and the example dates.
  (b) the cancel month counts as a whole month left. Ruled out by "after the month they cancel in"
  and the C1002 example (7 months after July).

### fourteen-days (weight 1)
- Trap: day 14 is inside and day 15 is outside, across a month end (25 January -> 7 February),
  across February in a leap and a common year (20 February -> 4 or 5 March), on the join day itself;
  a monthly charge on a 1st inside the window is refunded too (25 January -> 7 February refunds two
  monthly charges; 31 March -> 1 April likewise; 20 December -> 2 January crosses a year); annual
  refunds setup + the year.
- Naive readings caught: no 14-day rule (`no-fourteen-days`); day 14 excluded
  (`fourteen-exclusive`); day number from the day of the month (`fourteen-same-month`); refunding
  only one monthly charge (`fourteen-one-charge`); keeping the setup fee.
- Derivable from: "The day they sign up is day 1, so someone who joins on 3 March gets this if they
  cancel on or before 16 March, and someone who joins on 25 January gets it up to and including 7
  February." "every cent they've paid us, setup fee and every charge so far (including a monthly
  charge on a 1st that fell inside those 14 days), and not a cent more."
- Competing interpretations considered: (a) "within 14 days" means fewer than 14 days after signing
  up (day 15 inside). Ruled out by "day 1" and both examples. (b) inside the window only the setup
  fee comes back. Ruled out by "every cent ... every charge so far".

### exact-arithmetic (weight 1)
- Trap: lines chosen by search (seed 21) so that each common arithmetic shortcut gives a different
  answer: doubles as P*(u/d) or P/d*u (monthly); A/12*(m+u/d), A/12*m + A/12*u/d, per-part
  flooring, integer A/12 first (annual); 32-bit overflow of A*(m*d+u) with prices up to 10,000,000.
  tools/exact_arithmetic_traps.txt lists each line and which shortcuts it breaks.
- Naive readings caught: `float-arithmetic`, `per-part-rounding`.
- Derivable from: "Work each refund out exactly, and round down to a whole cent only once, at the
  very end. Don't round the parts separately, and never round up" and "price and setup fee are
  whole numbers of cents, from 0 to 10,000,000".
- Competing interpretations considered: (a) round to the nearest cent. Ruled out by "round down"
  and "never round up". (b) round each part. Ruled out by "Don't round the parts separately".

### mixed (weight 1)
Three files of 400 random lines each (seed 7) across the whole input range, including zero prices,
very large setup fees, and same-day cancellations. Expected values from the Python oracle.

## Checks run

`python3 -I tools/build_cases.py .` rebuilds every case. It stops if a hand value disagrees with
the oracle, if a hand line outside sample/exact-arithmetic is sensitive to an arithmetic shortcut,
if a line breaks the stated input limits, or if prompt.md does not contain the sample verbatim.
`python3 -I tools/verify.py . <build_dir>` compiles the C++ reference, runs every case, and runs
each naive variant in naive/variants.py:

| naive variant | groups it fails |
|---|---|
| thirty-day-months | every group |
| cancel-day-refunded | every group |
| first-is-free | billing-day, mixed |
| setup-refunded | every group except leap-year |
| no-fourteen-days | sample, fourteen-days, mixed |
| fourteen-exclusive | sample, fourteen-days, mixed |
| fourteen-same-month | fourteen-days, mixed |
| fourteen-one-charge | fourteen-days, mixed |
| calendar-year | every group except month-length |
| daily-annual | every group except month-length |
| float-arithmetic | exact-arithmetic, mixed |
| per-part-rounding | sample, exact-arithmetic, mixed |
