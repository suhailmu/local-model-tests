import re

_N = r"(0|[1-9]\d*)"
_RE = re.compile(rf"{_N}\.{_N}\.{_N}(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?", re.A)


def parse(text):
    m = _RE.fullmatch(text)
    if not m:
        raise ValueError(f"bad version {text!r}")
    pre = m[4].split(".") if m[4] else []
    if any(p.isdigit() and len(p) > 1 and p[0] == "0" for p in pre):
        raise ValueError(f"bad version {text!r}")
    return int(m[1]), int(m[2]), int(m[3]), tuple(pre)


def key(text):
    a, b, c, pre = parse(text)
    return (a, b, c), not pre, tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in pre)
