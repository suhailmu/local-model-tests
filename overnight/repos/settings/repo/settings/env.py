PREFIX = "APP_"


def cast(text, default):
    if isinstance(default, list):
        return text.split(",")
    return type(default)(text)


def from_env(env, defaults):
    out = {}
    for name, text in env.items():
        if not name.startswith(PREFIX):
            continue
        path = name[len(PREFIX):].lower().split("__")
        default = defaults
        for p in path:
            default = default[p]
        node = out
        for p in path[:-1]:
            node = node.setdefault(p, {})
        node[path[-1]] = cast(text, default)
    return out
