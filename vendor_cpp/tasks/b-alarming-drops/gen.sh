#!/bin/sh
# Writes the generated groups cases/medium and cases/large (too big to commit).
# Deterministic: inputs come from dev/gen.py with fixed seeds (own PRNG, no Python random),
# expected outputs from the C++ reference. Safe to re-run; rewrites both groups.
set -eu
cd "$(dirname "$0")"
mkdir -p build cases/medium cases/large
clang++ -std=c++20 -O2 -o build/gen_ref reference/solution.cpp
one() {  # one <group/name> <kind> <n> <seed>
  python3 -I dev/gen.py "$2" "$3" "$4" > "cases/$1.in"
  ./build/gen_ref < "cases/$1.in" > "cases/$1.out"
}
one medium/wide_500k      wide      500000  101
one medium/range1000_500k range1000 500000  102
one medium/steep_500k     steep     500000  103
one large/wide_1m         wide      1000000 201
one large/steep_1m        steep     1000000 202
one large/narrow_1m       narrow    1000000 203
