class Table:
    """The data in memory: key -> (value, end time or None)."""

    def __init__(self, clock, data=None):
        self.clock = clock
        self.data = {} if data is None else data

    def _live(self, key):
        item = self.data.get(key)
        return item is not None and (item[1] is None or self.clock() < item[1])

    def put(self, key, value, end):
        self.data[key] = (value, end)

    def delete(self, key):
        self.data.pop(key, None)

    def get(self, key):
        return self.data[key][0] if self._live(key) else None

    def keys(self, prefix=""):
        return sorted(k for k in self.data if k.startswith(prefix) and self._live(k))

    def frozen(self):
        now = self.clock()
        return Table(lambda: now, dict(self.data))
