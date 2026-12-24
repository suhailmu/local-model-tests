from datetime import timedelta

OFFSETS = [28, 56, 84, 112]
WINDOW = 3


def plan(enrolled):
    out = []
    for no, days in enumerate(OFFSETS, 1):
        target = enrolled + timedelta(days=days)
        out.append({
            "no": no,
            "target": target,
            "first": target - timedelta(days=WINDOW),
            "last": target + timedelta(days=WINDOW),
        })
    return out
