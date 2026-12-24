from .registry import active


def run(rows, config={}, report={"rows": [], "total": 0, "rejected": 0}):
    ctx = {"rejected": 0}
    for fn in active(config):
        rows = fn(rows, ctx)
    report["rows"] += rows
    report["total"] += sum(r["amount"] for r in rows)
    report["rejected"] += ctx["rejected"]
    return report
