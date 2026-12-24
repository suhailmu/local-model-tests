"""Python oracle for e4-library-fines, with switches for plausible misreadings (VARIANTS).
Independent of reference/solution.cpp; make_cases.py writes expected outputs from solve()."""
import datetime as dt

VARIANTS = {
    "holidays-before-use": {"single_pass": True},      # holidays only known once their line is read
    "halve-then-cap": {"halve_first": True},
    "grace-days-free": {"grace_free": True},            # fine starts after the 2 grace days
    "late-renewals-count": {"late_renew_ok": True},
    "due-not-moved": {"no_move": True},
    "closed-days-charged": {"charge_closed": True},
    "no-waiver": {"no_waive": True},
    "junior-rounds-half-up": {"junior_round_up": True},
    "return-day-free": {"return_day_free": True},
    "sort-by-card": {"sort_card": True},
    # readings that agree with the sample; only the hidden groups tell them apart
    "grace-3-days": {"grace_days": 3},
    "grace-1-day": {"grace_days": 1},
    "renew-strictly-before-due": {"renew_strict": True},
    "renew-extends-old-due": {"renew_from_due": True},
    "renewed-due-not-moved": {"renew_no_move": True},
    "move-only-once": {"move_once": True},
    "still-out-excludes-report-day": {"report_day_free": True},
    "waive-at-1.00": {"waive_inclusive": True},
}


def d(s):
    return dt.date.fromisoformat(s)


def solve(text, single_pass=False, halve_first=False, grace_free=False, late_renew_ok=False, no_move=False,
          charge_closed=False, no_waive=False, junior_round_up=False, return_day_free=False, sort_card=False, grace_days=2,
          renew_strict=False, renew_from_due=False, renew_no_move=False, move_once=False, report_day_free=False,
          waive_inclusive=False):
    report = None
    holidays = set()
    loans = {}       # item -> dict
    order = []
    for raw in text.split("\n"):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        parts = s.split()
        kind = parts[0]
        if kind == "REPORT":
            report = d(parts[1])
        elif kind == "HOLIDAY":
            holidays.add(d(parts[1]))
        elif kind == "LOAN":
            kv = dict(p.split("=", 1) for p in parts[1:])
            dollars, cents = kv["cost"].split(".")
            loans[kv["item"]] = {"card": kv["card"], "out": d(kv["out"]), "cost": int(dollars) * 100 + int(cents),
                                 "back": d(kv["back"]) if "back" in kv else None, "renews": [],
                                 "hol_snapshot": set(holidays)}
            order.append(kv["item"])
        elif kind == "RENEW":
            kv = dict(p.split("=", 1) for p in parts[1:])
            loans[kv["item"]]["renews"].append(d(kv["on"]))

    def closed(day, hol):
        return day.weekday() == 6 or day in hol

    def move(day, hol):
        if no_move:
            return day
        if move_once:
            return day + dt.timedelta(days=1) if closed(day, hol) else day
        while closed(day, hol):
            day += dt.timedelta(days=1)
        return day

    owed = {}
    fined = {}
    for item in order:
        ln = loans[item]
        hol = ln["hol_snapshot"] if single_pass else holidays
        due = move(ln["out"] + dt.timedelta(days=21), hol)
        for r in ln["renews"]:
            if (r < due if renew_strict else r <= due) or late_renew_ok:
                base = (due if renew_from_due else r) + dt.timedelta(days=21)
                due = base if renew_no_move else move(base, hol)
        end = ln["back"] if ln["back"] is not None else report
        if report_day_free and ln["back"] is None:
            end = report - dt.timedelta(days=1)
        fine = 0
        if end > due + dt.timedelta(days=grace_days):
            start = due + dt.timedelta(days=3) if grace_free else due + dt.timedelta(days=1)
            last = end - dt.timedelta(days=1) if (return_day_free and ln["back"] is not None) else end
            days = 0
            day = start
            while day <= last:
                if charge_closed or not closed(day, hol):
                    days += 1
                day += dt.timedelta(days=1)
            fine = 25 * days
        junior = ln["card"].startswith("J")
        if halve_first and junior:
            fine = fine // 2
            fine = min(fine, ln["cost"], 1000)
        else:
            fine = min(fine, ln["cost"], 1000)
            if junior:
                fine = (fine + 1) // 2 if junior_round_up else fine // 2
        card = ln["card"]
        owed[card] = owed.get(card, 0) + fine
        fined[card] = fined.get(card, 0) + (1 if fine > 0 else 0)
    rows = [(c, fined[c], t) for c, t in owed.items()
            if (t > 100 if waive_inclusive else t >= 100) or (no_waive and t > 0)]
    if sort_card:
        rows.sort(key=lambda r: r[0])
    else:
        rows.sort(key=lambda r: (-r[2], r[0]))
    return "".join(f"{c} {n} {t // 100}.{t % 100:02d}\n" for c, n, t in rows)
