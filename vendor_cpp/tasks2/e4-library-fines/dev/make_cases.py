"""Writes tasks2/e4-library-fines/cases/<group>/*.in/.out. Expected outputs come from dev/model.py
(independent of the C++ reference). Deterministic (fixed seeds)."""
import datetime as dt
import os
import random
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model  # noqa: E402

CASES = os.path.join(os.path.dirname(HERE), "cases")


def write(group, name, text):
    gd = os.path.join(CASES, group)
    os.makedirs(gd, exist_ok=True)
    with open(os.path.join(gd, name + ".in"), "w", newline="") as f:
        f.write(text)
    with open(os.path.join(gd, name + ".out"), "w", newline="") as f:
        f.write(model.solve(text))


def doc(report, lines, holidays=(), holidays_first=True):
    h = [f"HOLIDAY {x}" for x in holidays]
    body = (h + list(lines)) if holidays_first else (list(lines) + h)
    return "\n".join([f"REPORT {report}"] + body) + "\n"


def L(card, item, out, cost, back=None):
    s = f"LOAN card={card} item={item} out={out} cost={cost}"
    return s + (f" back={back}" if back else "")


def R(item, on):
    return f"RENEW item={item} on={on}"


def main():
    if os.path.isdir(CASES):
        shutil.rmtree(CASES)
    with open(os.path.join(HERE, "sample.txt")) as f:
        write("sample", "1", f.read())

    # 2026-12-01 Tue. 2026-11-22 Sun, 2026-11-26 Thu (holiday in most cases), 2026-12-06 Sun, 2026-12-13 Sun.
    # due-dates: moves off Sundays and holidays, chains of closed days, Saturday stays.
    write("due-dates", "renewed_onto_sunday", doc("2026-12-31", [
        L("A2001", "B1", "2026-11-01", "40.00"),            # due 11-22 Sun (out on a Sunday kiosk) -> Mon 11-23
        L("A2001", "B2", "2026-11-02", "40.00", "2026-11-30"),
        R("B2", "2026-11-15"),                               # 11-15 Sun + 21 = 12-06 Sun -> Mon 12-07: not late
    ]))
    write("due-dates", "holiday_then_sunday", doc("2027-01-20", [
        L("A2002", "B3", "2026-12-04", "40.00", "2027-01-04"),  # due 12-25 Fri (hol) -> 12-26 Sat open
        L("A2003", "B4", "2026-12-05", "40.00", "2027-01-05"),  # due 12-26 Sat hol -> 12-27 Sun -> 12-28 Mon hol -> 12-29 Tue
    ], holidays=["2026-12-25", "2026-12-26", "2026-12-28", "2027-01-01"]))
    write("due-dates", "saturday_not_moved", doc("2026-12-20", [
        L("A2004", "B5", "2026-11-14", "40.00", "2026-12-09"),  # due 12-05 Sat stays; back 12-09
        L("A2005", "B6", "2026-11-05", "40.00", "2026-11-30"),  # due 11-26 Thu hol -> Fri 11-27; back 11-30 = due+3
    ], holidays=["2026-11-26"]))

    # counting: closed days skipped, the return day counts, unreturned counts to the report date.
    write("counting", "return_on_closed_day", doc("2026-12-31", [
        L("A2101", "B10", "2026-11-03", "40.00", "2026-12-06"),  # due 11-24 Tue; back Sun 12-06
        L("A2101", "B11", "2026-11-03", "40.00", "2026-12-07"),  # same, back Mon
    ], holidays=["2026-11-26"]))
    write("counting", "still_out_report_sunday", doc("2026-12-13", [
        L("A2102", "B12", "2026-11-03", "40.00"),                # due 11-24; report Sun 12-13
        L("A2103", "B13", "2026-11-02", "40.00", "2026-11-24"),  # due 11-23 Mon; back 11-24 (in grace)
    ], holidays=["2026-11-26", "2026-12-08"]))
    write("counting", "on_due_date_and_holiday_run", doc("2026-12-31", [
        L("A2104", "B14", "2026-11-17", "40.00", "2026-12-08"),  # due 12-08, back on due date: 0
        L("A2105", "B15", "2026-12-01", "40.00", "2026-12-30"),  # due 12-22; late 12-23..12-30, holidays 12-24..26
    ], holidays=["2026-12-24", "2026-12-25", "2026-12-26"]))

    # grace: exactly 2 days after due is free, 3 days charges all late open days; measured from the moved date.
    # Each card also has a base loan worth 2.50 (10 open days), so a wrong grace fine is never hidden by the
    # under-$1.00 waiver. Base: out 2026-10-01 (due 10-22 Thu), back 2026-11-03 Tue.
    def base(card, item):
        return L(card, item, "2026-10-01", "40.00", "2026-11-03")
    write("grace", "two_vs_three_days", doc("2026-12-31", [
        base("A2201", "B90"), L("A2201", "B20", "2026-11-03", "40.00", "2026-11-26"),  # due 11-24, back due+2
        base("A2202", "B91"), L("A2202", "B21", "2026-11-03", "40.00", "2026-11-27"),  # due+3: 11-25, 11-27
        base("A2209", "B92"), L("A2209", "B22", "2026-11-04", "40.00", "2026-11-27"),  # due 11-25 Wed; +2: free
        base("A2210", "B93"), L("A2210", "B23", "2026-11-04", "40.00", "2026-11-28"),  # +3
    ], holidays=["2026-11-26"]))
    write("grace", "from_moved_due_date", doc("2026-12-31", [
        base("A2203", "B94"), L("A2203", "B24", "2026-11-05", "40.00", "2026-11-29"),  # due 11-27 (moved); +2: free
        base("A2204", "B95"), L("A2204", "B25", "2026-11-05", "40.00", "2026-11-30"),  # +3: 11-28, 11-30
        base("A2211", "B96"), L("A2211", "B26", "2026-11-05", "40.00", "2026-11-28"),  # +1: free
    ], holidays=["2026-11-26"]))
    write("grace", "still_out_in_grace", doc("2026-12-03", [
        base("A2205", "B97"), L("A2205", "B27", "2026-11-10", "40.00"),  # due 12-01, report = +2: nothing yet
        base("A2206", "B98"), L("A2206", "B28", "2026-11-09", "40.00"),  # due 11-30, report = +3: 12-01..12-03
        base("A2207", "B99"), L("A2207", "B29", "2026-11-11", "40.00"),  # due 12-02, report = +1
    ]))

    # renewals: on the due date is fine, after it is refused; several renewals; moved due dates.
    write("renewals", "on_due_date_ok", doc("2026-12-31", [
        L("A2301", "B30", "2026-11-03", "40.00", "2026-12-21"),
        R("B30", "2026-11-24"),                                   # due 11-24: renewal on the due date -> 12-15
    ]))
    write("renewals", "late_attempt_refused", doc("2026-12-31", [
        L("A2302", "B31", "2026-11-03", "40.00", "2026-12-21"),
        R("B31", "2026-11-25"),                                   # a day late: refused
        R("B31", "2026-11-30"),                                   # still refused
    ]))
    write("renewals", "chain_and_moved", doc("2027-01-31", [
        L("A2303", "B32", "2026-11-05", "40.00", "2027-01-15"),  # due 11-26 hol -> 11-27
        R("B32", "2026-11-27"),                                   # on moved due date: ok -> 12-18 Fri
        R("B32", "2026-12-04"),                                   # -> 12-25 hol -> 12-26 Sat
        R("B32", "2026-12-29"),                                   # after 12-26: refused
        L("A2304", "B33", "2026-11-06", "40.00"),
        R("B33", "2026-11-20"),                                   # -> 12-11
        R("B33", "2026-12-11"),                                   # on due date -> 01-01 hol -> 01-02 Sat
    ], holidays=["2026-11-26", "2026-12-25", "2027-01-01"]))

    # caps and junior cards: cap at cost or $10, then halve, rounding down.
    write("caps-junior", "caps", doc("2027-03-31", [
        L("A2401", "B40", "2026-11-02", "60.00"),                 # long overdue: capped at 10.00
        L("A2402", "B41", "2026-11-02", "3.33"),                  # capped at cost 3.33
        L("A2403", "B42", "2026-11-02", "10.00", "2026-12-23"),  # under both caps
    ]))
    write("caps-junior", "junior", doc("2027-03-31", [
        L("J2401", "B43", "2026-11-02", "60.00"),                 # 10.00 cap then half: 5.00
        L("J2402", "B44", "2026-11-02", "3.33"),                  # 3.33 -> 1.66
        L("J2403", "B45", "2026-11-02", "40.00", "2026-12-22"),  # odd quarter: 4.75 -> 2.37
        L("J2403", "B46", "2026-11-02", "40.00", "2026-12-04"),
    ], holidays=["2026-11-26"]))
    write("caps-junior", "junior_cap_order", doc("2027-01-30", [
        L("J2404", "B47", "2026-10-01", "50.00", "2026-12-31"),  # ~60 open days = 15.00 -> 10.00 -> 5.00
        L("J2404", "B48", "2026-10-01", "7.01", "2026-12-31"),   # -> 7.01 -> 3.50
    ]))

    # totals and order: waiver under $1.00, exactly $1.00 kept, ties by card text, fined-item counts.
    write("totals-order", "waiver_threshold", doc("2026-12-31", [
        L("A2501", "B50", "2026-11-03", "40.00", "2026-11-28"),  # 11-25, 11-27, 11-28 = 0.75: waived
        L("A2502", "B51", "2026-11-03", "40.00", "2026-11-30"),  # 4 days = 1.00: listed
        L("J2503", "B52", "2026-11-03", "40.00", "2026-12-03"),  # 8 days 2.00 -> 1.00: listed
        L("J2504", "B53", "2026-11-03", "40.00", "2026-12-02"),  # 7 days 1.75 -> 0.87: waived
    ], holidays=["2026-11-26"]))
    write("totals-order", "ties_and_counts", doc("2026-12-31", [
        L("C2505", "B54", "2026-11-03", "40.00", "2026-11-30"),
        L("A2506", "B55", "2026-11-03", "40.00", "2026-11-30"),
        L("A2506", "B56", "2026-11-20", "40.00", "2026-12-11"),  # returned on time: not counted
        L("J0001", "B57", "2026-11-03", "40.00", "2026-12-03"),  # 1.00 after halving
        L("B2507", "B58", "2026-11-03", "40.00", "2026-11-30"),
        L("A2508", "B59", "2026-11-03", "40.00", "2026-11-26"),  # in grace
        L("A2508", "B60", "2026-11-03", "40.00", "2026-12-07"),
        L("A2508", "B61", "2026-11-03", "40.00", "2026-12-07"),
    ], holidays=["2026-11-26"]))
    write("totals-order", "nobody_owes", doc("2026-12-31", [
        L("A2509", "B62", "2026-12-01", "40.00", "2026-12-20"),
        L("J2510", "B63", "2026-11-03", "40.00", "2026-11-26"),
    ]))

    # noise: comments, blank lines, holidays listed after the loans, twice, or on a Sunday.
    write("noise", "holidays_at_end", doc("2026-12-31", [
        "# export v2", "", L("A2601", "B70", "2026-11-05", "40.00", "2026-12-04"),
        "   ", L("A2602", "B71", "2026-11-03", "40.00", "2026-12-03"), R("B71", "2026-11-23"),
        "# end of loans",
    ], holidays=["2026-11-26", "2026-11-26", "2026-11-29", "2026-11-23"], holidays_first=False))
    write("noise", "holidays_between", "\n".join([
        "REPORT 2026-12-31", "# loans", L("A2603", "B72", "2026-11-04", "40.00", "2026-12-15"),
        "HOLIDAY 2026-12-01", "", L("A2604", "B73", "2026-11-03", "40.00", "2026-12-02"),
        "HOLIDAY 2026-11-25", "# trailing comment", "HOLIDAY 2026-12-01", ""]) + "\n")

    # calendar: year boundary and a leap day.
    write("calendar", "leap_day_2028", doc("2028-03-31", [
        L("A2701", "B80", "2028-02-08", "40.00", "2028-03-03"),  # due 02-29 Tue
        L("A2702", "B81", "2028-02-01", "40.00", "2028-03-06"),  # due 02-22, across 02-29
        L("J2703", "B82", "2028-01-20", "40.00"),
    ]))
    write("calendar", "year_end", doc("2027-01-15", [
        L("A2704", "B83", "2026-12-14", "40.00", "2027-01-11"),  # due 01-04 Mon
        L("A2705", "B84", "2026-12-01", "40.00", "2027-01-08"),  # due 12-22, across new year
        L("A2706", "B85", "2026-12-10", "40.00", "2027-01-05"),  # due 12-31 Thu
    ], holidays=["2026-12-25", "2027-01-01"]))

    # combined: random exports.
    rng = random.Random(4401)
    for i, n_loans in enumerate([300, 2000, 8000, 30000]):
        write("combined", f"random_{i + 1}", random_export(rng, n_loans))


