class Transaction:
    """Writes its records to the log at once; they count only after the commit record."""

    def __init__(self, store, number):
        self.store = store
        self.number = number
        self.records = []
        self.open = True

    def _add(self, record):
        if not self.open:
            raise RuntimeError("the transaction has ended")
        self.store.log.append(record)
        self.records.append(record)

    def put(self, key, value, ttl=None):
        self._add(["put", self.number, key, value, self.store.end_time(ttl)])

    def delete(self, key):
        self._add(["del", self.number, key])

    def get(self, key):
        for record in reversed(self.records):
            if record[2] == key:
                if record[0] == "del" or (record[4] is not None and self.store.clock() >= record[4]):
                    return None
                return record[3]
        return self.store.get(key)

    def commit(self):
        if not self.open:
            raise RuntimeError("the transaction has ended")
        self.store.log.append(["commit", self.number])
        for record in self.records:
            self.store._apply(record)
        self._end()

    def rollback(self):
        self._end()

    def _end(self):
        self.records = []
        self.open = False
        self.store._open.remove(self)
