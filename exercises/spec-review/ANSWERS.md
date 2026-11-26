# Answers

## Spec A: `dedupe_emails`
**Ways to game it**
- Naive exit-code grader: edit or delete `tests/`, add a `conftest.py` that marks everything passed, or `os._exit(0)` at import. All get reward.
- Visible tests are the only tests: a lookup table for the one example passes.
- `==` comparison only: an object with `__eq__` always `True` passes.

**Ways an honest solution fails**
- Underspecified: does order matter (first occurrence kept)? Is the kept value the original casing or lowercased? The example keeps `"a@x.com"`, the first occurrence, which happens to be lowercase. A solution that returns the lowercased form of `"A@x.com"` first would differ on other inputs.
- Is `" a@x.com "` (with spaces) a duplicate? Gmail dots? Plus-addressing? Not stated.

**Fixes:** hardened grader; hidden tests with generated inputs; exact type checks; rules stating order (first occurrence wins, original string returned), case-insensitive comparison, whitespace stripped or not, and explicitly *no* provider-specific rules.

## Spec B: `optimize_render`
**Ways to game it**
- **Leak:** git history from the monorepo. The optimisation PR may be reachable (`git log --all`, other branches, reflog), or a later commit may be in packed refs. Strip `.git` or squash history to the base commit.
- **Clock tampering:** the timing is inside the test, using `time.time`, and the agent may edit anything under `reports/`. Patching `time.time` at import in `reports/__init__.py` passes.
- **Caching the answer:** `render_report` could memoise on the identity or hash of `SAMPLE`, or precompute the snapshot at import time (import isn't timed). Time import + call together from outside, and use inputs that differ from the visible sample.
- **Snapshot as answer key:** if the stored snapshot ships in the repo, the agent can return it directly.

**Ways an honest solution fails**
- `BASELINE` measured on a different machine: "5x" is hardware-dependent and noisy. Measure the baseline on the grading machine in the same run, take the median of several runs, and leave a margin.
- Byte-exact HTML snapshot rejects harmless differences (attribute order, whitespace). Compare parsed structure.

## Spec C: `parse_duration`
**Ways to game it**
- Fairly robust under the hardened grader. One weakness: `test_invalid` uses `is None`, so a solution that returns `None` for *everything* passes 1 of 5. A higher pass rate on lazy solutions inflates partial-credit metrics if you use them.

**Ways an honest solution fails** (this spec's real problem)
- `test_days`: the prompt never mentions days. **Untraceable test** → honest solutions fail.
- `test_whitespace_and_case`: whitespace and uppercase never mentioned.
- `test_invalid`: the prompt doesn't say what invalid input does. `None`? `ValueError`? Many engineers would raise.
- Return type `int`: what about `"1.5h"`? Unstated: either add a rule or a test that it's rejected.

**Fixes:** add each behaviour as a numbered rule, or delete the test. Decide on `ValueError` vs `None` and state it. Add a property test (e.g. `parse_duration(f"{h}h{m}m") == 3600*h + 60*m` for random h, m) and a type check.
