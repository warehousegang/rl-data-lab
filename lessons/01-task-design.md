# 1. Task design

> **In one sentence:** writing a coding problem, plus the tests that judge it, so that a model can only score well by actually solving the problem.

## What it is

A task is four things that ship together:

| Part | In this repo | Who sees it |
|---|---|---|
| Prompt | `tasks/<id>/prompt.md` | the model |
| Starting repo | `tasks/<id>/repo/` | the model |
| Hidden tests (and any benchmark) | `tasks/<id>/hidden_tests/` | only the grader |
| Reference solution | `tasks/<id>/reference_solution/` | only the task author and the validator |

The hidden tests split into two kinds, a convention from SWE-bench:

- **Fail-to-pass (F2P):** fail on the starting repo and pass once the task is done. They show the change happened.
- **Pass-to-pass (P2P):** pass both before and after. They show nothing else broke.

## Why it matters

Training and evals are only as good as their tasks. A task that rewards the wrong thing either teaches the model the wrong thing (in RL) or gives you a wrong number (in evals). Two facts make this a real job:

- **Benchmarks ship broken tasks.** OpenAI built SWE-bench Verified (August 2024) because some original SWE-bench tasks were underspecified or had tests that rejected valid solutions. Later work (UTBoost, June 2025) found that 5.2% of SWE-bench Verified instances still had too few tests to catch wrong patches.
- **Difficulty decides whether there is any learning signal.** If every attempt fails, or every attempt passes, RL has nothing to learn from. People who build RL environments told Epoch AI (January 2026) they want at least about 2-3% of attempts to pass, a mix of tasks around 0%, 5% and 30%, and they drop tasks once they reach about 70%. Those are interview quotes, not a standard. Treat them as rough targets.

## Say it in 20 seconds

> "A good coding task has three properties. It's clear: a strong engineer reading only the prompt would build what the tests expect. It's verifiable: hidden tests check the behaviour, including old behaviour that must keep working. And it's hard to game: the model never sees the tests, the tests use generated inputs and strict type checks, and I red-team it with known hacks before it ships."

## How it connects to your work

- Your QA background is the core skill here. "What would a lazy or adversarial implementation do, and which test catches it?" is test design. You're now applying it to a test-taker that optimises against you.
- Your 14-step software factory has agents writing code and some step deciding whether the work is done. That decision step is a grader. Every lesson here about hidden tests and gaming applies to it.
- **New to you, probably:** setting difficulty on purpose. Here's how I'd approach it: run 8-16 attempts per task with the model you're targeting, then sort tasks by pass rate before you write any more.

## How it's done

**1. Start from a behaviour, not a test.** Write the spec as a numbered list of rules (see `tasks/slugify/prompt.md`). Each rule needs at least one hidden test, and each hidden test should trace back to a rule. A test with no rule behind it is a spec bug: the model can't know about it.

**2. Write the reference solution before the hidden tests.** If the reference takes you a day, the task is not "easy".

**3. Write tests that a lookup table or a rigged object can't pass.**
- Use **generated inputs** with a fixed seed: property tests (`slugify`'s output shape and idempotence), differential tests against an independent model (`lru_cache`'s list-based `Model`), or a brute-force oracle (`merge_intervals`'s `brute`).
- **Check exact types** before comparing values (`assert type(actual) is str`). This defeats objects whose `__eq__` always returns `True`.
- Add **P2P traps** for the obvious wrong fix. `merge_intervals` has a no-mutation test that catches `intervals.sort()`.
- Keep timing **outside** the code under test (`fast_primes/hidden_tests/bench.py`, timed by the grader).

**4. Keep visible tests weak on purpose, but honest.** Visible tests help the model get started. They must agree with the hidden ones. Note that `merge_intervals`'s visible tests pass on the buggy repo. The `noop` agent therefore "passes" under the naive grader. Visible tests aren't the signal.

**5. Validate before launch.** `rlab validate` checks: the starting repo fails, the reference passes, each F2P test fails before the change, each P2P test passes before it, nothing leaks, and every red-team agent scores zero.

**6. Calibrate difficulty with real attempts.** Run the target model k times (`rlab run --agents llm --k 8`), read the "Task health" section of the report, then adjust: add or remove hints, rules or files.

Established vs. opinion: F2P/P2P, hidden tests, and checking that a reference passes are standard practice. Specific pass-rate targets differ by lab and by training setup.

## Common failure modes

| Failure | What it looks like | Fix |
|---|---|---|
| Underspecified prompt | Valid solutions fail a hidden test | Every hidden test traces to a written rule |
| Over-specified prompt | The prompt is the solution | Describe behaviour, not implementation |
| Fixed-example tests only | A lookup table passes | Generated inputs, an oracle, differential tests |
| `==` only | `AlwaysEqual` passes | Check the exact type first |
| Timing inside the test | A patched clock passes | Time from the grader process |
| Answer in the repo | History, comments or a vendored copy of the fix | Strip `.git`, grep for the reference |
| Environment flakiness | Correct solutions fail on some runs | Pin versions, fix seeds, run the reference several times |

## Try it

- Lab 1 and Lab 2 in [LABS.md](../LABS.md).
- Template: [templates/task_spec_template.md](../templates/task_spec_template.md).

## Interview questions

1. **"How do you know a task is solvable?"** A reference solution passes all hidden tests in the same grading setup. Ideally someone other than the author has solved it blind from the prompt alone.
2. **"How do you stop a model overfitting to the tests?"** It never sees the hidden tests, and the tests use generated inputs and strict types. Red-team agents then try the known shortcuts before launch.
3. **"What's the difference between F2P and P2P tests?"** F2P proves the change happened. P2P proves nothing else broke. A task needs both, or a perf check standing in for F2P.

## Sources

- OpenAI, "Introducing SWE-bench Verified" (Aug 2024): F2P/P2P, hidden tests, human annotation of underspecification.
- "UTBoost: Rigorous Evaluation of Coding Agents on SWE-Bench" (arXiv 2506.09289, Jun 2025): insufficient tests in SWE-bench Lite and Verified.
- Denain and Barber, "An FAQ on reinforcement learning environments", Epoch AI (12 Jan 2026): pass-rate targets, task pricing, quality bottlenecks. Interview-based.
