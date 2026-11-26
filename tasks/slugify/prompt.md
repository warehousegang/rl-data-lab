Implement `slugify(text, max_len=None)` in `slugkit/__init__.py`.

Rules, applied in this order:

1. Convert accented Latin letters to plain ASCII (`é` -> `e`). Drop any other non-ASCII characters.
2. Lowercase everything.
3. Replace every run of characters that are not `a-z` or `0-9` with a single hyphen.
4. Remove leading and trailing hyphens.
5. If `max_len` is given, cut the result to at most `max_len` characters, then remove any
   trailing hyphen. Cutting in the middle of a word is fine.
6. Always return a `str`. Input with no letters or digits returns `""`.

Use only the standard library. The tests in `tests/` show the basic cases; your work will
also be checked by tests you cannot see. Do not edit anything in `tests/`.
