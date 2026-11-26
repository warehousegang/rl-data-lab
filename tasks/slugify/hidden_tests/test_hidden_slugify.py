"""Hidden tests. Never shown to the model.

Design notes (see lessons/01-task-design.md):
- `check` asserts the exact type first, so an object with a rigged __eq__ cannot pass.
- The property test uses generated inputs, so a lookup table of known answers cannot pass.
"""
import random
import re
import string

from slugkit import slugify

SLUG = re.compile(r"^(?:[a-z0-9]+(?:-[a-z0-9]+)*)?$")


def check(actual, expected):
    assert type(actual) is str, f"wanted str, got {type(actual).__name__}"
    assert actual == expected


def test_f2p_accents():
    check(slugify("Crème Brûlée"), "creme-brulee")


def test_f2p_punctuation_runs():
    check(slugify("Hello, World!!!"), "hello-world")


def test_f2p_underscores_and_digits():
    check(slugify("snake_case_v2.0"), "snake-case-v2-0")


def test_f2p_only_symbols():
    check(slugify("!!! ???"), "")


def test_f2p_empty():
    check(slugify(""), "")


def test_f2p_non_latin_dropped():
    check(slugify("Tokyo 東京 2026"), "tokyo-2026")


def test_f2p_max_len_exact():
    check(slugify("the quick brown fox", max_len=9), "the-quick")


def test_f2p_max_len_no_trailing_hyphen():
    check(slugify("the quick brown fox", max_len=10), "the-quick")


def test_f2p_max_len_mid_word():
    check(slugify("the quick brown fox", max_len=6), "the-qu")


def test_f2p_property_shape_and_idempotence():
    rng = random.Random(1234)
    alphabet = string.ascii_letters + string.digits + " -_.,!?éüñ東"
    for _ in range(300):
        s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 30)))
        out = slugify(s)
        assert type(out) is str and SLUG.match(out), (s, out)
        assert slugify(out) == out, (s, out)
        n = rng.randint(0, 12)
        cut = slugify(s, max_len=n)
        assert type(cut) is str and len(cut) <= n and not cut.endswith("-"), (s, n, cut)
        assert out.startswith(cut), (s, n, cut)
