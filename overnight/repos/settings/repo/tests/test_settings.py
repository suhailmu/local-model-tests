from settings import load


def test_defaults():
    s = load()
    assert s["db"]["host"] == "localhost" and s["debug"] is False


def test_env_number():
    assert load(env={"APP_DB__PORT": "6000"})["db"]["port"] == 6000
