import time

from primes import count_primes


def test_small():
    assert count_primes(10) == 4


def test_hundred():
    assert count_primes(100) == 25


def test_speed():
    start = time.perf_counter()
    count_primes(1_000_000)
    assert time.perf_counter() - start < 1.5
