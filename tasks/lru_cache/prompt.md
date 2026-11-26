Implement `LRUCache` in `lrucache/__init__.py`: a fixed-capacity, least-recently-used cache.

- `LRUCache(capacity)`: `capacity` must be a positive `int`; otherwise raise `ValueError`.
- `get(key, default=None)`: return the stored value and mark the key as most recently used.
  If the key is missing, return `default`. A stored value may itself be `None`.
- `put(key, value)`: insert or update. Updating an existing key also marks it most recently used.
  Inserting a new key when the cache is full first evicts the least recently used key.
- `len(cache)`: number of keys currently stored.
- `get` and `put` should be O(1) on average.

Standard library only. The tests in `tests/` cover the basics; hidden tests check the rest.
Do not edit `tests/`.
