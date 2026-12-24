Someone in finance sent the message below. Write the tool they are asking for.

The tool is a command-line program. It reads the CSV file from standard input and writes its answer to standard output. Files can have up to 250,000 transactions.

---

**From:** Marcus (Finance)
**Subject:** category totals from the bank export

Hi,

Every month I download our transactions from the bank as a CSV file and add up the spending per category by hand in a spreadsheet. Could you write a little tool that does it? I'd pipe the file in and paste what it prints into my spreadsheet.

About the file:

- It's the usual Excel-style CSV. Fields are separated by commas. A field that contains a comma, a double quote or a line break is wrapped in double quotes, and a double quote inside it is written twice (`""`). Descriptions often have line breaks in them, because people type notes into the transfer reference, and those notes can even have blank lines in them.
- The first row is the header with the column names. The bank keeps changing the column order and sometimes adds columns, so go by the names, not the positions. The columns I care about are always called exactly `Amount`, `Category` and `Status`, and they're always there.
- Lines usually end with Windows line endings (CR LF), but I've also had files with plain LF. The file ends with a line break, sometimes with a few empty lines after it, and sometimes with no line break at all. Skip empty lines (outside quoted fields, that is).
- When Excel saves the file it often puts a few invisible bytes at the very start (the UTF-8 byte order mark, EF BB BF). They're not part of the first column's name.
- Amounts are in dollars with exactly two decimals and a minus sign for money going out. Amounts of 1,000 or more sometimes have commas between the thousands, and then they're in quotes. This is a business account, so single amounts can be in the millions.
- Leave out rows whose Status is `Pending`: they aren't final yet. Everything else counts.
- If the Category is empty, count it under `Uncategorized`. Category names never contain tabs or line breaks.

What I'd like printed: one line per category with the category, the number of transactions and the total, separated by tabs, sorted by category name as plain text (byte by byte, so capitals come before lower-case letters). Totals have two decimals, a minus sign if negative, and no thousands separators; a zero total is `0.00`. After the categories, one last line: `TOTAL`, the number of transactions counted and their total, also separated by tabs.

Here's a small export (as it looks in a text editor):

```
Date,Description,Amount,Category,Status,Balance
2026-11-02,TESCO STORES 3297,-45.10,Groceries,Posted,"2,954.90"
2026-11-02,"AMAZON MKTPLACE, LUXEMBOURG",-23.99,Shopping,Posted,"2,930.91"
2026-11-03,"Transfer from J SMITH
Ref: rent share",650.00,Income,Posted,"3,580.91"
2026-11-04,"Joe's ""Best"" Pizza",-18.75,Eating out,Posted,"3,562.16"
2026-11-05,SALARY ACME LTD,"3,250.00",Income,Posted,"6,812.16"
2026-11-05,CARD PAYMENT TO UNKNOWN,-9.99,,Posted,"6,802.17"
2026-11-06,TESCO STORES 3297,-61.35,Groceries,Pending,"6,740.82"
2026-11-07,EDF ENERGY,-84.20,"Bills, utilities",Posted,"6,717.97"
2026-11-08,PAYPAL *EBAY SALE,35.00,eBay,Posted,"6,752.97"
2026-11-09,"RENT, FLAT 2","-1,200.00",Housing,Posted,"5,552.97"
```

and what it should print:

```
Bills, utilities	1	-84.20
Eating out	1	-18.75
Groceries	1	-45.10
Housing	1	-1200.00
Income	2	3900.00
Shopping	1	-23.99
Uncategorized	1	-9.99
eBay	1	35.00
TOTAL	9	2552.97
```

Thanks,
Marcus
