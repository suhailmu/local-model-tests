from ledger.book import Ledger
from ledger.rates import RateTable


def make():
    r = RateTable()
    r.add("EUR", "USD", "2026-01-01", "1.10")
    r.add("EUR", "USD", "2026-02-01", "1.20")
    return Ledger(r)


def test_same_currency():
    b = make()
    b.post("cash", 500, "USD")
    b.post("cash", -120, "USD")
    assert b.balance("cash", "USD", "2026-01-15") == 380


def test_convert():
    b = make()
    b.post("cash", 1000, "EUR")
    assert b.balance("cash", "USD", "2026-01-15") == 1100
