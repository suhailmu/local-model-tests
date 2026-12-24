#!/usr/bin/env python3
"""Writes the committed small cases (inputs only); expected outputs come from the
naive O(n^2) solution, which is the ground truth at this size (run make_small.sh)."""
import subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
small = here.parent / "cases" / "small"
small.mkdir(parents=True, exist_ok=True)

def gen(kind, n, seed):
    return subprocess.run([sys.executable, "-I", str(here / "gen.py"), kind, str(n), str(seed)],
                          capture_output=True, text=True, check=True).stdout

cases = {
    "n1": "1\n42\n",
    "n2_alarming": "2\n5 3\n",
    "n2_tie": "2\n5 4\n",
    "all_equal": "10\n" + " ".join(["5"] * 10) + "\n",
    "increasing": "50\n" + " ".join(str(i * 7 - 100) for i in range(50)) + "\n",
    "minus_one_per_hour_ties": "100\n" + " ".join(str(100 - i) for i in range(100)) + "\n",
    "minus_two_per_hour": "100\n" + " ".join(str(1000 - 2 * i) for i in range(100)) + "\n",
    "extremes_alternating": "7\n" + " ".join(["1000000000", "-1000000000"] * 3 + ["1000000000"]) + "\n",
    "wide_random_2000": gen("wide", 2000, 31),
    "narrow_random_2000_many_ties": gen("range3", 2000, 32),
    "negative_drift_2000": gen("steep", 2000, 33),
}
for name, text in cases.items():
    (small / f"{name}.in").write_text(text)
print(len(cases), "small inputs written")
