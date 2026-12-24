# b-alarming-drops: what it tests, and fairness audit

Tests whether the model finds an O(n log n) solution (b[i] = a[i] + i turns the condition into
a strict inversion b[i] > b[j]; count by merge sort or a Fenwick tree), counts in 64 bits, and
reads 10^6 numbers fast enough. C++ only.

## Groups (weight)

- **sample (1):** the two examples from the prompt, verbatim.
- **small (2):** n <= 2000. n=1; n=2 with a fall greater than the hours (1) and equal to them (0);
  all equal; strictly increasing; falls exactly 1 per hour (every transformed value a[i]+i is
  equal, so every pair is a tie and none counts); falls 2 per hour (all 4950 pairs count);
  alternating +-1e9 (differences up to 2e9); random wide; random narrow [-3, 3] (many ties);
  steep. *Derivable:* the strict `a[i] - a[j] > j - i` is in the prompt; Example 1 says a fall of
  2 in 2 hours is not alarming; Example 2 is the all-ties case. Expected outputs come from the
  naive O(n^2) solution, used as an independent brute-force oracle; the reference agrees.
- **medium (2):** n = 500,000: wide random (answer 6.2e10), range +-1000, steep (1.2e11).
  Answers exceed 2^32. *Derivable:* n up to 1,000,000 and the time limit are stated, so n^2/2
  pair checks cannot finish; the answer's size follows from n.
- **large (2):** n = 1,000,000: wide random (2.5e11), steep (5.0e11), narrow +-50 (1.6e7, ties at scale).

medium and large are written by gen.sh (dev/gen.py, own splitmix64 PRNG, fixed seeds; expected
outputs from the C++ reference).

## Limits and calibration (C++ 3 s, 256 MB)

Measured on the M5 Max while other jobs ran (load average 5-12); min of 3 runs where noted.

| Solution | medium (500k) | large, worst case (1M) | Result |
|---|---|---|---|
| reference: merge sort, getchar_unlocked input | 0.06 s | 0.11 s | pass |
| plain O(n log n): std::cin + sync off, vector merge sort (dev/variant_plain.cpp) | 0.54 s | 1.28 s (0.91 s min of 3) | pass |
| naive O(n^2) (naive/solution.cpp) | 18.4 s | killed | fails medium, large |
| reference with 32-bit counters (dev/solution_int32.cpp) | wrong answer | wrong answer | fails medium, large |

libc++'s std::cin is slow on this Mac (about 0.9 s just to read 10^6 integers), so the limit is
set for a plain std::cin solution to pass with 2.3x headroom on its worst single run. The naive
solution is 6x over the limit at medium, so even a vectorised O(n^2) is unlikely to pass.

## Doubts

- O(n log^2 n) and ordered-set solutions also pass; that is intended (the point is to rule out
  O(n^2)). The harness records run time, which ranks the passing solutions.
- Timings were taken on a loaded machine; if the paid run happens on a quiet machine the
  headroom only grows.
