#!/usr/bin/env python3
"""Deterministic generator for b-alarming-drops (no use of Python's random module,
so the bytes are identical on every machine and Python version).

usage: gen.py <kind> <n> <seed>   -> writes one input file to stdout
kinds: wide (|a| <= 1e9), narrow (a in [-50, 50]), steep (falls 3 per hour, +-1 noise),
       range<R> (a in [-R, R])
"""
import sys

MASK = (1 << 64) - 1


def splitmix64(state):
    while True:
        state = (state + 0x9E3779B97F4A7C15) & MASK
        z = state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        yield z ^ (z >> 31)


def main():
    kind, n, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    rng = splitmix64(seed)
    if kind == "wide":
        vals = [next(rng) % 2000000001 - 1000000000 for _ in range(n)]
    elif kind == "narrow":
        vals = [next(rng) % 101 - 50 for _ in range(n)]
    elif kind == "steep":
        vals = [1000000000 - 3 * i + (next(rng) % 3 - 1) for i in range(n)]
    elif kind.startswith("range"):
        r = int(kind[5:])
        vals = [next(rng) % (2 * r + 1) - r for _ in range(n)]
    else:
        sys.exit("unknown kind " + kind)
    out = sys.stdout
    out.write(f"{n}\n")
    out.write(" ".join(map(str, vals)))
    out.write("\n")


if __name__ == "__main__":
    main()
