import pytest

from resolve.ranges import matches
from resolve.resolver import Unresolvable, resolve


def test_simple():
    reg = {"app": {"1.0.0": {"lib": ">=1.0.0"}}, "lib": {"1.0.0": {}, "1.2.0": {}}}
    assert resolve(reg, {"app": "*"}) == {"app": "1.0.0", "lib": "1.2.0"}


def test_missing():
    with pytest.raises(Unresolvable):
        resolve({}, {"app": "*"})


def test_exact():
    assert matches("1.0.0", "1.0.0") and not matches("1.0.1", "1.0.0")
