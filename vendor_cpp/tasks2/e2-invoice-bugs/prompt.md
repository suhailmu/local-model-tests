# Fix the monthly invoices

Our invoicer prints each customer's usage invoice for the month. Finance has reported problems with it (below). Please fix it.

## Bug report from Finance

1. Since we added the 500-call tier to the api price list this month, api lines are wrong. Acme used 800 api calls in November: by the price list that's 500 at 0.0150 plus 300 at 0.0125, so 11.25, but the invoice says 10.00.
2. We check invoices by hand: we round each invoice line to the nearest cent (an exact half cent rounds up) and add up the rounded lines to get the TOTAL. For some customers a line, or the TOTAL, comes out a cent different from ours. This was happening before the price change too.
3. Customers who used nothing billable this month don't get an invoice at all. Every customer must get one every month; with no usage it's just the INVOICE line and TOTAL 0.00.

## Input

- `MONTH yyyy-mm`: the month to invoice. It comes first.
- `PRICE <product> <limit> <unit price>`: one tier of a product's price list. Price lists are graduated: units up to the first limit are charged at that tier's price, the units above it up to the next limit at the next tier's price, and so on; `*` is the tier for every unit above the highest limit. Every product has a `*` tier; tiers can be listed in any order. Limits are whole numbers up to 1,000,000; unit prices are in dollars with at most 4 decimal places (for example `0.0125`, `0.5`, `2`).
- `CUSTOMER <id> <name>`: the name is the rest of the line.
- `USE <yyyy-mm-dd> <customer id> <product> <quantity>`: quantities are whole numbers from 1 to 1,000,000. Usage in other months, for customers we don't know, or for products with no price list is ignored.
- Lines starting with `#` are comments. Lines may end in CR LF. Up to 100,000 lines.

## Output

One invoice per customer, in the order the customers are listed: `INVOICE <id> <name> <month>`, then one line per product the customer used this month, in product-name order: two spaces, the product, the month's total quantity, and the amount; then two spaces and `TOTAL` with the invoice total. A line's amount is the exact cost of its units rounded to the nearest cent, exact half cents rounding up; the TOTAL is the sum of the rounded line amounts. Amounts have two decimals.

## Example

Input:

```
MONTH 2026-11
# price lists: units up to the limit at that price; * is every unit above the highest limit
PRICE api 500 0.0150
PRICE api 10000 0.0125
PRICE api * 0.0100
PRICE storage * 0.0230
PRICE sms 1000 0.0350
PRICE sms * 0.0300
CUSTOMER C-1 Acme Ltd
CUSTOMER C-2 Birch & Sons
CUSTOMER C-3 Cobalt Labs
USE 2026-11-02 C-1 api 600
USE 2026-11-02 C-1 storage 40
USE 2026-11-03 C-2 api 67
USE 2026-11-15 C-1 api 200
USE 2026-10-31 C-3 api 100
USE 2026-11-20 C-2 sms 3
USE 2026-11-21 C-9 api 50
```

Correct output:

```
INVOICE C-1 Acme Ltd 2026-11
  api 800 11.25
  storage 40 0.92
  TOTAL 12.17
INVOICE C-2 Birch & Sons 2026-11
  api 67 1.01
  sms 3 0.11
  TOTAL 1.12
INVOICE C-3 Cobalt Labs 2026-11
  TOTAL 0.00
```

## What to do

Find and fix what is wrong. Keep the input and output formats exactly as described. Reply with the complete fixed program.
