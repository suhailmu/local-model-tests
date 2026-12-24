#!/bin/sh
# Writes the generated group cases/large (too big to commit). Deterministic: inputs from dev/make_cases.py
# --large (fixed seeds); expected outputs from the C++ reference, which tasks2/tools/crosscheck.py checks
# against the old program and the Python oracle on the committed groups and on medium random exports.
set -eu
cd "$(dirname "$0")"
mkdir -p build
python3 -I dev/make_cases.py --large
clang++ -std=c++20 -O2 -o build/gen_ref reference/solution.cpp
for f in cases/large/*.in; do
  ./build/gen_ref < "$f" > "${f%.in}.out"
done
