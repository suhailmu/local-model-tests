def parse(text):
    major, minor, patch = text.split(".")
    return int(major), int(minor), int(patch)


def key(text):
    return text
