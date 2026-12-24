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
