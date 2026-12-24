#!/usr/bin/env python3
"""usage: time3.py <binary> <input> [rts...] -> min wall time of 3 runs (stdout discarded)."""
import subprocess, sys, time
binary, inp, extra = sys.argv[1], sys.argv[2], sys.argv[3:]
best = 1e9
for _ in range(3):
    with open(inp, "rb") as f:
        t = time.monotonic(); subprocess.run([binary] + extra, stdin=f, stdout=subprocess.DEVNULL, check=False); best = min(best, time.monotonic() - t)
print(f"{best:.3f}")
