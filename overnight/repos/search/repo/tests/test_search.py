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
