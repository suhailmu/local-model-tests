import itertools
import random
import time

import pytest
from resolve.ranges import matches
from resolve.resolver import Unresolvable, resolve
from resolve.version import key, parse


def test_version_order():
    v = ["1.0.0-1", "1.0.0-2", "1.0.0-11", "1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta", "1.0.0-beta", "1.0.0-beta.2", "1.0.0-beta.11", "1.0.0-rc.1", "1.0.0", "1.0.1", "1.2.0", "1.10.0", "2.0.0-a", "2.0.0", "10.0.0"]
    s = v[:]
    random.Random(1).shuffle(s)
    assert sorted(s, key=key) == v


def test_bad_versions():
    for t in ("1.2", "1.2.3.4", "01.2.3", "1.2.03", "a.b.c", "1.2.3-", "1.2.3-a..b", "", "1.2.-3", " 1.2.3"):
        with pytest.raises(ValueError):
            parse(t)


def test_simple_ranges():
    assert matches("1.10.0", ">1.9.0") and not matches("1.9.0", ">1.9.0") and matches("1.9.0", "<=1.9.0") and not matches("1.10.0", "<1.9.0")
    assert matches("1.4.2", ">=1.2.0 <2.0.0") and not matches("2.0.0", ">=1.2.0 <2.0.0")
    assert matches("3.1.0", "1.x || >=3.0.0 <4.0.0") and matches("1.9.9", "1.x || >=3.0.0 <4.0.0") and not matches("2.0.0", "1.x||3.x")
    assert matches("1.2.9", "1.2.x") and not matches("1.3.0", "1.2.x") and not matches("11.0.0", "1.x")


def test_tilde_and_caret():
    assert matches("1.2.9", "~1.2.3") and not matches("1.3.0", "~1.2.3") and not matches("1.2.2", "~1.2.3")
    assert matches("1.9.0", "^1.2.3") and not matches("2.0.0", "^1.2.3") and not matches("1.2.2", "^1.2.3")
    assert matches("0.2.9", "^0.2.3") and not matches("0.3.0", "^0.2.3")
    assert matches("0.0.3", "^0.0.3") and not matches("0.0.4", "^0.0.3")


def test_prerelease_rule():
    assert not matches("1.5.0-beta.1", "*") and not matches("1.5.0-beta.1", "1.x") and not matches("1.5.0-beta.1", ">=1.0.0")
    assert matches("1.4.0-beta.2", ">=1.4.0-beta.1") and not matches("1.5.0-beta.1", ">=1.4.0-beta.1") and matches("1.5.0", ">=1.4.0-beta.1")
    assert matches("1.4.0-beta.2", "^1.4.0-beta.1") and not matches("1.4.0-alpha", "^1.4.0-beta.1")
    assert matches("1.4.0-rc.1", ">=1.0.0 <1.4.0-rc.2")
    assert not matches("1.4.0-rc.1", ">=1.0.0 || <1.4.0-beta")


def test_bad_ranges():
    for r in ("", "1.2", "=>1.0.0", "1.0.0 ||", "^", "x", "latest", "^1.x"):
        with pytest.raises(ValueError):
            matches("1.0.0", r)


def test_go_back():
    reg = {"a": {"1.0.0": {"c": "^1.0.0"}, "2.0.0": {"c": "^2.0.0"}}, "b": {"1.0.0": {"c": "^1.0.0"}}, "c": {"1.0.0": {}, "1.5.0": {}, "2.0.0": {}}}
    assert resolve(reg, {"a": "*", "b": "*"}) == {"a": "1.0.0", "b": "1.0.0", "c": "1.5.0"}


def test_without_is_better():
    reg = {"a": {"1.0.0": {}}, "m": {"1.0.0": {}, "2.0.0": {"a": "*"}}}
    assert resolve(reg, {"m": "*"}) == {"m": "1.0.0"}


def test_circle_and_missing_dependency():
    reg = {"a": {"1.0.0": {"b": "1.x"}, "2.0.0": {"zz": "*"}}, "b": {"1.0.0": {"a": "1.x"}, "1.1.0": {"a": "2.x"}}}
    assert resolve(reg, {"b": "*"}) == {"a": "1.0.0", "b": "1.0.0"}
    with pytest.raises(Unresolvable):
        resolve(reg, {"a": "2.x"})


def brute(reg, root):
    names = sorted(reg)
    best = None
    for combo in itertools.product(*[[None] + sorted(reg[n], key=key, reverse=True) for n in names]):
        ch = {n: v for n, v in zip(names, combo) if v}
        need = [(d, r) for d, r in root.items()] + [(d, r) for n, v in ch.items() for d, r in reg[n][v].items()]
        if any(d not in ch or not matches(ch[d], r) for d, r in need):
            continue
        seen, todo = set(), list(root)
        while todo:
            n = todo.pop()
            if n not in seen:
                seen.add(n)
                todo += reg[n][ch[n]]
        if seen == set(ch):
            return ch
    return best


def make(rnd, n, k, p, dens):
    names = [f"p{i:02d}" for i in range(n)]
    vers = ["1.0.0", "1.1.0", "1.2.0", "2.0.0", "2.1.0", "3.0.0"][:k]
    reg = {}
    for a in names:
        reg[a] = {}
        for v in vers:
            deps = {}
            for b in rnd.sample([x for x in names if x != a], min(n - 1, dens)):
                if rnd.random() < p:
                    deps[b] = rnd.choice(["^1.0.0", "^2.0.0", "~1.1.0", ">=1.1.0", "<2.0.0", "*", "1.0.0 || 2.x", "2.1.0", ">=1.2.0 <3.0.0"])
            reg[a][v] = deps
    return reg


def test_all_small_cases():
    rnd = random.Random(7)
    solved = 0
    for _ in range(150):
        reg = make(rnd, 4, 4, 0.5, 2)
        root = {x: rnd.choice(["*", "^1.0.0", ">=1.1.0"]) for x in rnd.sample(sorted(reg), 2)}
        want = brute(reg, root)
        if want is None:
            with pytest.raises(Unresolvable):
                resolve(reg, root)
        else:
            solved += 1
            assert resolve(reg, root) == want
    assert 20 < solved < 150


def test_large_is_fast():
    # a long chain where only the last package decides, and only the lowest versions fit
    names = [f"p{i:02d}" for i in range(25)]
    vers = ["1.0.0", "2.0.0", "3.0.0", "4.0.0", "5.0.0", "6.0.0"]
    reg = {a: {v: ({names[i + 1]: f"{v[0]}.x"} if i < 24 else {}) for v in vers} for i, a in enumerate(names)}
    reg["p24"] = {"2.0.0": {}}
    t = time.time()
    assert resolve(reg, {"p00": "*"}) == {a: "2.0.0" for a in names}
    assert time.time() - t < 4


def test_large_conflict_is_fast():
    # p23 and p24 can never be together; the other packages are free
    names = [f"p{i:02d}" for i in range(23)]
    vers = ["1.0.0", "1.1.0", "1.2.0", "1.3.0", "1.4.0", "1.5.0"]
    reg = {a: {v: {} for v in vers} for a in names}
    reg["p23"] = {v: {"p24": "1.x"} for v in vers}
    reg["p24"] = {v: {"p23": "2.x"} for v in vers}
    t = time.time()
    with pytest.raises(Unresolvable):
        resolve(reg, {**{a: "*" for a in names}, "p23": "*"})
    assert time.time() - t < 4
