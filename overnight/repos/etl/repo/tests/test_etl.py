from etl import run


def test_one_run():
    rep = run([{"id": "a ", "amount": "2.5"}, {"id": "b", "amount": 4}, {"id": "c", "amount": "x"}])
    assert rep["total"] == 6.5 and rep["rejected"] == 1
