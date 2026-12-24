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
