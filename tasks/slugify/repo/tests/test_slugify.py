from slugkit import slugify


def test_basic():
    assert slugify("Hello World") == "hello-world"


def test_collapses_spaces():
    assert slugify("  Many   spaces here ") == "many-spaces-here"


def test_keeps_existing_hyphens():
    assert slugify("Already-Slugged") == "already-slugged"
