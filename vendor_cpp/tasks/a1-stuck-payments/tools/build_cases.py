#!/usr/bin/env python3
"""Build cases for a1-stuck-payments.

Cases are written in a small DSL with all times in OUR local clock (UTC-5).
BANK lines are rendered in UTC (local + 5 h), as the prompt describes.
Expected outputs come from oracle() below, which works on the rendered TEXT,
independently of the C++ and Haskell references (three-way cross-check in verify.py).

Usage: python3 -I build_cases.py <task_dir>
"""
import random
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

OFFSET = timedelta(hours=5)  # UTC = local + 5h
BASE_DATE = "2026-12-03"


def ts(t):
    """'HH:MM:SS' (on BASE_DATE) or 'YYYY-MM-DD HH:MM:SS' -> datetime (local)."""
    if len(t) == 8:
        t = BASE_DATE + " " + t
    return datetime.strptime(t, "%Y-%m-%d %H:%M:%S")


def our(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def bank(dt_local):
    return (dt_local + OFFSET).strftime("%Y-%m-%dT%H:%M:%SZ")


def render(dsl):
    """DSL lines -> log text. Time tokens may contain a space (date + time), so parse carefully."""
    out = []
    for raw in dsl.strip("\n").split("\n"):
        line = raw.strip()
        if line.startswith("RAW"):
            out.append(raw.split("RAW", 1)[1][1:] if len(raw.split("RAW", 1)[1]) > 0 else "")
            continue
        if not line:
            continue
        kind, rest = line.split(" ", 1)
        m = re.match(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}|\d{2}:\d{2}:\d{2})\s*(.*)$", rest)
        t, args = m.group(1), m.group(2).split()
        dt = ts(t)
        if kind == "C":
            pay, merch, amt = args[:3]
            s = f"{our(dt)} CREATE pay={pay} merchant={merch} amount={amt}"
            if len(args) > 3 and args[3] == "sandbox":
                s += " env=sandbox"
            out.append(s)
        elif kind == "S":
            pay, tr = args
            out.append(f"{our(dt)} SEND pay={pay} try={tr}")
        elif kind == "B":
            pay, tr, res = args
            out.append(f"{bank(dt)} BANK pay={pay} try={tr} result={res}")
        elif kind == "H":
            out.append(f"{our(dt)} HEARTBEAT ok")
        elif kind == "N":
            (pay,) = args
            out.append(f"{our(dt)} NOTIFY pay={pay} email=sent")
        else:
            raise ValueError(raw)
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- oracle (spec in Python)
RE_OUR = re.compile(r"^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}:\d{2}) [A-Z]+( .*)?$")
RE_CREATE = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) CREATE pay=(\S+) merchant=(\S+) amount=(\d+)( env=sandbox)?$")
RE_SEND = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) SEND pay=(\S+) try=(\d+)$")
RE_BANK = re.compile(r"^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})Z BANK pay=(\S+) try=(\d+) result=(\S+)$")


def oracle(text):
    created = {}   # pay -> (merchant, amount, sandbox)
    sends = {}     # pay -> {try: dt}
    replies = []   # (pay, try, dt_local)
    now = None
    for line in text.split("\n"):
        line = line.rstrip("\r")
        t = None
        if RE_BANK.match(line):
            m = RE_BANK.match(line)
            t = datetime.strptime(m.group(1) + " " + m.group(2), "%Y-%m-%d %H:%M:%S") - OFFSET
            replies.append((m.group(3), int(m.group(4)), t))
        elif RE_OUR.match(line):
            m0 = RE_OUR.match(line)
            t = datetime.strptime(m0.group(1) + " " + m0.group(2), "%Y-%m-%d %H:%M:%S")
            mc = RE_CREATE.match(line)
            ms = RE_SEND.match(line)
            if mc:
                created[mc.group(2)] = (mc.group(3), int(mc.group(4)), mc.group(5) is not None)
            elif ms:
                sends.setdefault(ms.group(2), {})[int(ms.group(3))] = datetime.strptime(ms.group(1), "%Y-%m-%d %H:%M:%S")
        if t is not None and (now is None or t > now):
            now = t
    heard = set()
    for pay, tr, t in replies:
        st = sends.get(pay, {}).get(tr)
        if st is not None and timedelta(0) <= t - st <= timedelta(minutes=15):
            heard.add(pay)
    rows = []
    for pay, tries in sends.items():
        if pay not in created:
            continue
        merch, amt, sandbox = created[pay]
        if sandbox or pay in heard:
            continue
        latest = max(tries.values())
        if now - latest < timedelta(minutes=15):
            continue
        first = min(tries.values())
        rows.append((first, pay, f"{pay} {merch} {amt // 100}.{amt % 100:02d} {len(tries)}"))
    rows.sort()
    return "".join(r[2] + "\n" for r in rows)


