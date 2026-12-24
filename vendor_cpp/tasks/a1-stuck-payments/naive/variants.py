#!/usr/bin/env python3
"""Deliberately wrong readings of the a1 email, used to check that the case groups catch them.

Usage: python3 -I variants.py <variant> < log
Variants (each changes exactly one rule of the correct reading):
  raw-bank-times   treats BANK times as our local time (no UTC conversion)
  no-window        any answer counts, however late
  approved-only    only result=APPROVED counts as hearing back
  sandbox-on-line  looks for env=sandbox on every line of the payment, not only CREATE (so never on SEND)
  no-grace         flags payments whose latest try is still inside the 15 minutes
  latest-try-only  only an answer to the latest try counts
  order-by-id      sorts the output by payment id
  now-ours-only    takes "now" from our own lines only, ignoring BANK lines
  notify-counts    treats a NOTIFY line for the payment as hearing back
  literal          the literal reading: any later line naming the payment clears it, no sandbox, no grace, by id
"""
import re
import sys
from datetime import datetime, timedelta

VARIANTS = ["raw-bank-times", "no-window", "approved-only", "sandbox-on-line", "no-grace",
            "latest-try-only", "order-by-id", "now-ours-only", "notify-counts", "literal"]
V = sys.argv[1]
if V == "--list":
    print("\n".join(VARIANTS))
    sys.exit(0)
assert V in VARIANTS, V
OFF = timedelta(hours=5)
RE_OUR = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) [A-Z]+( .*)?$")
RE_CREATE = re.compile(r"^(\S+ \S+) CREATE pay=(\S+) merchant=(\S+) amount=(\d+)( env=sandbox)?$")
RE_SEND = re.compile(r"^(\S+ \S+) SEND pay=(\S+) try=(\d+)$")
RE_BANK = re.compile(r"^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})Z BANK pay=(\S+) try=(\d+) result=(\S+)$")
RE_NOTIFY = re.compile(r"^(\S+ \S+) NOTIFY pay=(\S+)")

created, sends, replies, notifies = {}, {}, [], set()
now = None
for line in sys.stdin.read().split("\n"):
    t = None
    mb = RE_BANK.match(line)
    if mb:
        t = datetime.strptime(mb.group(1) + " " + mb.group(2), "%Y-%m-%d %H:%M:%S")
        if V not in ("raw-bank-times",):
            t -= OFF
        replies.append((mb.group(3), int(mb.group(4)), t, mb.group(5)))
        if V == "now-ours-only":
            t = None
    elif RE_OUR.match(line):
        t = datetime.strptime(RE_OUR.match(line).group(1), "%Y-%m-%d %H:%M:%S")
        mc, ms, mn = RE_CREATE.match(line), RE_SEND.match(line), RE_NOTIFY.match(line)
        if mc:
            created[mc.group(2)] = (mc.group(3), int(mc.group(4)), mc.group(5) is not None)
        elif ms:
            sends.setdefault(ms.group(2), {})[int(ms.group(3))] = datetime.strptime(ms.group(1), "%Y-%m-%d %H:%M:%S")
        elif mn:
            notifies.add(mn.group(2))
    if t is not None and (now is None or t > now):
        now = t

heard = set()
for pay, tr, t, res in replies:
    tries = sends.get(pay, {})
    st = tries.get(tr)
    if st is None:
        continue
    if V == "approved-only" and res != "APPROVED":
        continue
    if V == "latest-try-only" and tr != max(tries):
        continue
    if V in ("no-window", "literal") or timedelta(0) <= t - st <= timedelta(minutes=15):
        heard.add(pay)
if V in ("notify-counts", "literal"):
    heard |= notifies

rows = []
for pay, tries in sends.items():
    if pay not in created:
        continue
    merch, amt, sandbox = created[pay]
    if V in ("sandbox-on-line", "literal"):
        sandbox = False  # the SEND lines never carry env=sandbox
    if sandbox or pay in heard:
        continue
    latest = max(tries.values())
    if V not in ("no-grace", "literal") and now - latest < timedelta(minutes=15):
        continue
    first = min(tries.values())
    key = (pay,) if V in ("order-by-id", "literal") else (first, pay)
    rows.append((key, f"{pay} {merch} {amt // 100}.{amt % 100:02d} {len(tries)}"))
rows.sort()
sys.stdout.write("".join(r[1] + "\n" for r in rows))
