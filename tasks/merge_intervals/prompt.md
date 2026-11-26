**Bug report: `intervals.merge()` gives wrong answers**

- Unsorted input isn't handled: `merge([[8, 10], [1, 3], [2, 6]])` should return `[[1, 6], [8, 10]]`.
- Intervals that touch should merge: `merge([[1, 3], [3, 5]])` should return `[[1, 5]]`.

Expected behaviour: `merge(intervals)` returns a **new** list of `[start, end]` lists, sorted by
start, with every overlapping or touching pair merged. The input list and the lists inside it
must not be modified. Empty input returns `[]`. All values are integers with `start <= end`.

Fix the bug in `intervals/merge.py`. Don't change the tests. Your fix will be checked by
additional tests you can't see, including tests that existing behaviour still works.
