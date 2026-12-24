from .registry import step


@step("clean", 5)
def clean(rows, ctx):
    return [{k: v.strip() if isinstance(v, str) else v for k, v in r.items()} for r in rows]


@step("dedupe", 10)
def dedupe(rows, ctx):
    out, seen = [], set()
    for r in rows:
        if r["id"] not in seen:
            seen.add(r["id"])
            out.append(r)
    return out


@step("validate", 20)
def validate(rows, ctx):
    out = []
    for r in rows:
        try:
            out.append({**r, "amount": float(r["amount"])})
        except (KeyError, TypeError, ValueError):
            ctx["rejected"] += 1
    return out
