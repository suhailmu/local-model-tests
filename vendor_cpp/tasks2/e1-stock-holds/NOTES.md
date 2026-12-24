# e1-stock-holds: what it tests, and fairness audit

Everyday request: add a feature to an existing ~150-line program (prompt_cpp.md shows dev/old_program.cpp
verbatim) without changing anything it already does. Spec: Sam's email in prompt.md.

Expected outputs come from dev/model.py, written from the email, independent of reference/solution.cpp.
For old-behaviour cases make_cases.py also asserts the oracle equals the compiled old program byte for byte.

## Groups (weight)

- **sample (1):** the email's test file, verbatim.
- **old-behaviour (2):** only the old commands. Picking order (most stock first, ties by name; a case where
  name order differs), REPORT omissions, MOVE to the same place, COUNT signs, errors and their line numbers
  (blank lines counted), CRLF. *Derivable:* the code itself and "Everything that works today has to keep
  working exactly as it does".
- **holds (1):** available = on hand minus all holds; holds add up per order and sku (`HELD` prints the order's
  total); `REJECT HOLD ... short n`; REPORT's ` held n` per sku. *Derivable:* the HOLD and REPORT bullets.
- **ship-holds (1):** own hold used first, partial use leaves a remainder, others' holds protected, a rejected
  SHIP keeps the hold and its shortfall subtracts the own hold, holds on another sku not used. *Derivable:* the
  SHIP bullet ("n = qty minus own held minus available", "change nothing (the hold stays)", "goes down by the
  units shipped, but not below zero").
- **release (1):** RELEASE frees every sku of the order and prints the units; unknown or repeated release
  prints 0. *Derivable:* the RELEASE bullet.
- **new-errors (1):** malformed HOLD/RELEASE lines are `ERROR line n`, numbering counting blank lines; the
  lower-case `hold` is unknown. *Derivable:* last bullet, and the old program's error handling.
- **combined (2):** random command streams (60 to 20,000 lines). COUNTs that would leave less on hand than is
  held are replaced (the email rules them out).

Never generated: a COUNT below what is held (stated as an assumption in the email).

## Wrong implementations (dev/model.py VARIANTS), groups they fail

See dev/variant_matrix.txt. Every variant fails at least one hidden group besides the sample; four of them
(`short-ignores-own-hold`, `hold-replaces-not-adds`, `rejected-ship-consumes-hold`,
`error-lines-skip-blank-lines`) agree with the sample and are caught only by hidden groups.
naive/solution.cpp is `short-ignores-own-hold` in C++ (score 0.67).

- After Codex review: old-behaviour has `big_quantities` (3,000,000,000 units; a 12-digit quantity accepted, a
  13-digit one an error) and holds has `big_holds`; variant `quantities-as-32-bit-int` fails both.
