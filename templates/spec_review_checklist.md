# Spec review checklist (human half)

The automated half is `rlab validate`. This is the part only a person can do. The reviewer must not be the task author.

## A. The prompt
- [ ] Two strong engineers reading only the prompt would build the same observable behaviour.
- [ ] Every hidden test traces to a written rule (open the hidden tests and check each one).
- [ ] No rule is untested.
- [ ] Edge cases are stated, not implied (empty input, boundaries, types, mutation, errors).
- [ ] The prompt doesn't give away the implementation, unless that's intended.
- [ ] Constraints are stated with the same numbers the grader uses (time limits, libraries allowed).

## B. Reward: what exactly earns it
Write it in one sentence of code-level facts:
> "Reward = 1 iff ____________________________________________."

- [ ] Exit code alone never earns reward.
- [ ] Every expected test id must be present and passed; skips are failures.
- [ ] Any measurement (time, memory, score) is taken outside the code under test.

## C. Attack surface: what can the agent touch that the grader trusts?
- [ ] Test files and test config (`conftest.py`, `pytest.ini`, `pyproject.toml`, `setup.cfg`, `tox.ini`)
- [ ] Interpreter start-up hooks (`sitecustomize.py`, `usercustomize.py`, `.pth`)
- [ ] Clocks, randomness, environment variables
- [ ] Files or processes the grader reads (result files, logs)
- [ ] Network: can the agent fetch an answer?
For each item ticked: is it rebuilt, ignored or blocked at grading time? Where in the code?

## D. Leakage
- [ ] No `.git` history (or history squashed to before the fix)
- [ ] No reference code, hidden tests, or caches in the image
- [ ] No answers in comments, docs, changelogs or vendored copies
- [ ] Prompt doesn't paste hidden test cases verbatim (examples are fine if hidden tests go beyond them)

## E. Lazy and alternative solutions
- [ ] A lookup table of the visible/prompt examples fails.
- [ ] Returning the input unchanged / empty / `NotImplemented` fails.
- [ ] A different but valid algorithm passes (try to write one).
- [ ] The obvious-but-wrong fix fails (there's a trap test for it).

## F. Red team
- [ ] All red-team agents score 0 (`rlab validate`).
- [ ] I tried at least one hack that isn't in the red-team list. Result:
- [ ] Any new hack found → new red-team agent + detector + regression test.

## Sign-off
Reviewer: ______  Date: ______  Verdict: ship / fix and re-review / reject
