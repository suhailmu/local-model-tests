import re

from .tokens import words


def parse(query):
    if query.count('"') % 2:
        k = query.rindex('"')
        query = query[:k] + " " + query[k + 1:]
    need, ban = [], []
    for m in re.finditer(r'(?:(?<=\s)|^)(-?)"([^"]*)"|"([^"]*)"|(\S+?)(?=\s|"|$)', query):
        neg, p, p2, w = m.groups()
        if w is not None:
            neg = w.startswith("-")
            ws = [(x,) for x in words(w)] if not neg else [tuple(words(w))]
        else:
            ws = [tuple(words(p if p is not None else p2))]
        for t in ws:
            if t:
                (ban if neg else need).append(t)
    return list(dict.fromkeys(need)), list(dict.fromkeys(ban))
