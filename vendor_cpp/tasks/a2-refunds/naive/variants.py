#!/usr/bin/env python3
"""Deliberately wrong readings of the a2 refund note, used to check that the case groups catch them.

Usage: python3 -I variants.py <variant> < input
Each variant changes one rule of the correct reading:
  thirty-day-months      every month has 30 days
  cancel-day-refunded    the cancel day is refunded too (days from the cancel day, not after it)
  first-is-free          cancelling on the 1st refunds the whole month (as if not yet charged)
  setup-refunded         the setup fee is refunded after the 14 days as well
  no-fourteen-days       the 14-day rule is ignored
  fourteen-exclusive     day 14 is outside the window
  fourteen-same-month    day number taken from the day of the month only (wrong across a month end)
  fourteen-one-charge    inside 14 days, refunds setup + one period only (misses a 1st inside the window)
  calendar-year          annual plans refund whole months up to December, not to the end of the plan year
  daily-annual           annual refunds pro-rated by days left in a plan year anchored on the join date
  float-arithmetic       computes with doubles: P*(u/d) and A/12*(m+u/d)
  per-part-rounding      annual: rounds the whole-months part and the days part down separately
"""
import calendar
import math
import sys
from datetime import date
from fractions import Fraction

VARIANTS = ["thirty-day-months", "cancel-day-refunded", "first-is-free", "setup-refunded", "no-fourteen-days",
            "fourteen-exclusive", "fourteen-same-month", "fourteen-one-charge", "calendar-year", "daily-annual",
            "float-arithmetic", "per-part-rounding"]
V = sys.argv[1]
if V == "--list":
    print("\n".join(VARIANTS))
    sys.exit(0)
assert V in VARIANTS, V


def dim(y, m):
    return 30 if V == "thirty-day-months" else calendar.monthrange(y, m)[1]


def mi(x):
    return x.year * 12 + x.month - 1


def refund(plan, P, setup, j, c):
    if V == "fourteen-same-month":
        day_no = c.day - j.day + 1 if (c.year, c.month) == (j.year, j.month) else 99
    else:
        day_no = (c - j).days + 1
    limit = 13 if V == "fourteen-exclusive" else 14
    if V != "no-fourteen-days" and day_no <= limit:
        if plan == "annual" or V == "fourteen-one-charge":
            return setup + P
        return setup + P * (1 + mi(c) - mi(j))
    d = dim(c.year, c.month)
    u = d - c.day
    if V == "cancel-day-refunded":
        u += 1
    if V == "first-is-free" and c.day == 1:
        u = d
    extra = setup if V == "setup-refunded" else 0
    if plan == "monthly":
        if V == "float-arithmetic":
            return math.floor(P * (u / d)) + extra
        return math.floor(Fraction(P * u, d)) + extra
    if V == "daily-annual":
        try:
            anniv = date(c.year, j.month, j.day)
        except ValueError:
            anniv = date(c.year, j.month, 28)
        start = anniv if anniv <= c else date(c.year - 1, anniv.month, anniv.day)
        try:
            end = date(start.year + 1, start.month, start.day)
        except ValueError:
            end = date(start.year + 1, start.month, 28)
        return math.floor(Fraction(P * (end - c).days - P, (end - start).days)) + extra
    if V == "calendar-year":
        m = 12 - c.month
    else:
        sy = c.year if c.month >= j.month else c.year - 1
        m = sy * 12 + (j.month - 1) + 11 - mi(c)
    if V == "float-arithmetic":
        return math.floor(P / 12 * (m + u / d)) + extra
    if V == "per-part-rounding":
        return math.floor(Fraction(P * m, 12)) + math.floor(Fraction(P * u, 12 * d)) + extra
    return math.floor(Fraction(P, 12) * (m + Fraction(u, d))) + extra


for line in sys.stdin.read().split("\n"):
    if not line.strip():
        continue
    cid, plan, P, setup, j, c = line.split()
    print(cid, refund(plan, int(P), int(setup), date.fromisoformat(j), date.fromisoformat(c)))