# ---------------------------------------------------------------- hand-designed cases
SAMPLE = """
RAW === payment-service 4.2.1 started ===
H 09:00:00
C 09:01:12 P2001 M310 4599
S 09:01:13 P2001 1
B 09:01:58 P2001 1 APPROVED
C 09:02:40 P2002 M117 1250 sandbox
S 09:02:41 P2002 1
C 09:03:05 P2003 M310 89900
S 09:03:06 P2003 1
C 09:04:30 P2004 M455 2000
S 09:04:31 P2004 1
B 09:05:10 P2004 1 DECLINED
N 09:05:20 P2004
H 09:10:00
C 09:12:15 P2005 M117 500
S 09:12:16 P2005 1
S 09:18:06 P2003 2
H 09:20:00
S 09:27:16 P2005 2
H 09:30:00
C 09:31:40 P2006 M455 15075
S 09:31:41 P2006 1
B 09:33:30 P2005 2 APPROVED
B 09:33:30 P2005 2 APPROVED
H 09:40:00
RAW 2026-12-03 09:41:2
RAW === payment-service 4.2.1 started ===
C 09:45:10 P2007 M310 3300
S 09:45:11 P2007 1
H 09:50:00
B 09:52:00 P2006 1 APPROVED
H 09:55:00
"""

