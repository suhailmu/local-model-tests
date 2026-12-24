from datetime import date, timedelta as T


def plan(enrolled):
    v2 = enrolled >= date(2026, 7, 1)
    out = []
    for no, days in enumerate([14, 28, 56, 84, 126] if v2 else [28, 56, 84, 112], 1):
        t = enrolled + T(days)
        w = 3
        if v2:
            t += T({5: 2, 6: 1}.get(t.weekday(), 0))
            w = 2 if no < 3 else 7
        last = t + T(w)
        if v2 and no == 5:
            last = min(last, enrolled + T(130))
        out.append({"no": no, "target": t, "first": t - T(w), "last": last})
    return out


def late_visits(enrolled, done, today):
    return [v["no"] for v in plan(enrolled) if done.get(v["no"], today) > v["last"]]
