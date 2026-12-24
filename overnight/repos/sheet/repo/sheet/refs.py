import re

CELL = re.compile(r"([A-Z]{1,2})([1-9]\d{0,3})")


def column_number(letters):
    """A -> 1, Z -> 26, AA -> 27, ZZ -> 702"""
    n = 0
    for c in letters:
        n = n * 26 + ord(c) - 64
    return n


def column_letters(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def parse_cell(name):
    """'B3' -> (2, 3), column and row"""
    m = CELL.fullmatch(name)
    if not m:
        raise ValueError(f"bad cell {name!r}")
    return column_number(m[1]), int(m[2])


def cell_name(column, row):
    return f"{column_letters(column)}{row}"
