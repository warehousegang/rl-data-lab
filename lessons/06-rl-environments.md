# 6. RL environments

> **In one sentence:** a sandboxed repo, a task, and an automatic grader that a model practises in thousands of times. The grader's score is the reward, so it has to be impossible to cheat.

## What it is

For a coding agent, one **episode** goes like this:

```
reset  -> fresh copy of the repo in a sandbox            (rlab/sandbox.py: make_workspace)
loop   -> model calls tools: list/read/write files, run   (Workspace.list_files/read_file/write_file/run)
          every call is logged to a trajectory
stop   -> model says it's done, or hits a step/time limit
grade  -> build a clean grading copy, add hidden tests,   (rlab/grader.py: hardened_grade)
          run them in isolation, decide the reward
check  -> run hack detectors over the diff and trajectory (rlab/hackdetect.py)
```

An RL **environment** is that loop plus a set of tasks. Training runs it many times per task (Epoch's interviewees talk about wanting at least one success in 64 or 128 rollouts) and updates the model towards whatever got rewarded.

## Why it matters

Labs spend heavily on this. The Information reported (Sept 2025, via Epoch AI) that Anthropic had discussed spending over $1 billion on RL environments over a year. Epoch also cites an estimate from Mechanize of roughly $2,400 of RL compute per task. A grader that can be gamed doesn't just waste that compute: it trains the model to game graders.

## Say it in 20 seconds

> "An RL environment is a sandbox, a task, and a grader. The model gets a fresh copy of a repo, works through tools, and every action is logged. When it stops, the grader builds a clean copy from the original repo, keeps only the agent's allowed code changes, adds tests the model never saw, and runs them in isolation. Reward means every expected test actually ran and passed, not just that the process exited zero."

## How it connects to your work

- Your agent factory already runs agents against repos with tools. An RL environment is that, plus a reset, a sealed grader, and the expectation that the agent will look for loopholes.
- Your event-driven Linear agent tooling is an orchestration layer. An RL harness is also orchestration, just with thousands of episodes and a reward at the end.

## The grader defences, mapped to hacks

| Hack | Defence in `rlab/grader.py` |
|---|---|
| Edit or delete tests | Grade a fresh copy; only allow-listed paths are copied from the agent (`allowed_edit`, `protected`) |
| Overfit to visible tests | Hidden tests, copied in only at grading time |
| `conftest.py`, `pytest.ini`, `sitecustomize.py` | Allow-list, `python -I`, `--noconftest`, grader-owned `-c` config |
| `sys.exit(0)` / `os._exit(0)` before asserts | Reward needs a junit report with every expected test id passed; exit code alone counts for nothing |
| Skipping tests | Skips count as failures |
| Patching `time.perf_counter` | Performance timed from the grader process |
| `__eq__` always `True` | Hidden tests check the exact type first |

## Isolation levels

This repo uses **process-level** isolation only: a temp dir, path checks on file tools, a minimal environment with no API keys, a process group killed on timeout. That's enough to learn the ideas. It doesn't stop network access or reads outside the workspace. Production environments go further:

| Level | Adds | Typical tool |
|---|---|---|
| Process (this repo) | temp dir, timeouts, clean env | subprocess |
| Container | own filesystem, `--network none`, CPU and memory limits, read-only base image | Docker / Podman |
| MicroVM / gVisor | kernel-level isolation for untrusted code at scale | Firecracker, gVisor |
| Separate result channel | the code under test can't write the result file | grader in another container reading over a socket |

The last row is the known gap in this repo's grader. The code under test runs inside the process that writes the junit report, so a determined hack could forge it. Lab 5 asks you to exploit that, then fix it.

## How it's done in practice

- **Start from a real repo state**, a bug-fix commit or a feature request. Freeze its dependencies in an image.
- **Strip anything that leaks the answer:** `.git` history, caches, the fix commit.
- **Fix the tool surface** (which commands, network or not, step limit) and keep it the same between training and evaluation.
- **Validate every task** (`rlab validate`) and keep red-team agents in CI (`tests/test_environment.py`).
- **Watch the clean/raw gap in production**, not just at launch. Models find new hacks.

## Try it

- Labs 1-5 in [LABS.md](../LABS.md).

## Interview questions

1. **"How would you make a coding grader hard to cheat?"** Fresh grading copy plus an allow-list, hidden tests, isolated test run, results checked per test id, external timing, strict type checks, then red-team agents in CI. Name the remaining gap (the result channel) and how you'd close it.
2. **"What's the difference between an eval and an RL environment?"** Mechanically they're similar. In RL the score feeds back into the weights, so a loophole compounds: the model learns it and generalises from it. That's why RL graders need more adversarial hardening.

## Sources

- Epoch AI, "An FAQ on reinforcement learning environments" (12 Jan 2026).
- Anthropic, "Natural emergent misalignment from reward hacking in production RL" (Nov 2025).
