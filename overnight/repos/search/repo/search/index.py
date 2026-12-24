from collections import Counter

from .query import parse
from .tokens import words


class Index:
    def __init__(self):
        self._docs = {}
        self._post = {}

    def add(self, doc_id, text):
        counts = Counter(words(text))
        self._docs[doc_id] = counts
        for w in counts:
            self._post.setdefault(w, set()).add(doc_id)

    def search(self, query):
        terms = parse(query)
        if not terms:
            return []
        ids = set.intersection(*(self._post.get(t, set()) for t in terms))
        score = {d: sum(self._docs[d][t] for t in terms) for d in ids}
        return sorted(ids, key=lambda d: (-score[d], d))
