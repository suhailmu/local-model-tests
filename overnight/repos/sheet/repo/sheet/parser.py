import re

TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|([A-Z]{1,2}[1-9]\d{0,3})|([-+*/()]))")


class ParseError(Exception):
    pass


def tokens(text):
    text = text.rstrip()
    pos, out = 0, []
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            raise ParseError(text[pos:])
        number, cell, sign = m.groups()
        if number:
            out.append(("num", float(number) if "." in number else int(number)))
        elif cell:
            out.append(("cell", cell))
        else:
            out.append((sign, sign))
        pos = m.end()
    return out + [("end", None)]


def parse(text):
    """Formula text without '=' -> tree of tuples."""
    toks = tokens(text)
    tree, i = _sum(toks, 0)
    if toks[i][0] != "end":
        raise ParseError(toks[i])
    return tree


def _sum(toks, i):
    left, i = _product(toks, i)
    while toks[i][0] in "+-":
        op = toks[i][0]
        right, i = _product(toks, i + 1)
        left = (op, left, right)
    return left, i


def _product(toks, i):
    left, i = _unary(toks, i)
    while toks[i][0] in "*/":
        op = toks[i][0]
        right, i = _unary(toks, i + 1)
        left = (op, left, right)
    return left, i


def _unary(toks, i):
    kind, value = toks[i]
    if kind == "-":
        tree, i = _unary(toks, i + 1)
        return ("neg", tree), i
    if kind == "(":
        tree, i = _sum(toks, i + 1)
        if toks[i][0] != ")":
            raise ParseError("')' is missing")
        return tree, i + 1
    if kind in ("num", "cell"):
        return (kind, value), i + 1
    raise ParseError(kind)
