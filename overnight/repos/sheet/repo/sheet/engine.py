from .parser import parse
from .refs import parse_cell


def _number(text):
    for kind in (int, float):
        try:
            return kind(text)
        except ValueError:
            pass
    return None


class Sheet:
    def __init__(self):
        self._cells = {}

    def set(self, cell, text):
        at = parse_cell(cell)
        if text == "":
            self._cells.pop(at, None)
        else:
            self._cells[at] = text

    def text(self, cell):
        return self._cells.get(parse_cell(cell), "")

    def get(self, cell):
        text = self.text(cell)
        if text == "":
            return None
        if text.startswith("="):
            return self._value(parse(text[1:]))
        number = _number(text)
        return text if number is None else number

    def _value(self, tree):
        kind = tree[0]
        if kind == "num":
            return tree[1]
        if kind == "cell":
            value = self.get(tree[1])
            return 0 if value is None else value
        if kind == "neg":
            return -self._value(tree[1])
        a, b = self._value(tree[1]), self._value(tree[2])
        if kind == "+":
            return a + b
        if kind == "-":
            return a - b
        if kind == "*":
            return a * b
        return a / b
