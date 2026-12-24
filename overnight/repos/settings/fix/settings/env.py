PREFIX = "APP_"
BOOL = {"true": True, "1": True, "yes": True, "on": True, "false": False, "0": False, "no": False, "off": False}


def cast(text, default):
    if isinstance(default, bool):
        if text.strip().lower() not in BOOL:
            raise ValueError(text)
        return BOOL[text.strip().lower()]
    if isinstance(default, list):
        return [x.strip() for x in text.split(",")] if text.strip() else []
    return type(default)(text)


def from_env(env, defaults):
    out = {}
    for name, text in env.items():
        if not name.startswith(PREFIX):
            continue
        path = name[len(PREFIX):].lower().split("__")
        default = defaults
        for p in path:
            if not isinstance(default, dict) or p not in default:
                raise KeyError(name)
            default = default[p]
        if isinstance(default, dict):
            raise KeyError(name)
        node = out
        for p in path[:-1]:
            node = node.setdefault(p, {})
        node[path[-1]] = cast(text, default)
    return out
