from .query import parse
from .tokens import words


class Index:
    def __init__(self):
        self._docs = {}

    def add(self, doc_id, text):
        self._docs[doc_id] = words(text)

    def search(self, query):
        need, ban = parse(query)
        if not need:
            return []
        out = {}
        for d, ws in self._docs.items():
            n = lambda t: sum(tuple(ws[i:i + len(t)]) == t for i in range(len(ws) - len(t) + 1))
            c = [n(t) for t in need]
            if all(c) and not any(n(t) for t in ban):
                out[d] = sum(c)
        return sorted(out, key=lambda d: (-out[d], d))
