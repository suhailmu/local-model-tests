from .errors import StockError


def _positive(value, message):
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise StockError(message)


class Service:
    def __init__(self, store, clock):
        self.store = store
        self.clock = clock

    def add(self, sku, qty):
        _positive(qty, "bad quantity")
        self.store.change(sku, qty)

    def take(self, sku, qty):
        _positive(qty, "bad quantity")
        if self.store.get(sku) < qty:
            raise StockError("not enough stock")
        self.store.change(sku, -qty)

    def quantity(self, sku):
        return self.store.get(sku)
