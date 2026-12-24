# e4-library-fines: what it tests, and fairness audit

Everyday request: turn a domain expert's email of interacting rules into a tool (like a1, in a new domain).
Every rule is stated in Priya's email; the sample exercises each rule at least once and every listed
misreading changes the sample's output except the sample-consistent ones below.

The correct reading, in one place:
- due = out + 21, moved forward while the day is a Sunday or a holiday (holidays from anywhere in the file).
- For each RENEW in order: if on <= due (the current, moved due date), due = move(on + 21); otherwise ignore.
- end = back, or the report date if still out. If end <= due + 2 calendar days: fine 0. Otherwise fine =
  25 cents x the open days d with due < d <= end.
- fine = min(fine, cost, 1000 cents); junior card (starts with J): fine = floor(fine / 2).
- Per card: total and the number of items with fine > 0; listed if total >= 100 cents; sorted by total
  descending, then card number as text.

Expected outputs come from dev/model.py (Python datetime; independent of the C++ reference, which uses a
days-from-civil count).

## Groups (weight)

- **sample (1):** the email's export, verbatim.
- **due-dates (1):** due on a Sunday after a renewal, a holiday-Saturday-Sunday-holiday chain, Saturday not
  moved, a holiday due date.
- **counting (1):** return on a closed day, still out with the report date on a Sunday, return on the due
  date, a run of holidays inside the late days.
- **grace (1):** exactly 2 days vs 3 days late, grace from the moved due date, still out within grace. Each
  card also has a 2.50 base fine so a wrong grace fine is never hidden by the waiver.
- **renewals (1):** renewal on the due date accepted, the day after refused, chains, renewals onto closed days.
- **caps-junior (1):** cap at cost, cap at $10, halving after the cap with rounding down.
- **totals-order (1):** 0.75 waived, exactly 1.00 listed (adult and junior), ties ordered by card text,
  returned-on-time items not counted, nobody owes (empty output).
- **noise (1):** comments, blank lines, whitespace lines, holidays after the loans, twice, and on a Sunday.
- **calendar (1):** 29 February 2028, the year boundary.
- **combined (2):** random exports, 300 to 30,000 loans, renewals interleaved, holidays anywhere.

Never generated: renewals before the loan line, renewals on or after the return day, returns after the report
date (all ruled out in the email).

## Wrong readings (dev/model.py VARIANTS)

See dev/variant_matrix.txt. Eight readings agree with the sample and are caught only by hidden groups:
grace of 1 or 3 days, renewal strictly before the due date, renewal counted from the old due date, renewed due
date not moved, moving only one day, excluding the report day for items still out, waiving at exactly 1.00.
naive/solution.cpp is `renew-extends-old-due` (score 0.73).