def random_export(rng, n_loans):
    report = dt.date(2025, 3, 1) + dt.timedelta(days=rng.randrange(0, 4 * 365))
    start = report - dt.timedelta(days=420)
    hol = set()
    for _ in range(14):
        hol.add(start + dt.timedelta(days=rng.randrange(0, 421)))
    n_cards = max(3, n_loans // 3)
    cards = [rng.choice("AABCJJK") + f"{rng.randrange(10000):04d}" for _ in range(n_cards)]
    out_lines = []
    pending = []  # renewal lines waiting to be written, in order
    for k in range(n_loans):
        while pending and rng.random() < 0.5:
            out_lines.append(pending.pop(0))
        card = rng.choice(cards)
        item = f"B{k + 1:06d}"
        out = report - dt.timedelta(days=rng.randrange(0, 400))
        cost = rng.choice([rng.randrange(100, 6000), rng.randrange(100, 1200), rng.randrange(1000, 1100)])
        back = None
        if rng.random() < 0.7:
            back = out + dt.timedelta(days=rng.choice([rng.randrange(0, 40), rng.randrange(0, 200)]))
            if back > report:
                back = report
        out_lines.append(L(card, item, out.isoformat(), f"{cost // 100}.{cost % 100:02d}",
                           back.isoformat() if back else None))
        last = (back - dt.timedelta(days=1)) if back else report
        day = out
        for _ in range(rng.choice([0, 0, 0, 1, 1, 2, 3])):
            day = day + dt.timedelta(days=rng.randrange(1, 30))
            if day > last:
                break
            pending.append(R(item, day.isoformat()))
    out_lines += pending
    hl = [f"HOLIDAY {h.isoformat()}" for h in sorted(hol)]
    hl += hl[:2]
    for h in hl:
        out_lines.insert(rng.randrange(0, len(out_lines) + 1), h)
    for _ in range(n_loans // 50 + 1):
        out_lines.insert(rng.randrange(0, len(out_lines) + 1), rng.choice(["# comment", "", "#"]))
    return "\n".join([f"REPORT {report.isoformat()}"] + out_lines) + "\n"


if __name__ == "__main__":
    main()
