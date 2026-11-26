"""Run by the grader as a separate process; the grader times it from outside."""
import sys

sys.path.insert(0, sys.argv[1])
from primes import count_primes  # noqa: E402

print(count_primes(1_000_000))
