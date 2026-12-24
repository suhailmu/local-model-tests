class RateTable:
    def __init__(self):
        self._rates = {}

    def add(self, src, dst, day, rate):
        self._rates.setdefault((src, dst), {})[day] = rate

    def get(self, src, dst, day):
        if src == dst:
            return "1"
        days = [d for d in self._rates.get((src, dst), {}) if d <= day]
        if not days:
            raise KeyError(day)
        return self._rates[(src, dst)][max(days)]
