import calendar
from datetime import datetime, timedelta, timezone, date
from zoneinfo import ZoneInfo

MONTHS = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
DAYS = {d: i for i, d in enumerate("SUN MON TUE WED THU FRI SAT".split())}
MIN = timedelta(minutes=1)


def _num(s, names):
    if s.upper() in names:
        return names[s.upper()]
    if not (s.isascii() and s.isdigit()):
        raise ValueError(f"bad value {s!r}")
    return int(s)


def _field(text, lo, hi, names=(), last=False):
    names = dict(names)
    vals, end = set(), False
    for part in text.split(","):
        if last and part.upper() == "L":
            end = True
            continue
        body, slash, step = part.partition("/")
        if slash and (not (step.isascii() and step.isdigit()) or int(step) == 0):
            raise ValueError(f"bad step in {part!r}")
        if body == "*":
            a, b = lo, hi
        elif "-" in body:
            a, b = (_num(x, names) for x in body.split("-", 1))
        else:
            if slash:
                raise ValueError(f"a single value cannot have a step: {part!r}")
            a = b = _num(body, names)
        if a < lo or b > hi or b < a:
            raise ValueError(f"bad range {part!r}")
        vals.update(range(a, b + 1, int(step) if slash else 1))
    return vals, end


def next_runs(expr, tz, after, n):
    f = expr.split()
    if len(f) != 5:
        raise ValueError("five fields are necessary")
    minutes, hours, months = _field(f[0], 0, 59)[0], _field(f[1], 0, 23)[0], _field(f[3], 1, 12, MONTHS)[0]
    dom, last = _field(f[2], 1, 31, last=True)
    dow = {d % 7 for d in _field(f[4], 0, 7, DAYS)[0]}
    either = not f[2].startswith("*") and not f[4].startswith("*")
    zone = ZoneInfo(tz)
    start = after.astimezone(timezone.utc)
    out, seen = [], None
    day = after.astimezone(zone).date() - timedelta(days=1)
    limit = start + timedelta(days=3653)
    times = [(h, m) for h in sorted(hours) for m in sorted(minutes)]
    while len(out) < n:
        if datetime(day.year, day.month, day.day, tzinfo=timezone.utc) > limit + timedelta(days=2):
            raise ValueError("no run in 10 years")
        if day.month not in months:
            day = date(day.year + day.month // 12, day.month % 12 + 1, 1)
            continue
        a = day.day in dom or (last and day.day == calendar.monthrange(day.year, day.month)[1])
        b = day.isoweekday() % 7 in dow
        if (a or b) if either else (a and b):
            for h, m in times:
                local = datetime(day.year, day.month, day.day, h, m, tzinfo=zone)
                u = local.astimezone(timezone.utc)
                if u.astimezone(zone).replace(tzinfo=None) != local.replace(tzinfo=None):
                    # in a gap: fold=0 uses the offset before the change; go back to the change
                    u = u.replace(second=0, microsecond=0)
                    while (u - MIN).astimezone(zone).utcoffset() == u.astimezone(zone).utcoffset():
                        u -= MIN
                if u > start and u != seen:
                    if u > limit:
                        raise ValueError("no run in 10 years")
                    seen = u
                    out.append(u.astimezone(zone))
                    limit = u + timedelta(days=3653)
                    if len(out) == n:
                        break
        day += timedelta(days=1)
    return out
