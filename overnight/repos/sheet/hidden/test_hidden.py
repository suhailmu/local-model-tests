import time

from sheet.engine import Sheet


def make(**cells):
    s = Sheet()
    for k, v in cells.items():
        s.set(k, v)
    return s


def val(f, **cells):
    s = make(**cells)
    s.set("Z9", f)
    return s.get("Z9")


def test_comparisons():
    assert [val(f) for f in ("=1<2", "=2<=1", "=2>1", "=1>=2", "=1+1=2", "=1<>1", "=(1<2)+(3>2)", "=-1<0")] == [1, 0, 1, 0, 1, 0, 2, 1]
    assert val("=1<2<3") == "#PARSE!" and val("=(1<2)<3") == 1


def test_functions():
    c = dict(A1="1", A2="2", B1="text", B2="4", A3="", B3="=A1*10")
    assert val("=SUM(A1:B3)", **c) == 17 and val("=COUNT(A1:B3)", **c) == 4 and val("=MIN(A1:B3)", **c) == 1 and val("=max( A1:B3 , 99 )", **c) == 99
    assert val("=SUM(B3:A1)", **c) == 17 and val("=SUM(B1:A3)", **c) == 17 and val("=Sum(A1,A2*2,3)", **c) == 8
    assert val("=SUM(C1:C9)") == 0 and val("=MIN(C1:C9)") == 0 and val("=MAX(C1:C9)") == 0 and val("=COUNT(C1:C9)") == 0


def test_if_is_lazy():
    assert val("=IF(A1>1, 10, 1/0)", A1="2") == 10 and val("=IF(A1>1, 1/0, 20)", A1="0") == 20
    s = make(A1="1", B1="=IF(A1, 5, B1)")
    assert s.get("B1") == 5
    s.set("A1", "0")
    assert s.get("B1") == "#CYCLE!"


def test_parse_errors():
    for f in ("=", "=1+", "=(1", "=1 2", "=A1:A2", "=SUM()", "=SUM(1,)", "=IF(1,2)", "=A0", "=1..2", "=SUM(A1:A2+1)", "=hello", "=+", "=A1:A2+1", "=IF(A1:A2,1,2)"):
        assert val(f) == "#PARSE!", f


def test_other_errors():
    assert val("=FOO(1)") == "#NAME?" and val("=FOO(1") == "#PARSE!"
    assert val("=A1+1", A1="x") == "#VALUE!" and val("=1/0") == "#DIV/0!" and val("=1/A5") == "#DIV/0!" and val("=-A1", A1="x") == "#VALUE!"
    assert val("=SUM(A1,1)", A1="x") == "#VALUE!" and val("=1<A1", A1="x") == "#VALUE!"


def test_first_error_counts():
    assert val("=1/0+A1", A1="x") == "#DIV/0!" and val("=A1+1/0", A1="x") == "#VALUE!" and val("=IF(1/0, A1, A1)", A1="x") == "#DIV/0!"
    assert val("=SUM(A1:B2)", B1="=1/0", A2="=C9+D9", D9="x") == "#DIV/0!" and val("=SUM(A1:B2)", A2="=1/0", B1="=C9+D9", D9="x") == "#VALUE!"
    assert val("=A1*2", A1="=1/0") == "#DIV/0!" and val("=COUNT(A1:A2)", A1="=1/0") == "#DIV/0!"


def test_cycles():
    s = make(A1="=B1", B1="=C1", C1="=A1", D1="=A1+1", E1="=E1", F1="=SUM(F1:F3)", G1="5")
    assert [s.get(c) for c in ("A1", "B1", "C1", "D1", "E1", "F1", "G1")] == ["#CYCLE!"] * 6 + [5]
    s.set("C1", "7")
    assert [s.get(c) for c in ("A1", "B1", "C1", "D1")] == [7, 7, 7, 8]


def test_long_chain():
    s = make(A1="1")
    t = time.time()
    for i in range(2, 5001):
        s.set(f"A{i}", f"=A{i - 1}+1")
    assert s.get("A5000") == 5000
    s.set("A1", "11")
    assert s.get("A5000") == 5010 and s.get("A2") == 12
    assert time.time() - t < 10


def test_two_before():
    s = make(A1="1", A2="1")
    t = time.time()
    for i in range(3, 201):
        s.set(f"A{i}", f"=A{i - 2}+A{i - 1}")
    a, b = 1, 1
    for _ in range(198):
        a, b = b, a + b
    assert s.get("A200") == b and time.time() - t < 5
    s.set("A1", "0")
    assert s.get("A10") == 34


def test_absolute():
    assert val("=$A$1+$A2*A$3", A1="1", A2="2", A3="3") == 7 and val("=SUM($A$1:A3)", A1="1", A3="3") == 4


def test_insert_row():
    s = make(A1="1", A2="2", A3="3", B1="=A1 + a", B2="= sum( A1:A3 )+$A$2", B3="=A3*2", C1="A3 is text", C2="=SUM(A3:A1)")
    s.insert_row(2)
    assert s.text("A2") == "" and s.text("A3") == "2" and s.text("A4") == "3"
    assert s.text("B3") == "= sum( A1:A4 )+$A$3" and s.get("B3") == 8 and s.text("B4") == "=A4*2" and s.text("C1") == "A3 is text" and s.text("C3") == "=SUM(A4:A1)"
    s.set("A2", "10")
    assert s.get("B3") == 18


def test_insert_at_the_edges():
    s = make(D9="=SUM(A2:A4)")
    s.insert_row(5)
    assert s.text("D10") == "=SUM(A2:A4)"
    s.insert_row(4)
    assert s.text("D11") == "=SUM(A2:A5)"
    s.insert_row(2)
    assert s.text("D12") == "=SUM(A3:A6)"


def test_delete_row():
    s = make(A1="1", A2="2", A3="3", A4="4", B1="=A2+A3", B4="=SUM(A2:A4)", C1="=SUM(A3:A3)+1", C4="=SUM(A$4:A$1)", D1="=IF(1, 5, A3)")
    s.delete_row(3)
    assert s.text("B1") == "=A2+#REF!" and s.get("B1") == "#REF!" and s.text("B3") == "=SUM(A2:A3)" and s.get("B3") == 6
    assert s.text("C1") == "=SUM(#REF!)+1" and s.get("C1") == "#REF!" and s.text("C3") == "=SUM(A$3:A$1)" and s.text("A3") == "4"
    assert s.text("D1") == "=IF(1, 5, #REF!)" and s.get("D1") == 5
    s.delete_row(2)
    assert s.text("B2") == "=SUM(A2:A2)" and s.get("B2") == 4


def test_copy():
    s = make(A1="1", A2="2", B1="=A1+$A1+A$1+$A$1", C1="=SUM(A1:$A$2)", D5="note A1")
    s.copy("B1", "C3")
    assert s.text("C3") == "=B3+$A3+B$1+$A$1"
    s.copy("C1", "D2")
    assert s.text("D2") == "=SUM(B2:$A$2)" and s.get("D2") == 2
    s.copy("D5", "D6")
    assert s.text("D6") == "note A1" and s.text("B1") == "=A1+$A1+A$1+$A$1"


def test_copy_out_of_the_sheet():
    s = make(B2="=A1+B1", C3="=SUM(A2:C3)*2", E1="=Z1")
    s.copy("B2", "A1")
    assert s.text("A1") == "=#REF!+#REF!" and s.get("A1") == "#REF!"
    s.copy("C3", "C1")
    assert s.text("C1") == "=SUM(#REF!)*2"
    s.copy("E1", "F1")
    assert s.text("F1") == "=AA1"
