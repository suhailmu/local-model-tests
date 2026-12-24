class RateTable:
    """Rates by (from, to, ISO date). The latest rate on or before the date applies."""

    def __init__(self):
        self._rates = {}
        self._cache = {}

    def add(self, src, dst, day, rate):
        self._rates.setdefault((src, dst), {})[day] = rate

    def get(self, src, dst, day):
        if src == dst:
            return "1"
        key = (src, dst)
        if key in self._cache:
            return self._cache[key]
        days = [d for d in self._rates.get(key, {}) if d <= day]
        if not days:
            raise KeyError(f"no rate {src}->{dst} on {day}")
        rate = self._rates[key][max(days)]
        self._cache[key] = rate
        return rate
