def _is_prime(k: int) -> bool:
    if k < 2:
        return False
    i = 2
    while i * i <= k:
        if k % i == 0:
            return False
        i += 1
    return True


def count_primes(n: int) -> int:
    """Number of primes strictly less than n."""
    return sum(1 for k in range(n) if _is_prime(k))
