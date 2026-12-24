import operator
import re

from .parser import FUNCTIONS, REF, ParseError, parse
from .refs import cell_name, column_letters, column_number, parse_cell

OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge, "=": operator.eq, "<>": operator.ne}
PART = re.compile(r"(\$?)([A-Z]{1,2})(\$?)([1-9]\d{0,3})")
REFS = re.compile(rf"(?<![A-Za-z0-9_$])({REF})(?:(\s*:\s*)({REF}))?")


class CellError(Exception):
    pass


def _number(text):
    for kind in (int, float):
        try:
            return kind(text)
        except ValueError:
            pass
    return None


class Sheet:
    def __init__(self):
        self._cells, self._trees, self._values = {}, {}, {}

    def set(self, cell, text):
        self._put(parse_cell(cell), text)

    def _put(self, at, text):
        self._values = {}
        self._trees.pop(at, None)
        if text == "":
            self._cells.pop(at, None)
        else:
            self._cells[at] = text

    def text(self, cell):
        return self._cells.get(parse_cell(cell), "")

    def get(self, cell):
        """Calculate with an own stack: each formula is a generator that yields the cells it needs."""
        first = parse_cell(cell)
        if first in self._values:
            return self._values[first]
        stack, busy, answer = [(first, self._run(first))], {first}, None
        while stack:
            at, run = stack[-1]
            try:
                need = run.send(answer)
            except StopIteration as e:
                self._values[at] = answer = e.value
                busy.discard(at)
                stack.pop()
                continue
            if need in self._values:
                answer = self._values[need]
            elif need in busy:
                answer = "#CYCLE!", None
            else:
                answer = None
                busy.add(need)
                stack.append((need, self._run(need)))
                continue
            if isinstance(answer, tuple):
                answer = _Err(answer[0])
        return self._values[first]

    def _run(self, at):
        text = self._cells.get(at, "")
        if text == "":
            return None
        if not text.startswith("="):
            n = _number(text)
            return text if n is None else n
        try:
            if at not in self._trees:
                self._trees[at] = parse(text[1:])
            return (yield from self._value(self._trees[at]))
        except ParseError:
            return _Err("#PARSE!")
        except CellError as e:
            return _Err(e.args[0])

    def _value(self, tree):
        kind = tree[0]
        if kind == "num":
            return tree[1]
        if kind == "#REF!":
            raise CellError("#REF!")
        if kind == "cell":
            v = yield parse_cell(tree[1])
            if isinstance(v, _Err):
                raise CellError(str(v))
            if isinstance(v, str):
                raise CellError("#VALUE!")
            return 0 if v is None else v
        if kind == "neg":
            return -(yield from self._value(tree[1]))
        if kind == "call":
            return (yield from self._call(tree[1], tree[2]))
        a = yield from self._value(tree[1])
        b = yield from self._value(tree[2])
        if kind == "/":
            if b == 0:
                raise CellError("#DIV/0!")
            return a / b
        r = OPS[kind](a, b)
        return int(r) if isinstance(r, bool) else r

    def _call(self, name, args):
        if name not in FUNCTIONS:
            raise CellError("#NAME?")
        if name == "IF":
            c = yield from self._value(args[0])
            return (yield from self._value(args[1] if c else args[2]))
        nums = []
        for a in args:
            if a[0] != "range":
                nums.append((yield from self._value(a)))
                continue
            (c1, r1), (c2, r2) = map(parse_cell, a[1])
            for r in range(min(r1, r2), max(r1, r2) + 1):
                for c in range(min(c1, c2), max(c1, c2) + 1):
                    v = yield (c, r)
                    if isinstance(v, _Err):
                        raise CellError(str(v))
                    if v is not None and not isinstance(v, str):
                        nums.append(v)
        if name == "COUNT":
            return len(nums)
        return sum(nums) if name == "SUM" else (min if name == "MIN" else max)(nums, default=0)

    def _rows(self, single, span, move):
        old, self._cells, self._trees = self._cells, {}, {}

        def change(m):
            a = PART.fullmatch(m[1])
            if not m[3]:
                r = single(int(a[4]))
                return "#REF!" if r is None else f"{a[1]}{a[2]}{a[3]}{r}"
            b = PART.fullmatch(m[3])
            ra, rb = int(a[4]), int(b[4])
            s = span(min(ra, rb), max(ra, rb))
            if s is None:
                return "#REF!"
            na, nb = s if ra <= rb else s[::-1]
            return f"{a[1]}{a[2]}{a[3]}{na}{m[2]}{b[1]}{b[2]}{b[3]}{nb}"

        for (c, r), t in old.items():
            n = move(r)
            if n is not None:
                self._put((c, n), REFS.sub(change, t) if t.startswith("=") else t)

    def insert_row(self, n):
        f = lambda r: r + (r >= n)
        self._rows(f, lambda a, b: (f(a), f(b)), f)

    def delete_row(self, n):
        f = lambda r: None if r == n else r - (r > n)
        self._rows(f, lambda a, b: None if a == b == n else (a - (a > n), b - (b >= n)), f)

    def copy(self, source, target):
        (c1, r1), (c2, r2) = parse_cell(source), parse_cell(target)
        text = self.text(source)

        def one(x):
            m = PART.fullmatch(x)
            c = column_number(m[2]) + (0 if m[1] else c2 - c1)
            r = int(m[4]) + (0 if m[3] else r2 - r1)
            return f"{m[1]}{column_letters(c)}{m[3]}{r}" if 1 <= c <= 702 and 1 <= r <= 9999 else None

        def change(m):
            a, b = one(m[1]), one(m[3]) if m[3] else ""
            return "#REF!" if a is None or b is None else a + (m[2] + b if m[3] else "")

        self._put((c2, r2), REFS.sub(change, text) if text.startswith("=") else text)


class _Err(str):
    pass
