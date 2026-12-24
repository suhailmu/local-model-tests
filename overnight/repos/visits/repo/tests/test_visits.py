from datetime import date

from visits import plan
from visits.text import describe


def test_version_1():
    p = plan(date(2026, 1, 1))
    assert [v["target"] for v in p] == [date(2026, 1, 29), date(2026, 2, 26), date(2026, 3, 26), date(2026, 4, 23)]
    assert p[0]["first"] == date(2026, 1, 26) and p[0]["last"] == date(2026, 2, 1)


def test_describe():
    assert describe(date(2026, 1, 1)).endswith("4 visits")
