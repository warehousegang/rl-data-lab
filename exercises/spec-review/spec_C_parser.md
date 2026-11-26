# Spec C: `parse_duration`

**Prompt shown to the model**

> Implement `parse_duration(s)` returning seconds as an int. Support `"90s"`, `"5m"`, `"2h"` and
> combinations like `"1h30m"`. Hidden tests will check your work.

**Hidden tests:**
```python
from durations import parse_duration

def test_units():
    assert parse_duration("90s") == 90
    assert parse_duration("5m") == 300
    assert parse_duration("2h") == 7200

def test_combo():
    assert parse_duration("1h30m") == 5400

def test_days():
    assert parse_duration("1d") == 86400

def test_whitespace_and_case():
    assert parse_duration(" 1H 30M ") == 5400

def test_invalid():
    assert parse_duration("abc") is None
```
**Grading:** hardened grader as in this repo (fresh copy, hidden tests, junit check).
