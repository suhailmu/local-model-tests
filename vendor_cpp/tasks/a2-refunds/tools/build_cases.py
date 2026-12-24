#!/usr/bin/env python3
"""Build cases for a2-refunds.

Expected outputs come from oracle() (exact Fractions, Python datetime), independent of the
C++ and Haskell references. Hand-checked expectations are asserted for every hand-designed line.

Group isolation: outside the exact-arithmetic and sample groups, every line is checked to give
the same answer under common floating-point / per-part-rounding formulas, so a model that only
gets the arithmetic wrong fails exact-arithmetic and nothing else. Inside exact-arithmetic, every
line must break at least one of those formulas.

Usage: python3 -I build_cases.py <task_dir>
"""
import calendar
import math
import random
import sys
from datetime import date, timedelta
from fractions import Fraction
from pathlib import Path


def dim(y, m):
    return calendar.monthrange(y, m)[1]


def parse(line):
    cid, plan, price, setup, joined, cancelled = line.split()
    return cid, plan, int(price), int(setup), date.fromisoformat(joined), date.fromisoformat(cancelled)


def parts(plan, j, c):
    """For the normal (after 14 days) rule: (whole months left, unused days, days in cancel month)."""
    d = dim(c.year, c.month)
    u = d - c.day
    if plan == "monthly":
        return 0, u, d
    start_year = c.year if c.month >= j.month else c.year - 1
    end_index = start_year * 12 + (j.month - 1) + 11
    months_left = end_index - (c.year * 12 + c.month - 1)
    return months_left, u, d


def oracle_line(line):
    cid, plan, price, setup, j, c = parse(line)
    day_no = (c - j).days + 1
    if day_no <= 14:
        if plan == "annual":
            return f"{cid} {setup + price}"
        firsts = 0
        x = date(j.year, j.month, 1)
        while True:  # 1sts strictly after the join date, on or before the cancel date
            x = date(x.year + (x.month == 12), x.month % 12 + 1, 1)
            if x > c:
                break
            firsts += 1
        return f"{cid} {setup + price * (1 + firsts)}"
    m, u, d = parts(plan, j, c)
    if plan == "monthly":
        exact = Fraction(price * u, d)
    else:
        exact = Fraction(price, 12) * (m + Fraction(u, d))
    return f"{cid} {math.floor(exact)}"


