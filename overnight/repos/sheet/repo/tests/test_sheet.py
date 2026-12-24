from sheet.engine import Sheet


def make(**cells):
    s = Sheet()
    for k, v in cells.items():
        s.set(k, v)
    return s


def test_values():
    s = make(A1="12", A2="-3.5", A3="hello")
    assert (s.get("A1"), s.get("A2"), s.get("A3"), s.get("A4")) == (12, -3.5, "hello", None)


def test_arithmetic():
    s = make(A1="2", A2="3", B1="=A1 + A2*4", B2="=(A1+A2)*4", B3="=-A1-1", B4="=4/2", B5="=A9+1")
    assert [s.get(f"B{i}") for i in range(1, 6)] == [14, 20, -3, 2.0, 1]


def test_change():
    s = make(A1="2", B1="=A1*2")
    s.set("A1", "5")
    assert s.get("B1") == 10 and s.text("B1") == "=A1*2"
