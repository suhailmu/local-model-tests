# e3-bank-csv: what it tests, and fairness audit

Everyday request: parse a messy real-world file (an Excel-style bank export) and aggregate. Every format fact
the tests use is stated in Marcus's message; the sample shows quoting, a line break in a field, doubled
quotes, a thousands separator, an empty category, a Pending row and the byte-order sort.

Expected outputs come from dev/model.py (its own CSV state machine; independent of the C++ reference). The
generated large group is written by gen.sh (`python3 -I dev/make_cases.py --large`, fixed seed).

## Groups (weight)

- **sample (1):** the message's example, verbatim (LF endings, no BOM: a code block cannot show them).
- **quotes (1):** commas and doubled quotes inside quoted fields (also in Category), every field quoted,
  empty quoted fields. *Derivable:* first bullet.
- **line-breaks (1):** LF, CR LF and blank lines inside quoted fields, a break at the end of a field and in the
  middle of a record. *Derivable:* first bullet ("those notes can even have blank lines in them") and "Skip
  empty lines (outside quoted fields, that is)".
- **endings (1):** LF only, CR LF without a final newline, trailing empty lines, mixed endings. *Derivable:*
  third bullet.
- **bom (1):** a BOM in front of a header whose first column is Amount, Category or Status. *Derivable:* fourth
  bullet.
- **columns (1):** other orders, extra columns with quoted commas, quoted header names. *Derivable:* second
  bullet ("go by the names").
- **amounts (1):** separators in negatives and millions, -0.05, zero totals, a category total over 2^31 cents.
  *Derivable:* fifth bullet ("single amounts can be in the millions"), and the output rules.
- **categories (1):** empty -> Uncategorized, byte order (capitals before lower-case, a non-ASCII name last),
  categories differing only in case stay separate, Pending rows never create a line, all rows Pending.
- **large (2, generated):** 200,000 rows with BOM, CR LF, Category as the first column and amounts up to
  10 million; 120,000 rows with LF. Time limit 5 s (reference 0.9 s).

Doubles are exact enough for these magnitudes; no group depends on exact-cents arithmetic beyond 64-bit
range. Never generated: a record with a different number of fields from the header, stray quotes inside
unquoted fields, spaces around values.

## Wrong readings (dev/model.py VARIANTS)

See dev/variant_matrix.txt. `bom-kept`, `fixed-column-order`, `doubled-quotes-kept` and
`blank-line-in-quotes-ends-record` agree with the sample and fail only hidden groups. naive/solution.cpp
reads one physical line per record (score 0.60).

- After Codex review: categories has `other_statuses_count` (Settled, Cleared and empty statuses count; only
  `Pending` is left out); the large rows include them; variant `only-posted-counted` fails. The prompt now
  says category names never contain tabs or line breaks.
