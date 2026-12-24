import os

from .log import Log, encode, read_all
from .table import Table
from .tx import Transaction


class Store:
    def __init__(self, path, clock):
        self.path = path
        self.clock = clock
        self.table = Table(clock)
        self._next_tx = 1
        self._open = []
        if os.path.exists(path):
            self._replay()
        self.log = Log(path)

    def _replay(self):
        waiting = {}
        records, end = read_all(self.path)
        os.truncate(self.path, end)
        for record in records:
            self._next_tx = max(self._next_tx, record[1] + 1)
            kind, tx = record[0], record[1]
            if kind == "commit":
                for r in waiting.pop(tx, []):
                    self._apply(r)
            elif tx == 0:
                self._apply(record)
            else:
                waiting.setdefault(tx, []).append(record)

    def _apply(self, record):
        if record[0] == "put":
            _, _, key, value, end = record
            self.table.put(key, value, end)
        else:
            self.table.delete(record[2])

    def _write(self, record):
        self.log.append(record)
        self._apply(record)

    def end_time(self, ttl):
        return None if ttl is None else self.clock() + ttl

    def put(self, key, value, ttl=None):
        self._write(["put", 0, key, value, self.end_time(ttl)])

    def delete(self, key):
        self._write(["del", 0, key])

    def get(self, key):
        return self.table.get(key)

    def keys(self, prefix=""):
        return self.table.keys(prefix)

    def begin(self):
        tx = Transaction(self, self._next_tx)
        self._next_tx += 1
        self._open.append(tx)
        return tx

    def snapshot(self):
        return Snapshot(self.table.frozen())

    def compact(self):
        temp = self.path + ".new"
        with open(temp, "wb") as f:
            for key in self.table.keys():
                f.write(encode(["put", 0, key, self.table.get(key), self.table.data[key][1]]))
            for tx in self._open:
                for record in tx.records:
                    f.write(encode(record))
        self.log.close()
        os.replace(temp, self.path)
        self.log = Log(self.path)

    def close(self):
        self.log.close()


class Snapshot:
    def __init__(self, table):
        self._table = table

    def get(self, key):
        return self._table.get(key)

    def keys(self, prefix=""):
        return self._table.keys(prefix)
