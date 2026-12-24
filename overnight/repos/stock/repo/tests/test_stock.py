from stock.cli import run
from stock.service import Service
from stock.store import Store


def make():
    return Service(Store(), lambda: 0)


def test_basic():
    s = make()
    assert run(s, "add widget 10") == "ok"
    assert run(s, "take widget 3") == "ok"
    assert run(s, "show widget") == "widget: 7"
    assert run(s, "take widget 8") == "error: not enough stock"
    assert run(s, "add widget x") == "error: bad quantity"
    assert run(s, "jump") == "error: unknown command"