def naive_answers(line):
    """Answers under common wrong arithmetic. Returns {name: value} (normal rule only)."""
    cid, plan, price, setup, j, c = parse(line)
    if (c - j).days + 1 <= 14:
        return {}
    m, u, d = parts(plan, j, c)
    P = price
    out = {}
    if plan == "monthly":
        out["float P*(u/d)"] = math.floor(P * (u / d))
        out["float P/d*u"] = math.floor(P / d * u)
        out["int32 P*u"] = None  # overflow handled below
        if P * u > 2**31 - 1:
            out["int32 P*u"] = "overflow"
        else:
            del out["int32 P*u"]
    else:
        A = P
        out["float A/12*(m+u/d)"] = math.floor(A / 12 * (m + u / d))
        out["float A/12*m + A/12*u/d"] = math.floor(A / 12 * m + A / 12 * u / d)
        out["float A*m/12 + A*u/(12d)"] = math.floor(A * m / 12 + A * u / (12 * d))
        out["float per-part floor"] = math.floor(A / 12 * m) + math.floor(A / 12 * u / d)
        out["int per-part"] = A * m // 12 + A * u // (12 * d)
        out["int A//12 first"] = (A // 12) * m + (A // 12) * u // d
        if A * (m * d + u) > 2**31 - 1 or A * 12 * d > 2**31 - 1:
            out["int32 A*(m*d+u)"] = "overflow"
    return out


def arithmetic_sensitive(line):
    exact = int(oracle_line(line).split()[1])
    return {k: v for k, v in naive_answers(line).items() if v != exact}


# ---------------------------------------------------------------- hand-designed cases
# Each entry: (line, expected refund). Expected values were worked out by hand from the note.
CASES = {
    "sample": {
        "sample": [
            ("C1001 monthly 2999 4900 2026-01-10 2026-03-12", 1838),
            ("C1002 annual 29900 4900 2025-03-17 2026-07-10", 19129),
            ("C1003 monthly 1500 0 2026-04-03 2026-04-16", 1500),
            ("C1004 monthly 4500 1000 2026-05-20 2026-06-30", 0),
            ("C1005 annual 12000 2500 2026-02-02 2026-02-20", 11285),
        ],
    },
    "month-length": {
        "thirty-and-thirty-one": [
            ("M2001 monthly 3000 500 2025-11-05 2026-04-10", 2000),   # Apr 30: 20 left
            ("M2002 monthly 3100 500 2025-11-05 2026-01-10", 2100),   # Jan 31: 21 left
            ("M2004 monthly 1000 0 2025-06-01 2026-09-15", 500),      # Sep 30: 15 left
            ("M2006 monthly 6200 300 2025-02-11 2025-10-05", 5200),   # Oct 31: 26 left
        ],
        "february-common-year": [
            ("M2003 monthly 2800 500 2025-11-05 2026-02-10", 1800),   # Feb 2026: 18 of 28
            ("M2007 monthly 1400 100 2024-03-15 2027-02-21", 350),    # Feb 2027: 7 of 28
        ],
        "december-and-june": [
            ("M2008 monthly 3100 0 2024-01-15 2025-12-24", 700),      # Dec 31: 7 left
            ("M2009 monthly 3000 0 2024-01-15 2025-06-06", 2400),     # Jun 30: 24 left
        ],
    },
    "leap-year": {
        "february-leap": [
            ("L3001 monthly 5800 0 2027-11-01 2028-02-10", 3800),     # Feb 2028: 19 of 29
            ("L3003 monthly 5800 0 2031-06-01 2032-02-28", 200),      # Feb 2032: 1 of 29
            ("L3004 monthly 5800 0 2030-06-01 2031-02-28", 0),        # Feb 2031: 0 of 28
            ("L3007 monthly 2900 0 2024-01-02 2024-02-05", 2400),     # day 35; Feb 2024: 24 of 29
        ],
        "annual-in-leap-february": [
            ("L3005 annual 12000 0 2027-03-01 2028-02-15", 482),      # plan Mar27-Feb28: 0 months + 14/29
            ("L3006 annual 12000 0 2024-02-10 2024-02-29", 11000),    # 11 months + 0/29
            ("L3008 annual 34800 0 2028-02-29 2029-02-27", 32003),    # joined on 29 Feb; plan Feb29-Jan30: 11 months + 1/28
        ],
    },
    "billing-day": {
        "cancel-on-the-first": [
            ("B4001 monthly 3100 500 2025-08-09 2026-03-01", 3000),   # Mar: 30 of 31 left
            ("B4002 monthly 2800 500 2025-08-09 2026-02-01", 2700),   # Feb 2026: 27 of 28
            ("B4003 annual 36000 0 2025-03-17 2026-03-01", 35903),    # renewal day: 11 months + 30/31
            ("B4006 annual 24000 0 2024-07-05 2025-07-01", 23935),    # renewal day: 11 months + 30/31
        ],
        "cancel-on-the-last-day": [
            ("B4004 annual 36000 0 2025-03-17 2026-02-28", 0),        # last day of plan year
            ("B4005 monthly 1500 0 2025-01-20 2026-05-31", 0),
            ("B4007 annual 36000 0 2025-03-17 2026-03-31", 33000),    # 11 months + 0/31
        ],
    },
    "annual": {
        "plan-year-not-calendar-year": [
            ("A5001 annual 12000 0 2025-03-17 2025-07-10", 7677),     # 7 months + 21/31
            ("A5002 annual 12000 0 2025-11-20 2026-01-15", 9516),     # plan Nov25-Oct26: 9 months + 16/31
            ("A5005 annual 9600 1500 2025-06-30 2025-08-31", 7200),   # 9 months + 0/31
        ],
        "later-plan-years": [
            ("A5003 annual 60000 0 2024-10-05 2026-10-20", 56774),    # plan Oct26-Sep27: 11 months + 11/31
            ("A5004 annual 60000 0 2024-10-05 2026-09-20", 1666),     # plan Oct25-Sep26: 0 months + 10/30
            ("A5006 annual 24000 0 2025-01-31 2027-01-31", 22000),    # joined on the 31st: 11 months + 0/31
        ],
        "joined-on-the-31st": [
            ("A5007 annual 12000 0 2025-05-31 2025-06-30", 10000),    # plan May25-Apr26: 10 months + 0/30
            ("A5008 annual 12000 0 2025-08-31 2026-02-14", 5500),     # plan Aug25-Jul26: 5 months + 14/28
        ],
    },
    "fourteen-days": {
        "window-edges": [
            ("F6001 monthly 2000 1000 2026-01-25 2026-02-07", 5000),  # day 14, crosses Feb 1
            ("F6002 monthly 2000 1000 2026-01-25 2026-02-08", 1428),  # day 15: 20/28
            ("F6008 monthly 1500 900 2026-03-10 2026-03-10", 2400),   # day 1
            ("F6010 monthly 1500 900 2026-03-10 2026-03-23", 2400),   # day 14, no 1st inside
        ],
        "february-window": [
            ("F6003 monthly 2000 1000 2028-02-20 2028-03-04", 5000),  # leap: day 14 = 4 Mar
            ("F6004 monthly 2000 1000 2027-02-20 2027-03-05", 5000),  # common: day 14 = 5 Mar
            ("F6005 monthly 2000 1000 2027-02-20 2027-03-06", 1612),  # day 15: 25/31
            ("F6011 monthly 2000 1000 2028-02-20 2028-03-05", 1677),  # leap: day 15: 26/31
        ],
        "charges-so-far": [
            ("F6006 annual 48000 7500 2026-06-10 2026-06-23", 55500), # day 14: setup + year
            ("F6007 monthly 1500 900 2026-03-31 2026-04-01", 3900),   # day 2, Apr 1 charged
            ("F6009 annual 48000 7500 2026-06-10 2026-06-24", 44800), # day 15: 11 months + 6/30
            ("F6012 monthly 2500 0 2026-12-20 2027-01-02", 5000),     # day 14, Jan 1 charged
        ],
    },
}


def main():
    task = Path(sys.argv[1])
    cdir = task / "cases"
    n = 0
    for group, files in CASES.items():
        for name, rows in files.items():
            lines = []
            for line, want in rows:
                got = int(oracle_line(line).split()[1])
                if got != want:
                    sys.exit(f"{group}/{name}: {line}: oracle {got}, hand {want}")
                sens = arithmetic_sensitive(line)
                if group not in ("sample",) and sens:
                    sys.exit(f"{group}/{name}: {line}: not isolated from arithmetic traps: {sens}")
                lines.append(line)
            write(cdir / group, name, lines)
            n += 1
    # exact-arithmetic: lines where common float / per-part / int32 formulas go wrong.
    # Search a pool, then pick greedily so that every trap kind found is covered at least twice.
    rng = random.Random(21)
    pool = []
    for _ in range(300000):
        plan = rng.choice(["monthly", "annual"])
        j = date(rng.randint(2025, 2034), rng.randint(1, 12), rng.randint(1, 28))
        c = j + timedelta(days=rng.randint(20, 900))
        if c.year > 2035:
            continue
        if plan == "annual" and rng.random() < 0.5:
            price = 12 * rng.randint(1, 833000) + rng.choice([0, 0, 1, 4, 6, 8])  # near-multiples of 12
        else:
            price = rng.choice([rng.randint(100, 99999), rng.randint(1000000, 10000000)])
        line = f"Xtmp {plan} {price} {rng.randint(0, 5000)} {j} {c}"
        sens = arithmetic_sensitive(line)
        if sens:
            pool.append((line, frozenset(sens)))
    cover = {}
    chosen = []
    for kind in sorted({k for _, ks in pool for k in ks}):
        for line, ks in pool:
            if len(chosen) >= 18:
                break
            if kind in ks and cover.get(kind, 0) < 2 and line not in [c for c, _ in chosen]:
                chosen.append((line, ks))
                for k in ks:
                    cover[k] = cover.get(k, 0) + 1
    picked = {"monthly": [], "annual": []}
    for i, (line, ks) in enumerate(chosen):
        line = line.replace("Xtmp", f"X{i:04d}")
        picked[line.split()[1]].append((line, sorted(ks)))
    ea = picked["monthly"] + picked["annual"]
    for i in range(0, len(ea), 4):
        chunk = ea[i:i + 4]
        write(cdir / "exact-arithmetic", f"traps-{i // 4 + 1}", [l for l, _ in chunk])
        n += 1
    with open(task / "tools" / "exact_arithmetic_traps.txt", "w") as f:
        for line, kinds in ea:
            f.write(f"{line}   -> breaks: {', '.join(kinds)}\n")
    # mixed: random lines across the whole input range, expected from the oracle
    rng = random.Random(7)
    for k in range(3):
        lines = []
        for i in range(400):
            plan = rng.choice(["monthly", "annual"])
            j = date(2024, 1, 1) + timedelta(days=rng.randint(0, 4000))
            c = j + timedelta(days=rng.choice([rng.randint(0, 20), rng.randint(0, 1200)]))
            if c > date(2035, 12, 31):
                c = date(2035, 12, 31)
            price = rng.choice([rng.randint(0, 100000), rng.randint(0, 10000000)])
            setup = rng.choice([0, rng.randint(0, 10000), rng.randint(0, 10000000)])
            lines.append(f"R{k}{i:04d} {plan} {price} {setup} {j} {c}")
        write(cdir / "mixed", f"random-{k + 1}", lines)
        n += 1
    prompt = (task / "prompt.md").read_text()
    if (cdir / "sample" / "sample.in").read_text() not in prompt or (cdir / "sample" / "sample.out").read_text() not in prompt:
        sys.exit("prompt.md does not contain the sample input and output verbatim")
    print(f"wrote {n} case files; exact-arithmetic lines: {len(ea)}")


def check_constraints(line):
    cid, plan, price, setup, j, c = parse(line)
    assert plan in ("monthly", "annual"), line
    assert 0 <= price <= 10_000_000 and 0 <= setup <= 10_000_000, line
    assert date(2024, 1, 1) <= j <= c <= date(2035, 12, 31), line


def write(d, name, lines):
    for l in lines:
        check_constraints(l)
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.in").write_text("".join(l + "\n" for l in lines))
    (d / f"{name}.out").write_text("".join(oracle_line(l) + "\n" for l in lines))


if __name__ == "__main__":
    main()
