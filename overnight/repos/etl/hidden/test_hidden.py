import copy
from etl import run
from etl.registry import STEPS, step

ROWS = [{"id": " a", "amount": "2.5"}, {"id": "a", "amount": 9}, {"id": "b", "amount": " 4 "}, {"id": "c", "amount": None}]


def test_two_runs_are_equal():
    a = run(copy.deepcopy(ROWS)); a = copy.deepcopy(a); b = run(copy.deepcopy(ROWS)); assert a == b and a["total"] == 6.5 and len(a["rows"]) == 2 and a["rejected"] == 1


def test_input_not_changed():
    r = copy.deepcopy(ROWS); run(r); assert r == ROWS


def test_config_not_changed():
    c = {}; run(copy.deepcopy(ROWS), c); assert c == {}
    c = {"off": ["dedupe"]}; run(copy.deepcopy(ROWS), c); assert c == {"off": ["dedupe"]}


def test_switch_off():
    assert run(copy.deepcopy(ROWS), {"off": ["dedupe"]})["total"] == 15.5 and run(copy.deepcopy(ROWS))["total"] == 6.5


def test_clean_before_dedupe():
    assert [r["id"] for r in run(copy.deepcopy(ROWS))["rows"]] == ["a", "b"]


def test_numeric_order_and_ties():
    seen = []
    try:
        for n, o in (("z_late", 100), ("m_b", 30), ("m_a", 30), ("early", 1)):
            step(n, o)(lambda rows, ctx, n=n: (seen.append(n), rows)[1])
        run(copy.deepcopy(ROWS)); assert seen == ["early", "m_a", "m_b", "z_late"]
    finally:
        for n in ("z_late", "m_b", "m_a", "early"): STEPS.pop(n, None)


def test_reports_are_separate():
    a = run([{"id": 1, "amount": 1}]); b = run([{"id": 2, "amount": 2}]); assert a["total"] == 1 and b["total"] == 2 and a["rows"] is not b["rows"]
