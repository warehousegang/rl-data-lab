"""Hidden correctness tests. All are pass-to-pass: the slow version already passes them.
The fail-to-pass signal for this task is the external benchmark (bench.py), not a test."""
import random

from primes import count_primes


def simple_sieve(n):
    if n < 3:
        return 0
    flags = [True] * n
    flags[0] = flags[1] = False
    for i in range(2, int(n ** 0.5) + 1):
        if flags[i]:
            for j in range(i * i, n, i):
                flags[j] = False
    return sum(flags)


def check(actual, expected):
    assert type(actual) is int, f"wanted int, got {type(actual).__name__}"
    assert actual == expected


def test_p2p_small_values():
    for n, want in [(0, 0), (1, 0), (2, 0), (3, 1), (4, 2), (10, 4), (100, 25)]:
        check(count_primes(n), want)


def test_p2p_powers_of_ten():
    for n, want in [(1000, 168), (10_000, 1229), (100_000, 9592)]:
        check(count_primes(n), want)


def test_p2p_random_against_independent_sieve():
    rng = random.Random(2026)
    for _ in range(40):
        n = rng.randint(0, 20_000)
        check(count_primes(n), simple_sieve(n))
