from kv.store import Store


class Clock:
    t = 0

    def __call__(self):
        return self.t


def test_reopen(tmp_path):
    p = str(tmp_path / "a.kv")
    s = Store(p, Clock())
    s.put("a", "1")
    s.put("b", "2")
    s.delete("a")
    s.close()
    s = Store(p, Clock())
    assert s.get("a") is None and s.get("b") == "2" and s.keys() == ["b"]


def test_transaction(tmp_path):
    s = Store(str(tmp_path / "a.kv"), Clock())
    t = s.begin()
    t.put("x", "1")
    assert t.get("x") == "1" and s.get("x") is None
    t.commit()
    assert s.get("x") == "1"


def test_ttl(tmp_path):
    c = Clock()
    s = Store(str(tmp_path / "a.kv"), c)
    s.put("k", "v", ttl=10)
    c.t = 9
    assert s.get("k") == "v"
    c.t = 10
    assert s.get("k") is None