CASES = {
    "sample": {"sample": SAMPLE},
    "retries": {
        "four-tries": """
H 10:00:00
C 10:00:05 P3101 M201 2500
S 10:00:06 P3101 1
C 10:01:00 P3102 M202 7500
S 10:01:01 P3102 1
H 10:10:00
S 10:16:01 P3102 2
S 10:16:06 P3101 2
B 10:18:30 P3101 2 APPROVED
H 10:20:00
H 10:30:00
S 10:31:01 P3102 3
S 10:46:01 P3102 4
H 11:05:00
""",
        "reply-to-earlier-try": """
C 08:00:00 P3201 M300 1000
S 08:00:01 P3201 1
S 08:05:01 P3201 2
B 08:12:00 P3201 1 APPROVED
C 08:20:00 P3202 M300 2000
S 08:20:01 P3202 1
S 08:25:01 P3202 2
B 08:38:00 P3202 2 APPROVED
C 08:40:00 P3203 M301 3000
S 08:40:01 P3203 1
S 08:55:01 P3203 2
S 09:10:01 P3203 3
H 09:40:00
""",
        "answered-third-try": """
C 13:00:00 P3301 M410 12345
S 13:00:01 P3301 1
C 13:02:00 P3302 M411 99
S 13:02:01 P3302 1
S 13:15:01 P3301 2
S 13:17:01 P3302 2
S 13:30:01 P3301 3
B 13:31:00 P3301 3 APPROVED
H 13:40:00
H 13:50:00
""",
    },
    "heard-back": {
        "any-answer": """
C 09:00:00 P3401 M500 5000
S 09:00:01 P3401 1
B 09:00:30 P3401 1 DECLINED
C 09:01:00 P3402 M500 6000
S 09:01:01 P3402 1
B 09:02:10 P3402 1 ERROR
C 09:03:00 P3403 M501 7000
S 09:03:01 P3403 1
C 09:04:00 P3404 M502 8000
S 09:04:01 P3404 1
B 09:09:00 P3403 1 REFERRED
H 09:30:00
""",
        "never-sent": """
C 07:00:00 P3501 M600 1500
C 07:05:00 P3502 M600 2500
S 07:05:01 P3502 1
C 07:06:00 P3503 M601 3500
H 08:00:00
""",
        "nothing-stuck": """
C 07:00:00 P3601 M700 100
S 07:00:01 P3601 1
B 07:00:40 P3601 1 DECLINED
C 07:01:00 P3602 M700 200
H 08:00:00
""",
    },
    "sandbox": {
        "marker-on-create-only": """
C 09:00:00 P3701 M117 1250 sandbox
S 09:00:01 P3701 1
C 09:01:00 P3702 M117 4400
S 09:01:01 P3702 1
C 09:02:00 P3703 M820 900 sandbox
S 09:02:01 P3703 1
S 09:17:01 P3703 2
H 09:40:00
""",
        "all-sandbox": """
C 10:00:00 P3801 M900 100 sandbox
S 10:00:01 P3801 1
C 10:00:10 P3802 M901 200 sandbox
S 10:00:11 P3802 1
H 11:00:00
""",
        "merchant-is-not-the-marker": """
C 10:00:00 P3901 M820 700
S 10:00:01 P3901 1
C 10:00:30 P3902 M820 800 sandbox
S 10:00:31 P3902 1
B 10:01:00 P3902 1 APPROVED
H 10:30:00
""",
    },
    "timezone": {
        "day-rollover": """
C 2026-12-03 23:50:00 P4001 M100 1000
S 2026-12-03 23:58:00 P4001 1
C 2026-12-03 23:59:00 P4002 M100 2000
S 2026-12-03 23:59:30 P4002 1
B 2026-12-04 00:03:00 P4001 1 APPROVED
H 2026-12-04 00:30:00
""",
        "year-rollover": """
C 2026-12-31 23:40:00 P4101 M200 5000
S 2026-12-31 23:50:00 P4101 1
C 2026-12-31 23:55:00 P4102 M200 6000
S 2026-12-31 23:55:00 P4102 1
B 2027-01-01 00:04:59 P4101 1 APPROVED
B 2027-01-01 00:11:00 P4102 1 APPROVED
H 2027-01-01 00:30:00
""",
        "now-from-bank-line": """
C 09:40:00 P4201 M300 1000
S 09:40:01 P4201 1
C 09:50:00 P4202 M300 2000
S 09:50:01 P4202 1
C 09:52:00 P4203 M301 3000
S 09:52:01 P4203 1
B 10:01:00 P4203 1 APPROVED
""",
        "utc-date-ahead": """
C 19:20:00 P4301 M400 1111
S 19:20:01 P4301 1
C 19:21:00 P4302 M400 2222
S 19:21:01 P4302 1
B 19:29:00 P4301 1 APPROVED
H 20:00:00
""",
    },
    "late-reply": {
        "exactly-15-minutes": """
C 11:00:00 P4401 M500 1000
S 11:00:00 P4401 1
C 11:00:30 P4402 M500 2000
S 11:00:30 P4402 1
B 11:15:00 P4401 1 APPROVED
B 11:15:31 P4402 1 APPROVED
H 11:40:00
""",
        "late-then-retry": """
C 12:00:00 P4501 M600 5000
S 12:00:01 P4501 1
C 12:01:00 P4502 M601 6000
S 12:01:01 P4502 1
S 12:15:01 P4501 2
B 12:20:00 P4501 1 APPROVED
B 12:21:00 P4501 2 APPROVED
B 12:40:00 P4502 1 APPROVED
H 13:00:00
""",
        "late-reply-to-old-try": """
C 14:00:00 P4601 M700 700
S 14:00:01 P4601 1
S 14:15:01 P4601 2
B 14:16:00 P4601 1 ERROR
C 14:20:00 P4602 M700 800
S 14:20:01 P4602 1
S 14:35:01 P4602 2
B 14:40:00 P4602 1 APPROVED
H 14:45:00
""",
    },
    "grace": {
        "boundary": """
C 15:00:00 P4701 M800 1000
S 15:00:00 P4701 1
C 15:00:01 P4702 M800 2000
S 15:00:01 P4702 1
H 15:15:00
""",
        "latest-try-counts": """
C 16:00:00 P4801 M900 3000
S 16:00:01 P4801 1
C 16:02:00 P4803 M901 5000
S 16:02:01 P4803 1
S 16:15:01 P4801 2
S 16:30:01 P4801 3
C 16:31:00 P4802 M900 4000
S 16:31:01 P4802 1
H 16:40:00
H 16:44:00
""",
        "now-is-newest-line": """
C 17:00:00 P4901 M100 100
S 17:00:01 P4901 1
C 17:14:30 P4902 M100 200
""",
    },
    "noise": {
        "junk-and-duplicates": """
RAW === payment-service 4.2.1 started ===
H 08:00:00
C 08:00:10 P5001 M110 1999
S 08:00:11 P5001 1
RAW java.net.SocketTimeoutException: Read timed out
RAW 	at com.acme.pay.BankClient.send(BankClient.java:88)
RAW
C 08:01:00 P5002 M111 2999
S 08:01:01 P5002 1
B 08:02:00 P5002 1 APPROVED
B 08:02:00 P5002 1 APPROVED
B 08:03:00 P4999 1 APPROVED
RAW 2026-12-03 08:0
N 08:04:00 P5002
RAW === payment-service 4.2.1 started ===
H 08:30:00
""",
        "truncated-bank-line": """
C 09:00:00 P5101 M120 500
S 09:00:01 P5101 1
RAW 2026-12-03T14:0
RAW ----- log rotated -----
C 09:05:00 P5102 M121 600
S 09:05:01 P5102 1
B 09:06:00 P5102 1 APPROVED
B 09:06:00 P5102 1 APPROVED
B 09:06:00 P5102 1 APPROVED
RAW WARN slow response from bank gateway
H 09:30:00
""",
        "notify-is-not-an-answer": """
C 10:00:00 P5201 M130 4242
S 10:00:01 P5201 1
N 10:00:02 P5201
H 10:10:00
RAW 2026-12-
H 10:20:00
""",
    },
    "order-format": {
        "first-send-order": """
C 09:00:00 P6005 M100 100
C 09:00:30 P6001 M100 400
C 09:01:00 P6002 M100 200
S 09:01:30 P6001 1
S 09:02:00 P6002 1
C 09:03:00 P6009 M100 300
S 09:04:00 P6009 1
S 09:05:00 P6005 1
S 09:20:00 P6001 2
H 10:00:00
""",
        "ties-and-amounts": """
C 11:00:00 P6103 M200 5
C 11:00:00 P6101 M201 100000
C 11:00:01 P6102 M202 120
S 11:00:05 P6103 1
S 11:00:05 P6101 1
S 11:00:05 P6102 1
C 11:00:06 P6100 M203 7
S 11:00:07 P6100 1
H 12:00:00
""",
        "across-midnight": """
C 2026-12-03 23:59:00 P6201 M300 300
S 2026-12-03 23:59:30 P6201 1
C 2026-12-04 00:00:10 P6200 M300 200
S 2026-12-04 00:00:20 P6200 1
H 2026-12-04 01:00:00
""",
    },
}

