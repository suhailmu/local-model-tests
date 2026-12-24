from .errors import StockError


def _positive(value, message):
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise StockError(message)


class Service:
    def __init__(self, store, clock):
        self.store, self.clock, self._res, self._n = store, clock, {}, 0

    def add(self, sku, qty):
        _positive(qty, "bad quantity")
        self.store.change(sku, qty)

    def available(self, sku):
        return self.store.get(sku) - sum(q for s, q, end in self._res.values() if s == sku and self.clock() < end)

    def take(self, sku, qty):
        _positive(qty, "bad quantity")
        if self.available(sku) < qty:
            raise StockError("not enough stock")
        self.store.change(sku, -qty)

    def reserve(self, sku, qty, minutes):
        _positive(qty, "bad quantity")
        _positive(minutes, "bad minutes")
        if self.available(sku) < qty:
            raise StockError("not enough stock")
        self._n += 1
        self._res[f"R{self._n}"] = (sku, qty, self.clock() + minutes)
        return f"R{self._n}"

    def _pop(self, rid):
        if rid not in self._res or self.clock() >= self._res[rid][2]:
            raise StockError("no such reservation")
        return self._res.pop(rid)

    def confirm(self, rid):
        sku, qty, _ = self._pop(rid)
        self.store.change(sku, -qty)

    def cancel(self, rid):
        self._pop(rid)

    def quantity(self, sku):
        return self.store.get(sku)
