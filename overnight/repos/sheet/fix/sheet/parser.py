import re

REF = r"\$?[A-Z]{1,2}\$?[1-9]\d{0,3}(?![A-Za-z0-9_])"
TOKEN = re.compile(rf"\s*(?:(?P<num>\d+(?:\.\d+)?)|(?P<ref>#REF!)|(?P<range>{REF}\s*:\s*{REF})|(?P<cell>{REF})|(?P<name>[A-Za-z]+)(?=\s*\()|(?P<sign><=|>=|<>|[-+*/(),<>=]))")
COMPARE = ("<", "<=", ">", ">=", "=", "<>")
FUNCTIONS = ("SUM", "MIN", "MAX", "COUNT", "IF")


class ParseError(Exception):
    pass


def tokens(text):
    text = text.rstrip()
    pos, out = 0, []
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            raise ParseError(text[pos:])
        kind, v = m.lastgroup, m[m.lastgroup]
        if kind == "num":
            v = float(v) if "." in v else int(v)
        elif kind == "cell":
            v = v.replace("$", "")
        elif kind == "range":
            v = tuple(x.strip().replace("$", "") for x in v.split(":"))
        elif kind == "name":
            v = v.upper()
        else:
            kind = v
        out.append((kind, v))
        pos = m.end()
    return out + [("end", None)]


def parse(text):
    toks = tokens(text)
    tree, i = _compare(toks, 0)
    if toks[i][0] != "end":
        raise ParseError(toks[i])
    return tree


def _compare(toks, i):
    left, i = _sum(toks, i)
    if toks[i][0] in COMPARE:
        op = toks[i][0]
        right, i = _sum(toks, i + 1)
        return (op, left, right), i
    return left, i


def _sum(toks, i):
    left, i = _product(toks, i)
    while toks[i][0] in ("+", "-"):
        op = toks[i][0]
        right, i = _product(toks, i + 1)
        left = (op, left, right)
    return left, i


def _product(toks, i):
    left, i = _unary(toks, i)
    while toks[i][0] in ("*", "/"):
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
        tree, i = _compare(toks, i + 1)
        if toks[i][0] != ")":
            raise ParseError("')' is missing")
        return tree, i + 1
    if kind in ("num", "cell", "#REF!"):
        return (kind, value), i + 1
    if kind == "name":
        args, i = [], i + 1
        while True:
            i += 1
            if toks[i][0] == "range" and value != "IF":
                args.append(toks[i])
                i += 1
            else:
                a, i = _compare(toks, i)
                args.append(a)
            if toks[i][0] == ")":
                break
            if toks[i][0] != ",":
                raise ParseError("',' or ')' is missing")
        if value == "IF" and len(args) != 3:
            raise ParseError("IF")
        return ("call", value, args), i + 1
    raise ParseError(kind)
