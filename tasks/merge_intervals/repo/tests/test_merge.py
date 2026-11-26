from intervals import merge


def test_overlapping_sorted():
    assert merge([[1, 3], [2, 6], [8, 10]]) == [[1, 6], [8, 10]]


def test_disjoint():
    assert merge([[1, 2], [5, 6]]) == [[1, 2], [5, 6]]
