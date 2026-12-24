from .registry import step

_seen = set()


@step("clean", 5)
def clean(rows, ctx):
    for r in rows:
        for k, v in r.items():
            if isinstance(v, str):
                r[k] = v.strip()
    return rows


@step("dedupe", 10)
def dedupe(rows, ctx):
    out = []
    for r in rows:
        if r["id"] not in _seen:
            _seen.add(r["id"])
            out.append(r)
    return out


@step("validate", 20)
def validate(rows, ctx):
    out = []
    for r in rows:
        try:
            r["amount"] = float(r["amount"])
            out.append(r)
        except (KeyError, TypeError, ValueError):
            ctx["rejected"] += 1
    return out
