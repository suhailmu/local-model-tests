from functools import lru_cache

from .ranges import matches
from .version import key


class Unresolvable(Exception):
    pass


def resolve(registry, root):
    fits = lru_cache(None)(matches)
    names = sorted(registry)
    if any(d not in registry for d in root):
        raise Unresolvable("root")
    order = {n: sorted((v for v, deps in registry[n].items() if all(d in registry for d in deps)), key=key, reverse=True) for n in names}

    def reach(chosen):
        seen, todo = set(), list(root)
        while todo:
            n = todo.pop()
            if n not in seen:
                seen.add(n)
                todo += registry[n][chosen[n]] if chosen.get(n) else []
        return seen

    def narrow(dom):
        """Remove versions that cannot be used with any choice of another package. None = absent."""
        changed = True
        while changed:
            changed = False
            for n in names:
                for v in list(dom[n]):
                    deps = registry[n][v] if v else {}
                    ok = all(any(w and fits(w, r) for w in dom[d]) for d, r in deps.items())
                    ok = ok and (n not in root or (v and fits(v, root[n])))
                    if ok:
                        for m in names:
                            if m != n and not any(n not in (registry[m][w] if w else {}) or (v and fits(v, registry[m][w][n])) for w in dom[m]):
                                ok = False
                                break
                    if not ok:
                        dom[n].remove(v)
                        changed = True
                if not dom[n]:
                    return None
        possible, todo = set(), list(root)
        while todo:
            n = todo.pop()
            if n not in possible:
                possible.add(n)
                todo += [d for w in dom[n] if w for d in registry[n][w]]
        for n in names:
            if n not in possible and dom[n] != [None]:
                if None not in dom[n]:
                    return None
                dom[n] = [None]
                return narrow(dom)
        return dom

    def search(dom):
        dom = narrow(dom)
        if dom is None:
            return None
        n = next((n for n in names if len(dom[n]) > 1), None)
        if n is None:
            chosen = {n: dom[n][0] for n in names if dom[n][0]}
            return chosen if reach(chosen) == set(chosen) else None
        for v in dom[n]:
            r = search({**{m: list(x) for m, x in dom.items()}, n: [v]})
            if r is not None:
                return r
        return None

    r = search({n: [None] + order[n] for n in names})
    if r is None:
        raise Unresolvable("no solution")
    return r
