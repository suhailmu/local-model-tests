class Store:
    def __init__(self):
        self._qty = {}

    def get(self, sku):
        return self._qty.get(sku, 0)

    def change(self, sku, delta):
        self._qty[sku] = self.get(sku) + delta
