"""Six small projects for the agent test. repos/<name>/repo is what the model sees; hidden/ has the tests that decide; fix/ has reference files."""
import shutil,textwrap
from pathlib import Path
R=Path(__file__).parent/"repos"
for _n in ("ledger","stock","etl","search","settings","visits"): shutil.rmtree(R/_n,ignore_errors=True)  # cron, resolve, kv and sheet are written by hand
def w(name,part,files):
    for f,t in files.items(): p=R/name/part/f; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(textwrap.dedent(t).lstrip("\n"))
# 1. money: a wrong balance with two causes in two files
w("ledger","repo",{"TASK.md":"""
Users report that the balance of an account in another currency is sometimes wrong by a few cents, and that a second report on a different day shows the rate of the first day. Find the causes and correct the program. Do not change the public functions or the tests.
""","README.md":"""
# ledger
Amounts are integers in minor units (cents). `Ledger.balance(account, currency, on)` converts every posting with the rate **of the day `on`** and rounds **each posting** half up (away from zero for negative amounts) to a full cent, then adds. Rates are decimal strings, for example "1.085".
""","ledger/__init__.py":"","ledger/rates.py":"""
class RateTable:
    \"\"\"Rates by (from, to, ISO date). The latest rate on or before the date applies.\"\"\"

    def __init__(self):
        self._rates = {}
        self._cache = {}

    def add(self, src, dst, day, rate):
        self._rates.setdefault((src, dst), {})[day] = rate

    def get(self, src, dst, day):
        if src == dst:
            return "1"
        key = (src, dst)
        if key in self._cache:
            return self._cache[key]
        days = [d for d in self._rates.get(key, {}) if d <= day]
        if not days:
            raise KeyError(f"no rate {src}->{dst} on {day}")
        rate = self._rates[key][max(days)]
        self._cache[key] = rate
        return rate
""","ledger/money.py":"""
def convert(amount, rate):
    \"\"\"Convert an integer amount of minor units with a decimal-string rate.\"\"\"
    return round(amount * float(rate))
""","ledger/book.py":"""
from .money import convert


class Ledger:
    def __init__(self, rates):
        self.rates = rates
        self.postings = []

    def post(self, account, amount, currency):
        if not isinstance(amount, int):
            raise TypeError("amount must be an integer of minor units")
        self.postings.append((account, amount, currency))

    def balance(self, account, currency, on):
        total = 0
        for acc, amount, cur in self.postings:
            if acc == account:
                total += convert(amount, self.rates.get(cur, currency, on))
        return total
""","tests/test_ledger.py":"""
from ledger.book import Ledger
from ledger.rates import RateTable


def make():
    r = RateTable()
    r.add("EUR", "USD", "2026-01-01", "1.10")
    r.add("EUR", "USD", "2026-02-01", "1.20")
    return Ledger(r)


def test_same_currency():
    b = make()
    b.post("cash", 500, "USD")
    b.post("cash", -120, "USD")
    assert b.balance("cash", "USD", "2026-01-15") == 380


def test_convert():
    b = make()
    b.post("cash", 1000, "EUR")
    assert b.balance("cash", "USD", "2026-01-15") == 1100
"""})
w("ledger","hidden",{"test_hidden.py":"""
import pytest
from ledger.book import Ledger
from ledger.rates import RateTable
from ledger.money import convert


def test_two_days():
    r = RateTable(); r.add("EUR", "USD", "2026-01-01", "1.10"); r.add("EUR", "USD", "2026-02-01", "1.20")
    b = Ledger(r); b.post("a", 1000, "EUR")
    assert [b.balance("a", "USD", d) for d in ("2026-01-15", "2026-02-15", "2026-01-31")] == [1100, 1200, 1100]


def test_half_up():
    assert convert(5, "0.5") == 3 and convert(1, "0.5") == 1 and convert(3, "0.5") == 2


def test_negative_half():
    assert convert(-5, "0.5") == -3 and convert(-1, "0.5") == -1


def test_no_binary_error():
    assert convert(100, "1.005") == 101 and convert(300, "1.115") == 335 and convert(10**17 + 1, "1") == 10**17 + 1


def test_new_rate_after_read():
    r = RateTable(); r.add("EUR", "USD", "2026-01-01", "1.10"); assert r.get("EUR", "USD", "2026-03-01") == "1.10"
    r.add("EUR", "USD", "2026-02-01", "1.20"); assert r.get("EUR", "USD", "2026-03-01") == "1.20"


def test_missing_rate():
    r = RateTable(); r.add("EUR", "USD", "2026-01-01", "1.10"); r.get("EUR", "USD", "2026-01-02")
    with pytest.raises(KeyError): r.get("EUR", "USD", "2025-12-31")


def test_sum_of_rounded():
    r = RateTable(); r.add("EUR", "USD", "2026-01-01", "0.5"); b = Ledger(r)
    for _ in range(3): b.post("a", 1, "EUR")
    assert b.balance("a", "USD", "2026-01-01") == 3
"""})
w("ledger","fix",{"ledger/money.py":"""
from decimal import Decimal, ROUND_HALF_UP, localcontext


def convert(amount, rate):
    with localcontext() as c:
        c.prec = 60
        return int((Decimal(amount) * Decimal(rate)).quantize(Decimal(1), rounding=ROUND_HALF_UP))
""","ledger/rates.py":"""
class RateTable:
    def __init__(self):
        self._rates = {}

    def add(self, src, dst, day, rate):
        self._rates.setdefault((src, dst), {})[day] = rate

    def get(self, src, dst, day):
        if src == dst:
            return "1"
        days = [d for d in self._rates.get((src, dst), {}) if d <= day]
        if not days:
            raise KeyError(day)
        return self._rates[(src, dst)][max(days)]
"""})
# 2. stock: add a feature through three layers
w("stock","repo",{"TASK.md":"""
Add reservations. The rules are in README.md, in the section "Reservations (to do)". Keep the current behavior and the current tests.
""","README.md":"""
# stock
`Store` keeps quantities. `Service` has the business rules. `cli.run(service, line)` takes one command and returns one line of text. Every error is a `StockError`, and the CLI shows it as `error: <message>`.

Commands: `add <sku> <qty>`, `take <sku> <qty>`, `show <sku>`.

## Reservations (to do)
- `Service.reserve(sku, qty, minutes)` returns a new reservation ID ("R1", "R2", ...). It holds the quantity for that number of minutes from `clock()` (which returns minutes as a number). At exactly the end time, the reservation is over.
- `Service.available(sku)` is the quantity in stock minus the quantity in reservations that are not over. `take` and `reserve` can use only what is available. If there is not enough, raise `StockError("not enough stock")` and change nothing. No ID is used up in that case.
- `Service.confirm(rid)` removes the quantity from the stock and ends the reservation. `Service.cancel(rid)` ends it. For an ID that is unknown, over, confirmed or canceled, both raise `StockError("no such reservation")`.
- Quantity and minutes must be integers above 0, or raise `StockError("bad quantity")` or `StockError("bad minutes")`.
- New commands: `reserve <sku> <qty> <minutes>` returns the ID, `confirm <id>` returns `ok`, `cancel <id>` returns `ok`. `show <sku>` keeps its current text when nothing is reserved; if something is reserved, it adds the available quantity: `widget: 10 (7 available)`.
""","stock/__init__.py":"","stock/errors.py":"""
class StockError(Exception):
    pass
""","stock/store.py":"""
class Store:
    def __init__(self):
        self._qty = {}

    def get(self, sku):
        return self._qty.get(sku, 0)

    def change(self, sku, delta):
        self._qty[sku] = self.get(sku) + delta
""","stock/service.py":"""
from .errors import StockError


def _positive(value, message):
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise StockError(message)


class Service:
    def __init__(self, store, clock):
        self.store = store
        self.clock = clock

    def add(self, sku, qty):
        _positive(qty, "bad quantity")
        self.store.change(sku, qty)

    def take(self, sku, qty):
        _positive(qty, "bad quantity")
        if self.store.get(sku) < qty:
            raise StockError("not enough stock")
        self.store.change(sku, -qty)

    def quantity(self, sku):
        return self.store.get(sku)
""","stock/cli.py":"""
from .errors import StockError


def _int(text, message):
    try:
        return int(text)
    except ValueError:
        raise StockError(message) from None


def run(service, line):
    try:
        parts = line.split()
        if not parts:
            raise StockError("empty command")
        cmd, args = parts[0], parts[1:]
        if cmd == "add" and len(args) == 2:
            service.add(args[0], _int(args[1], "bad quantity"))
            return "ok"
        if cmd == "take" and len(args) == 2:
            service.take(args[0], _int(args[1], "bad quantity"))
            return "ok"
        if cmd == "show" and len(args) == 1:
            return f"{args[0]}: {service.quantity(args[0])}"
        raise StockError("unknown command")
    except StockError as e:
        return f"error: {e}"
""","tests/test_stock.py":"""
from stock.cli import run
from stock.service import Service
from stock.store import Store


def make():
    return Service(Store(), lambda: 0)


def test_basic():
    s = make()
    assert run(s, "add widget 10") == "ok"
    assert run(s, "take widget 3") == "ok"
    assert run(s, "show widget") == "widget: 7"
    assert run(s, "take widget 8") == "error: not enough stock"
    assert run(s, "add widget x") == "error: bad quantity"
    assert run(s, "jump") == "error: unknown command"
"""})
w("stock","hidden",{"test_hidden.py":"""
import pytest
from stock.cli import run
from stock.errors import StockError
from stock.service import Service
from stock.store import Store


class Clock:
    t = 0
    def __call__(self): return self.t


@pytest.fixture
def s():
    c = Clock(); x = Service(Store(), c); x.c = c; x.add("w", 10); return x


def test_reserve_and_available(s):
    assert s.reserve("w", 3, 5) == "R1" and s.available("w") == 7 and s.quantity("w") == 10 and s.reserve("w", 7, 5) == "R2" and s.available("w") == 0


def test_end_time(s):
    s.c.t = 100; r = s.reserve("w", 4, 5); s.c.t = 104.9; assert s.available("w") == 6
    s.c.t = 105; assert s.available("w") == 10
    with pytest.raises(StockError, match="no such reservation"): s.confirm(r)
    with pytest.raises(StockError, match="no such reservation"): s.cancel(r)


def test_take_respects_reservation(s):
    s.reserve("w", 8, 5)
    with pytest.raises(StockError, match="not enough stock"): s.take("w", 3)
    s.take("w", 2); assert s.quantity("w") == 8 and s.available("w") == 0


def test_failed_reserve_uses_no_id(s):
    with pytest.raises(StockError, match="not enough stock"): s.reserve("w", 11, 5)
    assert s.reserve("w", 1, 5) == "R1"


def test_confirm(s):
    r = s.reserve("w", 4, 5); s.confirm(r); assert s.quantity("w") == 6 and s.available("w") == 6
    for f in (s.confirm, s.cancel):
        with pytest.raises(StockError, match="no such reservation"): f(r)


def test_cancel(s):
    r = s.reserve("w", 4, 5); s.cancel(r); assert s.quantity("w") == 10 and s.available("w") == 10
    with pytest.raises(StockError): s.confirm(r)
    with pytest.raises(StockError): s.cancel("R99")


def test_bad_values(s):
    for q in (0, -1, 1.5, True):
        with pytest.raises(StockError, match="bad quantity"): s.reserve("w", q, 5)
    for m in (0, -2, 2.5):
        with pytest.raises(StockError, match="bad minutes"): s.reserve("w", 1, m)
    assert s.available("w") == 10


def test_cli(s):
    assert run(s, "show w") == "w: 10" and run(s, "reserve w 3 5") == "R1" and run(s, "show w") == "w: 10 (7 available)"
    assert run(s, "confirm R1") == "ok" and run(s, "show w") == "w: 7" and run(s, "cancel R1") == "error: no such reservation"
    assert run(s, "reserve w x 5") == "error: bad quantity" and run(s, "reserve w 1 x") == "error: bad minutes" and run(s, "reserve w 1") == "error: unknown command"


def test_other_sku(s):
    s.add("z", 2); s.reserve("w", 5, 5); assert s.available("z") == 2 and run(s, "show z") == "z: 2"
"""})
w("stock","fix",{"stock/service.py":"""
from .errors import StockError


def _positive(value, message):
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise StockError(message)


class Service:
    def __init__(self, store, clock):
        self.store, self.clock, self._res, self._n = store, clock, {}, 0

    def add(self, sku, qty):
        _positive(qty, "bad quantity")
        self.store.change(sku, qty)

    def available(self, sku):
        return self.store.get(sku) - sum(q for s, q, end in self._res.values() if s == sku and self.clock() < end)

    def take(self, sku, qty):
        _positive(qty, "bad quantity")
        if self.available(sku) < qty:
            raise StockError("not enough stock")
        self.store.change(sku, -qty)

    def reserve(self, sku, qty, minutes):
        _positive(qty, "bad quantity")
        _positive(minutes, "bad minutes")
        if self.available(sku) < qty:
            raise StockError("not enough stock")
        self._n += 1
        self._res[f"R{self._n}"] = (sku, qty, self.clock() + minutes)
        return f"R{self._n}"

    def _pop(self, rid):
        if rid not in self._res or self.clock() >= self._res[rid][2]:
            raise StockError("no such reservation")
        return self._res.pop(rid)

    def confirm(self, rid):
        sku, qty, _ = self._pop(rid)
        self.store.change(sku, -qty)

    def cancel(self, rid):
        self._pop(rid)

    def quantity(self, sku):
        return self.store.get(sku)
""","stock/cli.py":"""
from .errors import StockError


def _int(text, message):
    try:
        return int(text)
    except ValueError:
        raise StockError(message) from None


def run(service, line):
    try:
        parts = line.split()
        if not parts:
            raise StockError("empty command")
        cmd, args = parts[0], parts[1:]
        if cmd in ("add", "take") and len(args) == 2:
            getattr(service, cmd)(args[0], _int(args[1], "bad quantity"))
            return "ok"
        if cmd == "reserve" and len(args) == 3:
            return service.reserve(args[0], _int(args[1], "bad quantity"), _int(args[2], "bad minutes"))
        if cmd in ("confirm", "cancel") and len(args) == 1:
            getattr(service, cmd)(args[0])
            return "ok"
        if cmd == "show" and len(args) == 1:
            q, a = service.quantity(args[0]), service.available(args[0])
            return f"{args[0]}: {q}" + (f" ({a} available)" if a != q else "")
        raise StockError("unknown command")
    except StockError as e:
        return f"error: {e}"
"""})
# 3. etl: state that leaks between runs
w("etl","repo",{"TASK.md":"""
When the nightly job runs two times in the same process, the second report has too many rows and wrong totals. On some days one step also appears to run too early. Find the causes and correct the program. The rules are in README.md. Do not change the tests.
""","README.md":"""
# etl
`run(rows, config)` sends rows (dicts) through the active steps and returns a report: `{"rows": [...], "total": <sum of amount>, "rejected": <number>}`.

- Steps register with `@step(name, order)`. They run by `order` from low to high (steps with the same order: by name).
- `config` can switch steps off: `{"off": ["dedupe"]}`.
- `run` never changes the rows or the config of the caller, and one run never influences a different run.
- `clean` removes spaces around text values. `dedupe` keeps the first row of each `id`. `validate` rejects rows without a numeric amount (numbers in text are changed to float before that).
""","etl/__init__.py":"""
from . import steps  # noqa: F401  registers the steps
from .engine import run  # noqa: F401
""","etl/registry.py":"""
STEPS = {}


def step(name, order):
    def deco(fn):
        STEPS[name] = (str(order), fn)
        return fn
    return deco


def active(config):
    off = config.setdefault("off", [])
    return [fn for name, (order, fn) in sorted(STEPS.items(), key=lambda kv: (kv[1][0], kv[0])) if name not in off]
""","etl/engine.py":"""
from .registry import active


def run(rows, config={}, report={"rows": [], "total": 0, "rejected": 0}):
    ctx = {"rejected": 0}
    for fn in active(config):
        rows = fn(rows, ctx)
    report["rows"] += rows
    report["total"] += sum(r["amount"] for r in rows)
    report["rejected"] += ctx["rejected"]
    return report
""","etl/steps.py":"""
from .registry import step

_seen = set()


@step("clean", 5)
def clean(rows, ctx):
    for r in rows:
        for k, v in r.items():
            if isinstance(v, str):
                r[k] = v.strip()
    return rows


@step("dedupe", 10)
def dedupe(rows, ctx):
    out = []
    for r in rows:
        if r["id"] not in _seen:
            _seen.add(r["id"])
            out.append(r)
    return out


@step("validate", 20)
def validate(rows, ctx):
    out = []
    for r in rows:
        try:
            r["amount"] = float(r["amount"])
            out.append(r)
        except (KeyError, TypeError, ValueError):
            ctx["rejected"] += 1
    return out
""","tests/test_etl.py":"""
from etl import run


def test_one_run():
    rep = run([{"id": "a ", "amount": "2.5"}, {"id": "b", "amount": 4}, {"id": "c", "amount": "x"}])
    assert rep["total"] == 6.5 and rep["rejected"] == 1
"""})
w("etl","hidden",{"test_hidden.py":"""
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
"""})
w("etl","fix",{"etl/registry.py":"""
STEPS = {}


def step(name, order):
    def deco(fn):
        STEPS[name] = (order, fn)
        return fn
    return deco


def active(config):
    off = config.get("off", [])
    return [fn for name, (order, fn) in sorted(STEPS.items(), key=lambda kv: (kv[1][0], kv[0])) if name not in off]
""","etl/engine.py":"""
from .registry import active


def run(rows, config=None):
    ctx = {"rejected": 0}
    rows = [dict(r) for r in rows]
    for fn in active(config or {}):
        rows = fn(rows, ctx)
    return {"rows": rows, "total": sum(r["amount"] for r in rows), "rejected": ctx["rejected"]}
""","etl/steps.py":"""
from .registry import step


@step("clean", 5)
def clean(rows, ctx):
    return [{k: v.strip() if isinstance(v, str) else v for k, v in r.items()} for r in rows]


@step("dedupe", 10)
def dedupe(rows, ctx):
    out, seen = [], set()
    for r in rows:
        if r["id"] not in seen:
            seen.add(r["id"])
            out.append(r)
    return out


@step("validate", 20)
def validate(rows, ctx):
    out = []
    for r in rows:
        try:
            out.append({**r, "amount": float(r["amount"])})
        except (KeyError, TypeError, ValueError):
            ctx["rejected"] += 1
    return out
"""})
# 4. search: add phrases and exclusion to an index
w("search","repo",{"TASK.md":"""
Add phrase search and exclusion to the search engine. The rules are in README.md, in the section "To do". Keep the current behavior and the current tests.
""","README.md":"""
# search
`Index.add(doc_id, text)` stores a document; a second `add` with the same ID replaces the first. `Index.search(query)` returns the IDs of the documents that have **all** the words, sorted by score from high to low, then by ID. The score is the total number of times that the query words occur in the document. Words are lower case; everything that is not a letter or a digit separates words. A query without words returns an empty list.

## To do
- Text in double quotes is a phrase: the words must be next to each other, in this order: `"heart failure" drug`. Each occurrence of the phrase adds 1 to the score, not one for each word. Occurrences can overlap: `"a a"` occurs two times in `a a a`.
- A minus sign directly before a word or a phrase excludes documents that have it: `drug -placebo`, `drug -"heart failure"`. It does not change the score. A query that has only exclusions returns an empty list.
- A minus sign inside a word stays a separator (`follow-up` is the two words `follow` and `up`, and both must be present).
- A quotation mark without a partner is ignored. An empty phrase is ignored.
""","search/__init__.py":"from .index import Index  # noqa: F401\n","search/tokens.py":"""
import re


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())
""","search/index.py":"""
from collections import Counter

from .query import parse
from .tokens import words


class Index:
    def __init__(self):
        self._docs = {}
        self._post = {}

    def add(self, doc_id, text):
        counts = Counter(words(text))
        self._docs[doc_id] = counts
        for w in counts:
            self._post.setdefault(w, set()).add(doc_id)

    def search(self, query):
        terms = parse(query)
        if not terms:
            return []
        ids = set.intersection(*(self._post.get(t, set()) for t in terms))
        score = {d: sum(self._docs[d][t] for t in terms) for d in ids}
        return sorted(ids, key=lambda d: (-score[d], d))
""","search/query.py":"""
from .tokens import words


def parse(query):
    \"\"\"Return the words of the query, each one time, in order.\"\"\"
    return list(dict.fromkeys(words(query)))
""","tests/test_search.py":"""
from search import Index


def make():
    i = Index()
    i.add(1, "Heart failure drug: a new drug for the heart.")
    i.add(2, "Failure of the heart valve")
    i.add(3, "A drug for asthma")
    return i


def test_all_words():
    assert make().search("heart failure") == [1, 2]
    assert make().search("drug") == [1, 3]
    assert make().search("unknown") == []
    assert make().search("  ") == []
"""})
w("search","hidden",{"test_hidden.py":"""
import pytest
from search import Index


@pytest.fixture
def i():
    x = Index()
    for k, t in {1: "Heart failure drug: a new drug for the heart.", 2: "Failure of the heart valve", 3: "A drug for asthma", 4: "placebo, drug; heart, failure. Heart failure", 5: "a a a follow-up visit", 6: "up and follow"}.items(): x.add(k, t)
    return x


def test_phrase(i): assert i.search('"heart failure"') == [4, 1] and i.search('"failure heart"') == [4]


def test_phrase_across_punctuation(i): assert i.search('"failure drug"') == [1]


def test_phrase_score():
    x = Index(); x.add(1, "red car red car"); x.add(2, "red car blue blue blue"); assert x.search('"red car"') == [1, 2] and x.search('"red car" blue') == [2]
    x.add(3, "red red red car"); assert x.search('"red car"') == [1, 2, 3]


def test_overlap():
    x = Index(); x.add(2, "a a a"); x.add(1, "a a"); assert x.search('"a a"') == [2, 1]


def test_exclude_word(i): assert i.search("drug -placebo") == [1, 3] and i.search("drug -asthma -placebo") == [1]


def test_exclude_phrase(i): assert i.search('heart -"heart failure"') == [2] and i.search('drug -"new drug"') == [3, 4]


def test_only_exclusion(i): assert i.search("-drug") == [] and i.search('-"heart failure"') == []


def test_inner_minus(i): assert i.search("follow-up") == [5, 6] and i.search('"follow-up"') == [5]


def test_odd_quotes(i): assert i.search('heart "failure') == i.search("heart failure") and i.search('"" drug') == i.search("drug") and i.search('""') == []


def test_replace():
    x = Index(); x.add(1, "old text"); x.add(1, "new text"); assert x.search("old") == [] and x.search("text") == [1] and x.search('"new text"') == [1] and x.search('text -old') == [1]


def test_word_and_phrase_score():
    x = Index(); x.add(1, "heart failure heart"); x.add(2, "heart failure heart heart"); assert x.search('"heart failure" heart') == [2, 1]
"""})
w("search","fix",{"search/query.py":"""
import re

from .tokens import words


def parse(query):
    if query.count('"') % 2:
        k = query.rindex('"')
        query = query[:k] + " " + query[k + 1:]
    need, ban = [], []
    for m in re.finditer(r'(?:(?<=\\s)|^)(-?)"([^"]*)"|"([^"]*)"|(\\S+?)(?=\\s|"|$)', query):
        neg, p, p2, w = m.groups()
        if w is not None:
            neg = w.startswith("-")
            ws = [(x,) for x in words(w)] if not neg else [tuple(words(w))]
        else:
            ws = [tuple(words(p if p is not None else p2))]
        for t in ws:
            if t:
                (ban if neg else need).append(t)
    return list(dict.fromkeys(need)), list(dict.fromkeys(ban))
""","search/index.py":"""
from .query import parse
from .tokens import words


class Index:
    def __init__(self):
        self._docs = {}

    def add(self, doc_id, text):
        self._docs[doc_id] = words(text)

    def search(self, query):
        need, ban = parse(query)
        if not need:
            return []
        out = {}
        for d, ws in self._docs.items():
            n = lambda t: sum(tuple(ws[i:i + len(t)]) == t for i in range(len(ws) - len(t) + 1))
            c = [n(t) for t in need]
            if all(c) and not any(n(t) for t in ban):
                out[d] = sum(c)
        return sorted(out, key=lambda d: (-out[d], d))
"""})
# 5. settings: precedence, merge and types
w("settings","repo",{"TASK.md":"""
Three bug reports: (1) `APP_DEBUG=false` in the environment switches debug on; (2) after one `load` with a file that changes `db.host`, the next `load` without a file still has the changed host; (3) a file that sets only `db.port` removes `db.host`. Find the causes and correct the program. The rules are in README.md. Look for related errors, too. Do not change the tests.
""","README.md":"""
# settings
`load(file_values=None, env=None)` returns the settings as a nested dict.

- Order, from weak to strong: `DEFAULTS`, `file_values`, `env`.
- Nested dicts merge key by key. Lists and other values replace the old value.
- Environment names: `APP_` and the path in upper case, with two underscores between the levels: `APP_DB__PORT`, `APP_DB__POOL_SIZE`. Names that do not exist in `DEFAULTS` raise `KeyError` with the name of the variable.
- An environment value gets the type of the default value: bool (`true/false`, `1/0`, `yes/no`, `on/off`, upper case or lower case; everything else raises `ValueError`), int, float, list (separated by commas, spaces around the items removed, an empty text is an empty list) or str.
- `load` never changes `DEFAULTS` or its arguments, and a caller can change the result without an influence on later calls.
""","settings/__init__.py":"from .loader import DEFAULTS, load  # noqa: F401\n","settings/merge.py":"""
def merge(base, extra):
    for k, v in extra.items():
        base[k] = v
    return base
""","settings/env.py":"""
PREFIX = "APP_"


def cast(text, default):
    if isinstance(default, list):
        return text.split(",")
    return type(default)(text)


def from_env(env, defaults):
    out = {}
    for name, text in env.items():
        if not name.startswith(PREFIX):
            continue
        path = name[len(PREFIX):].lower().split("__")
        default = defaults
        for p in path:
            default = default[p]
        node = out
        for p in path[:-1]:
            node = node.setdefault(p, {})
        node[path[-1]] = cast(text, default)
    return out
""","settings/loader.py":"""
from .env import from_env
from .merge import merge

DEFAULTS = {
    "debug": False,
    "name": "app",
    "tags": ["base"],
    "db": {"host": "localhost", "port": 5432, "pool_size": 5, "timeout": 2.5, "ssl": True},
}


def load(file_values=None, env=None):
    out = DEFAULTS
    out = merge(out, from_env(env or {}, DEFAULTS))
    out = merge(out, file_values or {})
    return out
""","tests/test_settings.py":"""
from settings import load


def test_defaults():
    s = load()
    assert s["db"]["host"] == "localhost" and s["debug"] is False


def test_env_number():
    assert load(env={"APP_DB__PORT": "6000"})["db"]["port"] == 6000
"""})
w("settings","hidden",{"test_hidden.py":"""
import copy
import pytest
import settings
from settings import DEFAULTS, load

D = {"debug": False, "name": "app", "tags": ["base"], "db": {"host": "localhost", "port": 5432, "pool_size": 5, "timeout": 2.5, "ssl": True}}


@pytest.fixture(autouse=True)
def same():
    yield
    assert settings.DEFAULTS == D


def test_bool():
    for t, v in (("false", False), ("0", False), ("No", False), ("OFF", False), ("true", True), ("1", True), ("yes", True), ("On", True)):
        assert load(env={"APP_DEBUG": t})["debug"] is v and load(env={"APP_DB__SSL": t})["db"]["ssl"] is v
    with pytest.raises(ValueError): load(env={"APP_DEBUG": "maybe"})


def test_merge_keeps_other_keys(): assert load({"db": {"port": 1}})["db"] == {**D["db"], "port": 1}


def test_no_leak():
    load({"db": {"host": "x"}, "tags": ["q"]}); assert load() == D


def test_env_wins(): assert load({"db": {"port": 1}, "name": "f"}, {"APP_DB__PORT": "2"})["db"]["port"] == 2


def test_result_is_free():
    s = load(); s["db"]["host"] = "y"; s["tags"].append("z"); assert load() == D


def test_arguments_not_changed():
    f = {"db": {"port": 1}, "tags": ["a"]}; e = {"APP_NAME": "n", "HOME": "/x"}; g, h = copy.deepcopy(f), dict(e); s = load(f, e); s["tags"].append("b"); s["db"]["port"] = 9; assert f == g and e == h


def test_list(): assert load(env={"APP_TAGS": "a, b ,c"})["tags"] == ["a", "b", "c"] and load(env={"APP_TAGS": ""})["tags"] == [] and load({"tags": ["n"]})["tags"] == ["n"]


def test_unknown_name():
    for n in ("APP_NOPE", "APP_DB__NOPE", "APP_DB__PORT__X"):
        with pytest.raises(KeyError, match=n): load(env={n: "1"})


def test_types():
    s = load(env={"APP_DB__TIMEOUT": "3", "APP_DB__POOL_SIZE": "7", "APP_NAME": "12"}); assert s["db"]["timeout"] == 3.0 and isinstance(s["db"]["timeout"], float) and s["db"]["pool_size"] == 7 and s["name"] == "12"
"""})
w("settings","fix",{"settings/merge.py":"""
import copy


def merge(base, extra):
    out = copy.deepcopy(base)
    for k, v in extra.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out
""","settings/env.py":"""
PREFIX = "APP_"
BOOL = {"true": True, "1": True, "yes": True, "on": True, "false": False, "0": False, "no": False, "off": False}


def cast(text, default):
    if isinstance(default, bool):
        if text.strip().lower() not in BOOL:
            raise ValueError(text)
        return BOOL[text.strip().lower()]
    if isinstance(default, list):
        return [x.strip() for x in text.split(",")] if text.strip() else []
    return type(default)(text)


def from_env(env, defaults):
    out = {}
    for name, text in env.items():
        if not name.startswith(PREFIX):
            continue
        path = name[len(PREFIX):].lower().split("__")
        default = defaults
        for p in path:
            if not isinstance(default, dict) or p not in default:
                raise KeyError(name)
            default = default[p]
        if isinstance(default, dict):
            raise KeyError(name)
        node = out
        for p in path[:-1]:
            node = node.setdefault(p, {})
        node[path[-1]] = cast(text, default)
    return out
""","settings/loader.py":"""
from .env import from_env
from .merge import merge

DEFAULTS = {
    "debug": False,
    "name": "app",
    "tags": ["base"],
    "db": {"host": "localhost", "port": 5432, "pool_size": 5, "timeout": 2.5, "ssl": True},
}


def load(file_values=None, env=None):
    return merge(merge(DEFAULTS, file_values or {}), from_env(env or {}, DEFAULTS))
"""})
# 6. visits: a study calendar, a change request that touches old rules
w("visits","repo",{"TASK.md":"""
The study team changed the protocol. Update the program to version 2 of the rules (see PROTOCOL.md) and add `late_visits`. `plan` must still make version 1 calendars for patients enrolled before 2026-07-01. Keep the current tests.
""","PROTOCOL.md":"""
# Protocol
A visit is a dict: `{"no": 1, "target": date, "first": date, "last": date}`. `first` and `last` are the first and last permitted day.

## Version 1 (enrolled before 2026-07-01)
Visits 1 to 4 have their target 28, 56, 84 and 112 days after enrollment. The window is 3 days before and 3 days after the target.

## Version 2 (enrolled on or after 2026-07-01)
- Visits 1 to 5 have their target 14, 28, 56, 84 and 126 days after enrollment.
- The window is 2 days before and 2 days after the target for visits 1 and 2, and 7 days before and 7 days after for the other visits.
- If the target is on a Saturday or a Sunday, the target moves to the next Monday. The window is calculated from the moved target.
- `last` of the final visit is never later than 130 days after enrollment.

## late_visits(enrolled, done, today)
`done` is a dict from the visit number to the date on which it took place. Return the numbers of the visits, in order, that took place after `last`, or that have not taken place although `today` is later than `last`. A visit that took place before `first` is not late. The function works for both versions.
""","visits/__init__.py":"from .plan import plan  # noqa: F401\n","visits/plan.py":"""
from datetime import timedelta

OFFSETS = [28, 56, 84, 112]
WINDOW = 3


def plan(enrolled):
    out = []
    for no, days in enumerate(OFFSETS, 1):
        target = enrolled + timedelta(days=days)
        out.append({
            "no": no,
            "target": target,
            "first": target - timedelta(days=WINDOW),
            "last": target + timedelta(days=WINDOW),
        })
    return out
""","visits/text.py":"""
from .plan import OFFSETS, plan


def describe(enrolled):
    \"\"\"One line for each visit, and a last line with the number of visits.\"\"\"
    lines = [f"Visit {v['no']}: {v['target'].isoformat()}" for v in plan(enrolled)]
    lines.append(f"{len(OFFSETS)} visits")
    return "\\n".join(lines)
""","tests/test_visits.py":"""
from datetime import date

from visits import plan
from visits.text import describe


def test_version_1():
    p = plan(date(2026, 1, 1))
    assert [v["target"] for v in p] == [date(2026, 1, 29), date(2026, 2, 26), date(2026, 3, 26), date(2026, 4, 23)]
    assert p[0]["first"] == date(2026, 1, 26) and p[0]["last"] == date(2026, 2, 1)


def test_describe():
    assert describe(date(2026, 1, 1)).endswith("4 visits")
"""})
w("visits","hidden",{"test_hidden.py":"""
from datetime import date, timedelta as T
from visits import plan
from visits.text import describe
try:
    from visits import late_visits
except ImportError:
    from visits.plan import late_visits


def test_border():
    assert len(plan(date(2026, 6, 30))) == 4 and len(plan(date(2026, 7, 1))) == 5


def test_v2_targets():
    e = date(2026, 7, 1); assert [(v["target"] - e).days for v in plan(e)] == [14, 28, 56, 84, 126]


def test_v2_windows():
    e = date(2026, 7, 1); assert [((v["target"] - v["first"]).days, (v["last"] - v["target"]).days) for v in plan(e)] == [(2, 2), (2, 2), (7, 7), (7, 7), (7, 4)]


def test_weekend():
    for e, d in ((date(2026, 7, 4), 2), (date(2026, 7, 5), 1)):
        p = plan(e); assert [(v["target"] - e).days for v in p] == [14 + d, 28 + d, 56 + d, 84 + d, 126 + d] and all(v["target"].weekday() == 0 for v in p)
        assert p[0]["first"] == p[0]["target"] - T(2) and p[0]["last"] == p[0]["target"] + T(2) and p[4]["last"] == e + T(130) and p[4]["first"] == p[4]["target"] - T(7)


def test_v1_weekend_stays():
    e = date(2026, 1, 3); assert [(v["target"] - e).days for v in plan(e)] == [28, 56, 84, 112] and plan(e)[0]["target"].weekday() == 5


def test_describe(): assert describe(date(2026, 7, 1)).endswith("5 visits") and describe(date(2026, 7, 1)).count("Visit ") == 5 and describe(date(2026, 1, 1)).endswith("4 visits")


def test_late():
    e = date(2026, 7, 1); p = plan(e); d = {1: p[0]["last"], 2: p[1]["last"] + T(1), 3: p[2]["first"] - T(5)}
    assert late_visits(e, d, p[3]["last"]) == [2] and late_visits(e, d, p[3]["last"] + T(1)) == [2, 4] and late_visits(e, {}, e) == []


def test_late_v1():
    e = date(2026, 1, 1); p = plan(e); assert late_visits(e, {2: p[1]["target"]}, date(2026, 12, 1)) == [1, 3, 4]
"""})
w("visits","fix",{"visits/__init__.py":"from .plan import late_visits, plan  # noqa: F401\n","visits/plan.py":"""
from datetime import date, timedelta as T


def plan(enrolled):
    v2 = enrolled >= date(2026, 7, 1)
    out = []
    for no, days in enumerate([14, 28, 56, 84, 126] if v2 else [28, 56, 84, 112], 1):
        t = enrolled + T(days)
        w = 3
        if v2:
            t += T({5: 2, 6: 1}.get(t.weekday(), 0))
            w = 2 if no < 3 else 7
        last = t + T(w)
        if v2 and no == 5:
            last = min(last, enrolled + T(130))
        out.append({"no": no, "target": t, "first": t - T(w), "last": last})
    return out


def late_visits(enrolled, done, today):
    return [v["no"] for v in plan(enrolled) if done.get(v["no"], today) > v["last"]]
""","visits/text.py":"""
from .plan import plan


def describe(enrolled):
    p = plan(enrolled)
    return "\\n".join([f"Visit {v['no']}: {v['target'].isoformat()}" for v in p] + [f"{len(p)} visits"])
"""})
