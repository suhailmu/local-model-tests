A librarian sent the email below. Write the tool she is asking for.

The tool is a command-line program. It reads the export from standard input and writes its answer to standard output. Exports can have up to 100,000 lines.

---

**From:** Priya (Circulation, Eastside Library)
**Subject:** overdue fines report

Hi,

Our old system used to work out overdue fines and the new one doesn't, so I've been doing them by hand. Could you write something that reads the nightly export and prints what each card owes? Our rules:

- You can keep an item for 21 days, so an item that went out on 1 March is due on 22 March.
- We're closed on Sundays and on holidays. If an item would be due on a day we're closed, it's due on the next day we're open instead.
- Renewals: a renewal made on or before the day an item is due makes it due 21 days after the day of the renewal (again moved to the next open day if we're closed that day). The export also has renewal attempts made after the item was already overdue. Those were refused, so ignore them.
- The fine is 25 cents for each late day that we were open. The late days are the days after the due date, up to and including the day the item came back. Days we were closed don't count. If it hasn't come back yet, count up to and including the report date.
- Grace period: if an item comes back no more than 2 days after it was due (counting every day, open or closed), there's no fine at all. If it comes back later than that, the fine counts all the late open days, including those first 2 days. Items that are still out work the same way: no fine yet if the report date is no more than 2 days after the due date.
- An item's fine is never more than its replacement cost, and never more than $10.00.
- Junior cards (the card number starts with J) pay half. Work out the item's fine, cap it, then halve it, rounding down to the cent.
- If a card owes less than $1.00 in total, we let it go: leave that card off the report. $1.00 or more goes on.

About the export:

- The first line is always REPORT with the report date.
- LOAN lines have the card number, the item number, the day it went out, its replacement cost in dollars and cents, and, only if it has come back, back= with the day it came back. Each item has only one LOAN line in an export, and it comes before any RENEW lines for that item.
- RENEW lines have the item and the day of the renewal (or of the refused attempt). An item's RENEW lines are in date order, and they're all from days when the item was still out.
- HOLIDAY lines can be anywhere in the export, and sometimes the same holiday is listed twice.
- Lines starting with # are comments. Skip them, and skip blank lines.
- Dates are real calendar dates, written yyyy-mm-dd. Items never come back before they went out or after the report date. Card numbers are a letter and four digits.

What I'd like printed: one line per card that owes money, with the card number, how many of that card's items have a fine, and the total the card owes in dollars and cents, separated by single spaces. Biggest total first; if two cards owe the same, the lower card number first (just compare them as text). If nobody owes anything, print nothing.

Here's a small export:

```
REPORT 2026-12-11
# nightly export 2026-12-11 23:00
LOAN card=A1001 item=B5512 out=2026-10-02 cost=24.99 back=2026-11-02
LOAN card=A1001 item=B6620 out=2026-11-10 cost=18.50
LOAN card=J2002 item=B7781 out=2026-10-01 cost=12.00 back=2026-11-28
LOAN card=A1003 item=B8890 out=2026-11-05 cost=30.00 back=2026-11-30
LOAN card=A1003 item=B8891 out=2026-11-05 cost=30.00 back=2026-12-07
RENEW item=B6620 on=2026-11-28
LOAN card=A1004 item=B9001 out=2026-10-14 cost=3.50 back=2026-12-10
LOAN card=A1005 item=B9100 out=2026-11-12 cost=40.00 back=2026-12-09
LOAN card=A1007 item=B9150 out=2026-11-09 cost=22.00 back=2026-12-03
RENEW item=B9100 on=2026-12-04

HOLIDAY 2026-11-26
LOAN card=J2006 item=B9200 out=2026-09-01 cost=40.00
HOLIDAY 2026-11-26
```

It should print:

```
J2006 1 5.00
J2002 1 3.87
A1004 1 3.50
A1003 2 2.50
A1001 1 2.00
A1005 1 1.25
```

(26 November was Thanksgiving, so we were closed.)

Thanks so much!
Priya
