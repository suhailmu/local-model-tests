#!/bin/sh
# Writes the generated group cases/large (too big to commit). Deterministic: dev/make_cases.py --large uses
# fixed seeds; expected outputs come from the Python oracle dev/model.py (cross-checked against the C++
# reference by tasks2/tools/crosscheck.py).
set -eu
cd "$(dirname "$0")"
python3 -I dev/make_cases.py --large
