from .plan import plan


def describe(enrolled):
    p = plan(enrolled)
    return "\n".join([f"Visit {v['no']}: {v['target'].isoformat()}" for v in p] + [f"{len(p)} visits"])
