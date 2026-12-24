import re

from .version import key, parse


def _cond(c):
    """-> (test on key, base with a pre-release or None)"""
    if c == "*":
        return lambda k: True, None
    m = re.fullmatch(r"(0|[1-9]\d*)\.(?:(0|[1-9]\d*)\.)?x", c, re.A)
    if m:
        want = tuple(int(x) for x in m.groups() if x is not None)
        return lambda k: k[0][: len(want)] == want, None
    op = re.match(r">=|<=|>|<|~|\^|", c)[0]
    v = c[len(op):]
    a, b, p, pre = parse(v)
    base = (a, b, p) if pre else None
    kv = key(v)
    if op in ("~", "^"):
        if op == "~":
            top = (a, b + 1, 0)
        else:
            top = (a + 1, 0, 0) if a else (0, b + 1, 0) if b else (0, 0, p + 1)
        return lambda k: k >= kv and k[0] < top, base
    return {"": lambda k: k == kv, ">=": lambda k: k >= kv, "<=": lambda k: k <= kv, ">": lambda k: k > kv, "<": lambda k: k < kv}[op], base


def matches(version, range_):
    k = key(version)
    ok = False
    for alt in range_.split("||"):
        cs = [_cond(c) for c in alt.split()]
        if not cs:
            raise ValueError(f"empty alternative in {range_!r}")
        if all(t(k) for t, _ in cs) and (k[1] or any(b == k[0] for _, b in cs)):
            ok = True
    return ok
