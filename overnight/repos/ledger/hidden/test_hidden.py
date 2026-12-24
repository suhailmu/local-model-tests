import pytest
from ledger.book import Ledger
from ledger.rates import RateTable
from ledger.money import convert


def test_two_days():
    r = RateTable(); r.add("EUR", "USD", "2026-01-01", "1.10"); r.add("EUR", "USD", "2026-02-01", "1.20")
    b = Ledger(r); b.post("a", 1000, "EUR")
    assert [b.balance("a", "USD", d) for d in ("2026-01-15", "2026-02-15", "2026-01-31")] == [1100, 1200, 1100]


def test_half_up():
    assert convert(5, "0.5") == 3 and convert(1, "0.5") == 1 and convert(3, "0.5") == 2


def test_negative_half():
    assert convert(-5, "0.5") == -3 and convert(-1, "0.5") == -1


def test_no_binary_error():
    assert convert(100, "1.005") == 101 and convert(300, "1.115") == 335 and convert(10**17 + 1, "1") == 10**17 + 1


def test_new_rate_after_read():
    r = RateTable(); r.add("EUR", "USD", "2026-01-01", "1.10"); assert r.get("EUR", "USD", "2026-03-01") == "1.10"
    r.add("EUR", "USD", "2026-02-01", "1.20"); assert r.get("EUR", "USD", "2026-03-01") == "1.20"


def test_missing_rate():
    r = RateTable(); r.add("EUR", "USD", "2026-01-01", "1.10"); r.get("EUR", "USD", "2026-01-02")
    with pytest.raises(KeyError): r.get("EUR", "USD", "2025-12-31")


def test_sum_of_rounded():
    r = RateTable(); r.add("EUR", "USD", "2026-01-01", "0.5"); b = Ledger(r)
    for _ in range(3): b.post("a", 1, "EUR")
    assert b.balance("a", "USD", "2026-01-01") == 3
