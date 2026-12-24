from datetime import timedelta


def _match(field, value):
    return field == "*" or int(field) == value


def next_runs(expr, tz, after, n):
    minute, hour, day, month, weekday = expr.split()
    t = after.replace(second=0, microsecond=0)
    out = []
    while len(out) < n:
        t += timedelta(minutes=1)
        if (
            _match(minute, t.minute)
            and _match(hour, t.hour)
            and _match(day, t.day)
            and _match(month, t.month)
            and _match(weekday, t.isoweekday() % 7)
        ):
            out.append(t)
    return out
