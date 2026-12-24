from datetime import date, timedelta as T
from visits import plan
from visits.text import describe
try:
    from visits import late_visits
except ImportError:
    from visits.plan import late_visits


def test_border():
    assert len(plan(date(2026, 6, 30))) == 4 and len(plan(date(2026, 7, 1))) == 5


def test_v2_targets():
    e = date(2026, 7, 1); assert [(v["target"] - e).days for v in plan(e)] == [14, 28, 56, 84, 126]


def test_v2_windows():
    e = date(2026, 7, 1); assert [((v["target"] - v["first"]).days, (v["last"] - v["target"]).days) for v in plan(e)] == [(2, 2), (2, 2), (7, 7), (7, 7), (7, 4)]


def test_weekend():
    for e, d in ((date(2026, 7, 4), 2), (date(2026, 7, 5), 1)):
        p = plan(e); assert [(v["target"] - e).days for v in p] == [14 + d, 28 + d, 56 + d, 84 + d, 126 + d] and all(v["target"].weekday() == 0 for v in p)
        assert p[0]["first"] == p[0]["target"] - T(2) and p[0]["last"] == p[0]["target"] + T(2) and p[4]["last"] == e + T(130) and p[4]["first"] == p[4]["target"] - T(7)


def test_v1_weekend_stays():
    e = date(2026, 1, 3); assert [(v["target"] - e).days for v in plan(e)] == [28, 56, 84, 112] and plan(e)[0]["target"].weekday() == 5


def test_describe(): assert describe(date(2026, 7, 1)).endswith("5 visits") and describe(date(2026, 7, 1)).count("Visit ") == 5 and describe(date(2026, 1, 1)).endswith("4 visits")


def test_late():
    e = date(2026, 7, 1); p = plan(e); d = {1: p[0]["last"], 2: p[1]["last"] + T(1), 3: p[2]["first"] - T(5)}
    assert late_visits(e, d, p[3]["last"]) == [2] and late_visits(e, d, p[3]["last"] + T(1)) == [2, 4] and late_visits(e, {}, e) == []


def test_late_v1():
    e = date(2026, 1, 1); p = plan(e); assert late_visits(e, {2: p[1]["target"]}, date(2026, 12, 1)) == [1, 3, 4]
