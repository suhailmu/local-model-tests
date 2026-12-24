def merge(base, extra):
    for k, v in extra.items():
        base[k] = v
    return base
