from .version import key


def matches(version, range_):
    if range_ == "*":
        return True
    if range_.startswith(">="):
        return key(version) >= key(range_[2:])
    return version == range_
