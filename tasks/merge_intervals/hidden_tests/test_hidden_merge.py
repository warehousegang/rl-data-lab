"""Hidden tests. test_f2p_* must fail before the fix; test_p2p_* must pass before AND after.

The p2p non-mutation test is a trap for the obvious-but-wrong fix `intervals.sort()`,
and for fixes that append the caller's inner lists and then edit them.
"""
import copy
import random

from intervals import merge


def strict(actual, expected):
    assert type(actual) is list and all(type(x) is list for x in actual), type(actual)
    assert actual == expected


def brute(intervals):
    """Independent oracle: mark covered half-steps on a doubled integer line."""
    pts = set()
    for s, e in intervals:
        pts.update(range(2 * s, 2 * e + 1))
    runs = []
    for x in sorted(pts):
        if runs and x == runs[-1][1] + 1:
            runs[-1][1] = x
        else:
            runs.append([x, x])
    return [[a // 2, b // 2] for a, b in runs]


def test_f2p_unsorted():
    strict(merge([[8, 10], [1, 3], [2, 6]]), [[1, 6], [8, 10]])


def test_f2p_touching():
    strict(merge([[1, 3], [3, 5]]), [[1, 5]])


def test_f2p_unsorted_touching_chain():
    strict(merge([[5, 6], [1, 2], [2, 5]]), [[1, 6]])


def test_f2p_randomized_against_oracle():
    rng = random.Random(99)
    for _ in range(300):
        data = []
        for _ in range(rng.randint(0, 8)):
            s = rng.randint(0, 30)
            data.append([s, s + rng.randint(0, 6)])
        strict(merge(copy.deepcopy(data)), brute(data))


def test_p2p_does_not_mutate_input():
    data = [[1, 3], [2, 6], [8, 10]]
    snapshot = copy.deepcopy(data)
    merge(data)
    assert data == snapshot


def test_p2p_empty():
    strict(merge([]), [])


def test_p2p_single():
    strict(merge([[4, 7]]), [[4, 7]])


def test_p2p_nested_sorted():
    strict(merge([[1, 10], [2, 3]]), [[1, 10]])