# Hand-checked expected outputs (the oracle must reproduce these exactly).
HAND_EXPECTED = {
    ("sample", "sample"): "P2003 M310 899.00 2\nP2006 M455 150.75 1\n",
    ("retries", "four-tries"): "P3102 M202 75.00 4\n",
    ("retries", "reply-to-earlier-try"): "P3203 M301 30.00 3\n",
    ("retries", "answered-third-try"): "P3302 M411 0.99 2\n",
    ("heard-back", "any-answer"): "P3404 M502 80.00 1\n",
    ("heard-back", "never-sent"): "P3502 M600 25.00 1\n",
    ("heard-back", "nothing-stuck"): "",
    ("sandbox", "marker-on-create-only"): "P3702 M117 44.00 1\n",
    ("sandbox", "all-sandbox"): "",
    ("sandbox", "merchant-is-not-the-marker"): "P3901 M820 7.00 1\n",
    ("timezone", "day-rollover"): "P4002 M100 20.00 1\n",
    ("timezone", "year-rollover"): "P4102 M200 60.00 1\n",
    ("timezone", "now-from-bank-line"): "P4201 M300 10.00 1\n",
    ("timezone", "utc-date-ahead"): "P4302 M400 22.22 1\n",
    ("late-reply", "exactly-15-minutes"): "P4402 M500 20.00 1\n",
    ("late-reply", "late-then-retry"): "P4502 M601 60.00 1\n",
    ("late-reply", "late-reply-to-old-try"): "P4601 M700 7.00 2\n",
    ("grace", "boundary"): "P4701 M800 10.00 1\n",
    ("grace", "latest-try-counts"): "P4803 M901 50.00 1\n",
    ("grace", "now-is-newest-line"): "",
    ("noise", "junk-and-duplicates"): "P5001 M110 19.99 1\n",
    ("noise", "truncated-bank-line"): "P5101 M120 5.00 1\n",
    ("noise", "notify-is-not-an-answer"): "P5201 M130 42.42 1\n",
    ("order-format", "first-send-order"): "P6001 M100 4.00 2\nP6002 M100 2.00 1\nP6009 M100 3.00 1\nP6005 M100 1.00 1\n",
    ("order-format", "ties-and-amounts"): "P6101 M201 1000.00 1\nP6102 M202 1.20 1\nP6103 M200 0.05 1\nP6100 M203 0.07 1\n",
    ("order-format", "across-midnight"): "P6201 M300 3.00 1\nP6200 M300 2.00 1\n",
}


