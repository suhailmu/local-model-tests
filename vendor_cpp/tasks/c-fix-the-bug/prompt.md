# Fix the daily sales report

Our nightly job reads the day's card transactions and prints a sales report per store. It works on normal days but misbehaves on big days. Please fix it.

## Input

- Line 1: N, the number of transactions (1 <= N <= 5,000,000).
- Then N lines, each `store_id amount_cents`, in the order the transactions happened. store_id is an integer from 1 to 1,000,000,000; amount_cents is an integer from 1 to 1,000,000,000.

## Output

- One line per store that had at least one transaction: `<store_id> <total_cents>`, in increasing order of store_id.
- Then `count <N>`.
- Then `total <sum of all amounts>`.
- Then `biggest <store_id> <amount_cents>`: the single largest transaction. If several transactions share the largest amount, the earliest one in the input wins.

## Example

Input:

```
6
3 250
7 500
12 100
7 1000
12 1000
3 50
```

Output:

```
3 300
7 1500
12 1100
count 6
total 2900
biggest 7 1000
```

Stores 7 and 12 both had a 1000-cent sale; store 7's came first, so it is the biggest.

## What to do

Find and fix what is wrong. You may change as much of the program as you need, as long as the output stays exactly as specified above. Reply with the complete fixed program.
