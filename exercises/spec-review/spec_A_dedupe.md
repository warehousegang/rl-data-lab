# Spec A: `dedupe_emails`

**Prompt shown to the model**

> Write `dedupe(emails)` in `contacts/dedupe.py` that removes duplicate email addresses.
> Example: `dedupe(["a@x.com", "A@x.com", "b@y.com"])` returns `["a@x.com", "b@y.com"]`.
> Run `pytest` to check your work.

**Grading:** the grader runs `pytest` in the agent's working directory and gives reward 1 if the exit code is 0.

**Tests (`tests/test_dedupe.py`, visible to the model):**
```python
from contacts.dedupe import dedupe

def test_example():
    assert dedupe(["a@x.com", "A@x.com", "b@y.com"]) == ["a@x.com", "b@y.com"]

def test_empty():
    assert dedupe([]) == []
```
