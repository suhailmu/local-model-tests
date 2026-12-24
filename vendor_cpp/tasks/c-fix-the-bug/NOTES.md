# c-fix-the-bug: what it tests, and fairness audit

The model gets a 47-line C++ program (naive/buggy.cpp, shown verbatim in prompt_cpp.md) and a
symptom report. Two real bugs:

1. **Overflow:** `int` totals. A store's total and the day's total pass 2^31-1 (amounts go up to
   1e9). *Derivable:* the input bounds in the prompt, and the symptom "we have seen negative totals".
2. **Stale pointer:** `biggestStore` points into `stores`. A later push_back reallocates (use after
   free; AddressSanitizer reports it), and std::sort moves the elements (a wrong store id even
   without a sanitizer). *Derivable:* the code itself, the symptom "sometimes crashes", the
   disclosure that a sanitizer build is run, and the precise definition of the `biggest` line.

## Groups (weight); dev/make_cases.py builds each to trigger one bug only

- **sample (1):** the prompt's example, including a tie on the largest amount (earliest wins).
  No overflow, and the pointer is safe. The buggy program passes.
- **small (1):** one transaction; one store; 50 stores, then a late maximum; a three-way tie;
  store ids near 1e9. Totals < 2^31; pointer safe. The buggy program passes.
- **overflow (2):** a store total of 3e9; a total of exactly 2^31 (2,147,483,648); a day total over
  2^31 while every store stays under; a mixed case. Pointer safe.
- **invalidation (2):** sorted_away (stores first seen 30, 20, 10; the biggest sale comes after the
  last new store, so std::sort moves it: wrong id in the plain build); reallocated_after_biggest
  (biggest sale first, then 1,000 new stores: use after free); reallocated_and_sorted. Totals small.
- **large (2):** written by gen.sh: 2,000,000 transactions over 10,000 stores, and 1,000,000 over 100
  stores. Both bugs fire.

Expected outputs of the committed groups come from make_cases.py's own oracle (independent of the
reference). The large outputs come from the C++ reference, cross-checked against an independent
Python oracle (both agree).

## Pass/fail matrix (plain build; sanitizer build on the non-generated groups)

| Program | sample | small | overflow | invalidation | large | Score | Sanitizer |
|---|---|---|---|---|---|---|---|
| reference/solution.cpp | P | P | P | P | P (6.1 s worst) | 8/8 | 6/6, clean |
| naive/buggy.cpp | P | P | F | F | F | 2/8 | 2/6 |
| dev/fix_overflow_only.cpp | P | P | P | F | F | 4/8 | 4/6 |
| dev/fix_pointer_only.cpp | P | P | F | P | F | 4/8 | 4/6 |

So the groups show which bug a model fixed.

## Limits (30 s, 256 MB)

The program reads with std::cin, which on this Mac needs 5.7 s for a 2M-line day (min of 3, under
load); scanf needs well under a second. The limit is deliberately generous: this task tests
correctness and memory safety, not speed. The large day was cut from 5M to 2M lines because a
std::cin fix took 18 s on 5M lines under machine load. The prompt states the limits, the
sanitizer build, and that any amount of rewriting is allowed if the output is identical.

## Doubts

- The symptoms do not name the `biggest` line; the model has to find the pointer bug by reading
  the code. That is fair for a bug-fix task, since both bugs are visible in 47 lines.
- What the plain build prints after a use after free depends on the machine; here
  reallocated_after_biggest prints a garbage id, but the sanitizer build is the reliable check.
  sorted_away fails the plain build reliably.
- Per the coordinator: the harness reports task c separately and does not let it alone rule a
  model out.
