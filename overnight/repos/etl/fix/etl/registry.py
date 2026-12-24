STEPS = {}


def step(name, order):
    def deco(fn):
        STEPS[name] = (order, fn)
        return fn
    return deco


def active(config):
    off = config.get("off", [])
    return [fn for name, (order, fn) in sorted(STEPS.items(), key=lambda kv: (kv[1][0], kv[0])) if name not in off]
