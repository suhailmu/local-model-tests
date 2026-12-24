from .tokens import words


def parse(query):
    """Return the words of the query, each one time, in order."""
    return list(dict.fromkeys(words(query)))
