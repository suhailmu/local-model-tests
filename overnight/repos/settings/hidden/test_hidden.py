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
