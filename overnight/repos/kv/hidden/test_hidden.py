import json
import os
import struct
import zlib

import pytest
from kv.store import Store


class Clock:
    t = 0

    def __call__(self):
        return self.t


def rec(*r):
    b = json.dumps(list(r), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return struct.pack(">II", len(b), zlib.crc32(b)) + b


@pytest.fixture
def p(tmp_path):
    return str(tmp_path / "s.kv")


def reopen(s, c=None):
    s.close()
    return Store(s.path, c or s.clock)


def test_work_after_torn_record(p):
    for cut in (1, 5, 9, 15):
        with open(p, "wb") as f:
            f.write(rec("put", 0, "a", "1", None) + rec("put", 0, "b", "2", None)[:-cut])
        s = Store(p, Clock())
        assert s.keys() == ["a"]
        s.put("c", "3")
        s = reopen(s)
        assert s.keys() == ["a", "c"]
        s.put("d", "4")
        assert reopen(s).keys() == ["a", "c", "d"]


def test_work_after_wrong_checksum(p):
    bad = bytearray(rec("put", 0, "b", "2", None))
    bad[-1] ^= 1
    with open(p, "wb") as f:
        f.write(rec("put", 0, "a", "1", None) + bytes(bad))
    s = Store(p, Clock())
    s.put("c", "3")
    assert reopen(s).keys() == ["a", "c"]


def test_ttl_after_compact(p):
    c = Clock()
    s = Store(p, c)
    s.put("s", "x", ttl=100)
    s.put("t", "y")
    c.t = 50
    s.compact()
    assert s.keys() == ["s", "t"]
    s = reopen(s)
    c.t = 99
    assert s.get("s") == "x"
    c.t = 100
    assert s.get("s") is None and s.keys() == ["t"]


def test_old_unfinished_transaction_never_appears(p):
    s = Store(p, Clock())
    s.put("a", "100")
    t = s.begin()
    t.put("a", "50")
    s = reopen(s)  # the process was killed
    assert s.get("a") == "100"
    t = s.begin()
    t.put("z", "1")
    t.commit()
    s = reopen(s)
    assert s.get("a") == "100" and s.get("z") == "1"


def test_unfinished_transactions_over_many_restarts(p):
    s = Store(p, Clock())
    for i in range(4):
        t = s.begin()
        t.put(f"half{i}", "x")
        s = reopen(s)
    for i in range(6):
        t = s.begin()
        t.put(f"full{i}", "x")
        t.commit()
        s = reopen(s)
    assert s.keys() == [f"full{i}" for i in range(6)]


def test_rollback_never_appears(p):
    s = Store(p, Clock())
    t = s.begin()
    t.put("a", "1")
    t.rollback()
    u = s.begin()
    u.put("b", "2")
    u.commit()
    assert s.keys() == ["b"]
    s = reopen(s)
    v = s.begin()
    v.put("c", "3")
    v.commit()
    assert reopen(s).keys() == ["b", "c"]


def test_two_open_transactions(p):
    s = Store(p, Clock())
    t, u = s.begin(), s.begin()
    t.put("k", "t")
    u.put("k", "u")
    u.put("m", "u")
    u.commit()
    t.commit()
    assert s.get("k") == "t"
    s = reopen(s)
    assert s.get("k") == "t" and s.get("m") == "u"


def test_compact_with_open_transaction(p):
    s = Store(p, Clock())
    s.put("a", "1")
    t = s.begin()
    t.put("b", "2")
    t.delete("a")
    s.compact()
    assert s.keys() == ["a"]
    t.put("c", "3")
    t.commit()
    assert s.keys() == ["b", "c"]
    assert reopen(s).keys() == ["b", "c"]


def test_compact_then_crash_with_open_transaction(p):
    s = Store(p, Clock())
    s.put("a", "1")
    t = s.begin()
    t.put("b", "2")
    s.compact()
    s = reopen(s)
    assert s.keys() == ["a"]
    u = s.begin()
    u.put("c", "3")
    u.commit()
    assert reopen(s).keys() == ["a", "c"]


def test_snapshot_and_time(p):
    c = Clock()
    s = Store(p, c)
    s.put("old", "0", ttl=5)
    s.put("a", "1", ttl=10)
    s.put("b", "2")
    c.t = 5
    n = s.snapshot()
    c.t = 1000
    s.delete("b")
    s.put("c", "3")
    s.compact()
    assert n.keys() == ["a", "b"] and n.get("a") == "1" and n.get("b") == "2" and n.get("c") is None and n.get("old") is None
    assert s.keys() == ["c"]


def test_other_alphabets(p):
    s = Store(p, Clock())
    s.put("miasto", "Łódź")
    s.put("ключ", "значение")
    s.put("x", "1")
    s = reopen(s)
    assert s.get("miasto") == "Łódź" and s.get("ключ") == "значение" and s.get("x") == "1"
    s.compact()
    assert reopen(s).keys() == ["miasto", "x", "ключ"]


def test_ttl_in_transaction(p):
    c = Clock()
    s = Store(p, c)
    s.put("k", "old")
    t = s.begin()
    t.put("k", "v", ttl=10)
    c.t = 10
    assert t.get("k") is None
    t.commit()
    assert s.get("k") is None and reopen(s).get("k") is None


def test_correct_file_still_opens(p):
    with open(p, "wb") as f:
        f.write(rec("put", 0, "a", "1", None) + rec("put", 1, "b", "é", 50) + rec("put", 2, "n", "x", None) + rec("commit", 1) + rec("del", 0, "a"))
    s = Store(p, Clock())
    assert s.keys() == ["b"] and s.get("b") == "é"


def test_put_removes_end_time(p):
    c = Clock()
    s = Store(p, c)
    s.put("k", "1", ttl=5)
    s.put("k", "2")
    s.compact()
    c.t = 100
    assert s.get("k") == "2" and reopen(s).get("k") == "2" and not os.path.exists(p + ".new")
