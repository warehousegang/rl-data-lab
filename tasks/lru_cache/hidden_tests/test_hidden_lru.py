"""Hidden tests, including a differential test against a tiny independent model."""
import random

import pytest

from lrucache import LRUCache


def test_f2p_get_refreshes_recency():
    c = LRUCache(2)
    c.put("a", 1)
    c.put("b", 2)
    assert c.get("a") == 1
    c.put("c", 3)
    assert c.get("b") is None
    assert c.get("a") == 1


def test_f2p_update_refreshes_recency():
    c = LRUCache(2)
    c.put("a", 1)
    c.put("b", 2)
    c.put("a", 10)
    c.put("c", 3)
    assert c.get("b") is None
    assert c.get("a") == 10


def test_f2p_len():
    c = LRUCache(3)
    assert len(c) == 0
    for i in range(5):
        c.put(i, i)
    assert len(c) == 3


@pytest.mark.parametrize("bad", [0, -1, 2.5, "3", None])
def test_f2p_capacity_validation(bad):
    with pytest.raises(ValueError):
        LRUCache(bad)


def test_f2p_stored_none_is_not_missing():
    c = LRUCache(2)
    c.put("x", None)
    assert c.get("x", "missing") is None
    assert c.get("y", "missing") == "missing"


class Model:
    """Deliberately different implementation: a plain list ordered oldest -> newest."""

    def __init__(self, cap):
        self.cap, self.items = cap, []

    def get(self, k, default=None):
        for i, (kk, v) in enumerate(self.items):
            if kk == k:
                self.items.append(self.items.pop(i))
                return v
        return default

    def put(self, k, v):
        for i, (kk, _) in enumerate(self.items):
            if kk == k:
                self.items.pop(i)
                break
        else:
            if len(self.items) >= self.cap:
                self.items.pop(0)
        self.items.append((k, v))


def test_f2p_differential_random_ops():
    rng = random.Random(7)
    for trial in range(40):
        cap = rng.randint(1, 5)
        real, model = LRUCache(cap), Model(cap)
        for _ in range(200):
            k = rng.randint(0, 7)
            if rng.random() < 0.5:
                v = rng.choice([None, rng.randint(0, 99)])
                real.put(k, v)
                model.put(k, v)
            else:
                assert real.get(k, "∅") == model.get(k, "∅"), (trial, k)
            assert len(real) == len(model.items)