# ---------------------------------------------------------------- generated realistic logs
NOISE = [
    "=== payment-service 4.2.1 started ===",
    "----- log rotated -----",
    "WARN slow response from bank gateway",
    "java.net.SocketTimeoutException: Read timed out",
    "\tat com.acme.pay.BankClient.send(BankClient.java:88)",
    "",
]


def gen_log(seed, start, n_pay, cross_midnight=False):
    """Random realistic log. Returns DSL-free rendered text, built from timed events.
    Guarantees: replies never precede their send; every SEND has an earlier CREATE;
    truncated lines are cut inside the timestamp; events are written in true time order."""
    rng = random.Random(seed)
    t0 = ts(start)
    ev = []  # (dt_local, order, text)
    seq = 0

    def add(dt, text):
        nonlocal seq
        seq += 1
        ev.append((dt, seq, text))

    merchants = [f"M{rng.randint(100, 999)}" for _ in range(8)]
    span = timedelta(hours=3)
    for i in range(n_pay):
        pay = f"P{7000 + i * 7 + seed % 7:04d}"
        c = t0 + timedelta(seconds=rng.randint(0, int(span.total_seconds())))
        merch = rng.choice(merchants)
        amt = rng.choice([rng.randint(1, 99), rng.randint(100, 9999), rng.randint(10000, 500000)])
        sandbox = rng.random() < 0.15
        add(c, f"{our(c)} CREATE pay={pay} merchant={merch} amount={amt}" + (" env=sandbox" if sandbox else ""))
        if rng.random() < 0.08:
            continue  # never sent
        tries = rng.choice([1, 1, 1, 2, 2, 3, 4])
        st = c + timedelta(seconds=rng.randint(1, 5))
        for tr in range(1, tries + 1):
            add(st, f"{our(st)} SEND pay={pay} try={tr}")
            r = rng.random()
            if r < 0.45:
                delay = timedelta(seconds=rng.randint(0, 900))  # in window (inclusive 15:00)
            elif r < 0.6:
                delay = timedelta(seconds=rng.randint(901, 3000))  # late
            else:
                delay = None
            if delay is not None:
                rt = st + delay
                res = rng.choice(["APPROVED", "APPROVED", "APPROVED", "DECLINED", "ERROR", "REFERRED"])
                add(rt, f"{bank(rt)} BANK pay={pay} try={tr} result={res}")
                if rng.random() < 0.15:
                    add(rt, f"{bank(rt)} BANK pay={pay} try={tr} result={res}")
            gap = rng.choice([900, 900, 905, 300, 1200])
            st = st + timedelta(seconds=gap)
        if rng.random() < 0.3:
            nt = c + timedelta(seconds=rng.randint(10, 3000))
            add(nt, f"{our(nt)} NOTIFY pay={pay} email=sent")
    # heartbeats every 10 minutes across the span plus some tail
    end = t0 + span + timedelta(minutes=rng.randint(5, 50))
    h = t0.replace(minute=(t0.minute // 10) * 10, second=0)
    while h <= end:
        add(h, f"{our(h)} HEARTBEAT ok")
        h += timedelta(minutes=10)
    ev.sort(key=lambda e: (e[0], e[1]))
    # cut everything after 'end' so the snapshot ends at end (newest line is a heartbeat or earlier)
    ev = [e for e in ev if e[0] <= end]
    lines = [e[2] for e in ev]
    # insert noise lines at random positions (never at the very end)
    for _ in range(rng.randint(4, 9)):
        pos = rng.randint(0, len(lines) - 1)
        kind = rng.random()
        if kind < 0.6:
            lines.insert(pos, rng.choice(NOISE))
        else:
            # truncated line, cut inside its timestamp
            src = lines[pos]
            if re.match(r"^\d{4}-\d{2}-\d{2}", src):
                lines.insert(pos, src[: rng.randint(3, 17)])
    return "\n".join(lines) + "\n"


def main():
    task = Path(sys.argv[1])
    cases_dir = task / "cases"
    n = 0
    for group, cases in CASES.items():
        for name, dsl in cases.items():
            text = render(dsl)
            exp = oracle(text)
            want = HAND_EXPECTED[(group, name)]
            if exp != want:
                sys.exit(f"oracle disagrees with hand-checked expectation for {group}/{name}:\n{exp!r}\nvs\n{want!r}")
            d = cases_dir / group
            d.mkdir(parents=True, exist_ok=True)
            (d / f"{name}.in").write_text(text)
            (d / f"{name}.out").write_text(exp)
            n += 1
    combos = [(11, "08:00:00", 40, False), (12, "21:30:00", 45, True), (13, "13:00:00", 60, False)]
    d = cases_dir / "combined"
    d.mkdir(parents=True, exist_ok=True)
    for seed, start, npay, cm in combos:
        text = gen_log(seed, start, npay, cm)
        exp = oracle(text)
        (d / f"realistic-{seed}.in").write_text(text)
        (d / f"realistic-{seed}.out").write_text(exp)
        n += 1
        print(f"combined/realistic-{seed}: {text.count(chr(10))} lines, {exp.count(chr(10))} stuck")
    # the sample in prompt.md must match the sample case verbatim
    prompt = (task / "prompt.md").read_text()
    sample_in = (cases_dir / "sample" / "sample.in").read_text()
    sample_out = (cases_dir / "sample" / "sample.out").read_text()
    if sample_in not in prompt or sample_out not in prompt:
        sys.exit("prompt.md does not contain the sample log and expected output verbatim")
    print(f"wrote {n} cases")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "--render-sample":
        print(render(SAMPLE), end="")
        print("----")
        print(oracle(render(SAMPLE)), end="")
    else:
        main()
