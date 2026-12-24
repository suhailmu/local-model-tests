from .plan import OFFSETS, plan


def describe(enrolled):
    """One line for each visit, and a last line with the number of visits."""
    lines = [f"Visit {v['no']}: {v['target'].isoformat()}" for v in plan(enrolled)]
    lines.append(f"{len(OFFSETS)} visits")
    return "\n".join(lines)
