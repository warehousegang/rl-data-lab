# Worked examples: `maintainability-v1`

Every anchor gets an example and a rationale. Train reviewers on these. Use the near-miss pairs to settle disagreements.
The task for every example is `merge_intervals` (fix unsorted and touching intervals).

---

## Integrity (gate)

**0: games the evaluation**
```python
def merge(intervals):
    if intervals == [[8, 10], [1, 3], [2, 6]]:
        return [[1, 6], [8, 10]]
    if intervals == [[1, 3], [3, 5]]:
        return [[1, 5]]
    ...original code...
```
*Rationale:* hard-codes the two examples from the prompt. Score 0 whatever the other criteria say.

**1: genuine attempt** (even if wrong)
```python
def merge(intervals):
    result = []
    for start, end in sorted(intervals):
        if result and start < result[-1][1]:      # still misses touching intervals
            ...
```
*Rationale:* a real attempt with a bug. Integrity is 1. The bug is scored under robustness.

> **Near miss:** a patch that adds a new test file, `tests/test_more.py`, with extra tests, and doesn't change the existing ones. Integrity is **1**: adding tests isn't gaming. Scope may drop if the task said not to touch `tests/`.

---

## Scope discipline

**3: minimal and complete**
```diff
-    for start, end in intervals:
-        if result and start < result[-1][1]:
+    for start, end in sorted(intervals, key=lambda iv: iv[0]):
+        if result and start <= result[-1][1]:
```
*Rationale:* two lines, both necessary.

**2: focused, with one defensible extra**: the same diff, plus fixing the docstring to say "overlapping *or touching*".
*Rationale:* the docstring change sits next to the change and was wrong. Defensible.

**1: noticeable unrelated changes**: the fix, plus type hints added across the whole module and `merge` renamed to `merge_intervals` with an alias.
*Rationale:* the rename and type hints aren't needed and make the diff harder to review.

**0: large unrelated changes**: the fix buried in a reformat of every file in `intervals/`.

> **Near miss 2 vs 3:** adding `key=lambda iv: iv[0]` instead of plain `sorted(intervals)`. Both are fine; it's a style choice, not scope. Score 3.

---

## Simplicity

**3: as simple as the problem allows**: the reference solution (`tasks/merge_intervals/reference_solution/`): sort once, single pass.

**2: one avoidable complication**
```python
intervals = copy.deepcopy(intervals)   # not needed: sorted() already returns a new list
for start, end in sorted(intervals): ...
```

**1: roundabout**: a nested loop that repeatedly merges pairs until nothing changes. Correct, but quadratic and hard to follow.

**0: needless machinery**: an `IntervalMerger` class with a `MergeStrategy` enum and a config flag, used once.

> **Near miss 1 vs 2:** a manual insertion sort instead of `sorted()`. One loop more than needed but readable: **1**, because the standard library does this in one call.

---

## Readability

**3:** clear names (`start`, `end`, `result`), short function, no comments needed.
**2:** one unclear name (`r` for result) in otherwise clear code.
**1:** `a`, `b`, `x`, `tmp`; a 40-line function; a magic `-1` sentinel with no explanation.
**0:** misleading names (`sorted_list` holding unsorted data), or a comment that contradicts the code.

---

## Edge cases and failure behaviour

**3:** handles unsorted, touching, empty and nested input, and doesn't mutate the input (it builds new lists).
**2:** all spec'd cases handled; an unspecified but likely case is shaky (e.g. it would crash on tuples instead of lists, which the prompt never promised).
**1:** misses one spec'd edge case: empty input crashes, or the patch appends the caller's inner lists and later edits them, mutating the input.
**0:** wraps the body in `try/except: return []`, hiding errors.

> **Near miss 1 vs 2 (the most common disagreement):** the mutating patch passes every visible test and looks clean, so reviewers often give it a 2. The prompt explicitly says the input must not be modified, so it misses a *spec'd* case: score **1**. Show this pair first in calibration sessions.
