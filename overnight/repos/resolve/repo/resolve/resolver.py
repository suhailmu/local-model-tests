from .ranges import matches
from .version import key


class Unresolvable(Exception):
    pass


def resolve(registry, root):
    chosen = {}
    todo = list(root.items())
    while todo:
        name, range_ = todo.pop(0)
        if name in chosen:
            if not matches(chosen[name], range_):
                raise Unresolvable(name)
            continue
        fits = [v for v in registry.get(name, {}) if matches(v, range_)]
        if not fits:
            raise Unresolvable(name)
        chosen[name] = max(fits, key=key)
        todo += registry[name][chosen[name]].items()
    return chosen
