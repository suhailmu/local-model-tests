import pytest
from stock.cli import run
from stock.errors import StockError
from stock.service import Service
from stock.store import Store


class Clock:
    t = 0
    def __call__(self): return self.t


@pytest.fixture
def s():
    c = Clock(); x = Service(Store(), c); x.c = c; x.add("w", 10); return x


def test_reserve_and_available(s):
    assert s.reserve("w", 3, 5) == "R1" and s.available("w") == 7 and s.quantity("w") == 10 and s.reserve("w", 7, 5) == "R2" and s.available("w") == 0


def test_end_time(s):
    s.c.t = 100; r = s.reserve("w", 4, 5); s.c.t = 104.9; assert s.available("w") == 6
    s.c.t = 105; assert s.available("w") == 10
    with pytest.raises(StockError, match="no such reservation"): s.confirm(r)
    with pytest.raises(StockError, match="no such reservation"): s.cancel(r)


def test_take_respects_reservation(s):
    s.reserve("w", 8, 5)
    with pytest.raises(StockError, match="not enough stock"): s.take("w", 3)
    s.take("w", 2); assert s.quantity("w") == 8 and s.available("w") == 0


def test_failed_reserve_uses_no_id(s):
    with pytest.raises(StockError, match="not enough stock"): s.reserve("w", 11, 5)
    assert s.reserve("w", 1, 5) == "R1"


def test_confirm(s):
    r = s.reserve("w", 4, 5); s.confirm(r); assert s.quantity("w") == 6 and s.available("w") == 6
    for f in (s.confirm, s.cancel):
        with pytest.raises(StockError, match="no such reservation"): f(r)


def test_cancel(s):
    r = s.reserve("w", 4, 5); s.cancel(r); assert s.quantity("w") == 10 and s.available("w") == 10
    with pytest.raises(StockError): s.confirm(r)
    with pytest.raises(StockError): s.cancel("R99")


def test_bad_values(s):
    for q in (0, -1, 1.5, True):
        with pytest.raises(StockError, match="bad quantity"): s.reserve("w", q, 5)
    for m in (0, -2, 2.5):
        with pytest.raises(StockError, match="bad minutes"): s.reserve("w", 1, m)
    assert s.available("w") == 10


def test_cli(s):
    assert run(s, "show w") == "w: 10" and run(s, "reserve w 3 5") == "R1" and run(s, "show w") == "w: 10 (7 available)"
    assert run(s, "confirm R1") == "ok" and run(s, "show w") == "w: 7" and run(s, "cancel R1") == "error: no such reservation"
    assert run(s, "reserve w x 5") == "error: bad quantity" and run(s, "reserve w 1 x") == "error: bad minutes" and run(s, "reserve w 1") == "error: unknown command"


def test_other_sku(s):
    s.add("z", 2); s.reserve("w", 5, 5); assert s.available("z") == 2 and run(s, "show z") == "z: 2"
