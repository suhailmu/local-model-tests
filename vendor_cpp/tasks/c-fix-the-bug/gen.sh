#!/bin/sh
# Writes the generated group cases/large (too big to commit). Deterministic: inputs from
# dev/gen.cpp (own splitmix64 PRNG, fixed seeds), expected outputs from the C++ reference.
set -eu
cd "$(dirname "$0")"
mkdir -p build cases/large
clang++ -std=c++20 -O2 -o build/gen dev/gen.cpp
clang++ -std=c++20 -O2 -o build/gen_ref reference/solution.cpp
one() {  # one <name> <transactions> <stores> <seed>
  ./build/gen "$2" "$3" "$4" > "cases/large/$1.in"
  ./build/gen_ref < "cases/large/$1.in" > "cases/large/$1.out"
}
one day_2m_10000_stores 2000000 10000 301
one day_1m_100_stores   1000000 100   302
