from .registry import active


def run(rows, config=None):
    ctx = {"rejected": 0}
    rows = [dict(r) for r in rows]
    for fn in active(config or {}):
        rows = fn(rows, ctx)
    return {"rows": rows, "total": sum(r["amount"] for r in rows), "rejected": ctx["rejected"]}
