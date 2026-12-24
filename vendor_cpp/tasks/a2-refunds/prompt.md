Our finance lead wrote the note below about refunds. Write the program it describes.

The program reads the cancellations from standard input and writes the refunds to standard output.

---

**From:** Priya (Finance)
**Subject:** refund rules for the cancellations tool

Hi! Here are the rules for working out refunds when someone cancels. The tool gets a list of cancellations and should tell us how much to refund each person.

**How we bill**

- Everyone is billed on the 1st of the month. Charges go out at midnight at the start of the 1st, so someone who cancels on the 1st has already been charged for that month.
- When someone signs up, we charge them the one-off setup fee plus the full price for their first month (monthly plan) or their first year (annual plan), straight away. No part-months on the way in, whatever day they join.
- Monthly customers are then charged the monthly price on the 1st of every month after the month they joined.
- An annual customer's plan year starts on the 1st of the month they joined, whatever day of that month they joined (even the 31st, or 29 February). They're charged the annual price again on that same 1st every year, which starts their next plan year. For example: join on 17 March 2025, and the first plan year is 1 March 2025 to 28 February 2026; they're charged again on 1 March 2026, starting the plan year 1 March 2026 to 28 February 2027.

**When someone cancels**

- They keep access until the end of the day they cancel, so the cancel day counts as used. We refund what they've paid for but won't get to use.
- Monthly plan: we refund the days of the current month after the cancel day. The refund is the monthly price × (days left in the month after the cancel day) ÷ (number of days in that month). So cancelling on the last day of a month gets nothing back.
- Annual plan: we refund every whole month left in their current plan year after the month they cancel in, at one twelfth of the annual price per month, plus the days of the cancel month after the cancel day, worked out like a monthly plan with one twelfth of the annual price as the monthly price.
- The setup fee is never refunded...
- ...except in the first 14 days. Anyone who cancels within their first 14 days gets back every cent they've paid us, setup fee and every charge so far (including a monthly charge on a 1st that fell inside those 14 days), and not a cent more. The day they sign up is day 1, so someone who joins on 3 March gets this if they cancel on or before 16 March, and someone who joins on 25 January gets it up to and including 7 February. Inside the 14 days this rule replaces the normal ones.
- Work each refund out exactly, and round down to a whole cent only once, at the very end. Don't round the parts separately, and never round up; we'd rather be a fraction of a cent short than over.

**The file**

One cancellation per line, fields separated by single spaces:

```
<customer id> <plan> <price> <setup fee> <joined> <cancelled>
```

- plan is `monthly` or `annual`. For monthly plans the price is the monthly price; for annual plans it's the price for the whole year.
- price and setup fee are whole numbers of cents, from 0 to 10,000,000.
- joined and cancelled are dates written YYYY-MM-DD, between 2024-01-01 and 2035-12-31, and cancelled is never before joined.
- Up to 10,000 lines.

For each line, print the customer id, a space, and the refund in whole cents, in the same order as the input.

Example input:

```
C1001 monthly 2999 4900 2026-01-10 2026-03-12
C1002 annual 29900 4900 2025-03-17 2026-07-10
C1003 monthly 1500 0 2026-04-03 2026-04-16
C1004 monthly 4500 1000 2026-05-20 2026-06-30
C1005 annual 12000 2500 2026-02-02 2026-02-20
```

Expected output:

```
C1001 1838
C1002 19129
C1003 1500
C1004 0
C1005 11285
```

(C1002, for instance: their current plan year runs from 1 March 2026 to 28 February 2027; after July there are 7 whole months left, plus 21 of July's 31 days, so the refund is 29900 ÷ 12 × (7 + 21/31) = 19129.56..., rounded down to 19129.)

Thanks,
Priya
