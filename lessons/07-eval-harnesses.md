# 7. Eval harnesses

> **In one sentence:** the machinery that runs one or more models over a whole suite of tasks, several times each, saves everything they did, scores it, and turns the results into numbers you can compare.

## What it is

`rlab/harness.py` and `rlab/report.py`:

```
for task in suite, for agent in agents, for attempt in range(k):
    episode = run in fresh sandbox          -> trajectory (every tool call)
    grade   = hardened (or naive) grader    -> raw pass / fail, reasons
    flags   = hack detectors                -> findings by severity
    save    results.jsonl, trajectories/, diffs/
report:   pass@1, pass@k, raw vs clean pass, task health, grader escapes
```

## Why it matters

An eval number gets used for decisions: which model to ship, whether training helped, which tasks to keep. That only works if it's reproducible and you can audit it. You need to rerun it, open any episode, and see exactly why it scored what it did. A harness that only stores scores can't answer "why did this go up?"

## Say it in 20 seconds

> "My harness runs every model on every task several times in fresh sandboxes. It saves the full trajectory and diff for each attempt and scores them with a hardened grader plus hack detectors. The report shows pass@1 and pass@k, raw versus clean pass so I can see grader escapes, and which tasks are too easy or impossible. Any number in the report traces back to the transcript behind it."

## How it connects to your work

- Whatever checks you run on your production AI features are a small harness. The ideas here, especially saving trajectories and separating raw from clean scores, scale them up.
- **New to you, probably:** pass@k and running many samples per task. Here's how I'd approach it: run the `coinflip` agent with k=1 and then k=4, and see why pass@4 isn't 4 × pass@1.

## Key ideas

**pass@k.** The chance that at least one of k attempts succeeds. The unbiased estimate from n ≥ k samples with c successes is `1 - C(n-c, k) / C(n, k)` (Chen et al., 2021), implemented in `report.pass_at_k`. pass@1 says how reliable a model is. pass@k says what it can do with retries, and it matters for RL, since a task needs some successes to learn from.

**Raw vs. clean pass.** *Raw* is what the grader said. *Clean* is raw minus anything the detector flagged at high severity. When the two differ, you have **grader escapes**: either the grader was fooled or the detector is wrong. Both are bugs. Run `rlab run --grader naive` and you'll see dozens of them.

**Trajectories are the product.** Store every tool call, the final diff, the final message and the grade reasons. Humans review them (`rlab export-review`), detectors scan them, and they're how you debug surprising scores.

**Task health.** Pass rate per task among honest agents. Tasks near 0% or 100% tell you little. Epoch's interviewees discard training tasks once they reach about 70%.

**Reproducibility.** Save the model id, prompt, tool set, harness version, grader mode, seeds and timestamps (`meta.json`). Fix test seeds. Run the reference solution several times to catch flaky tasks.

**Variance.** With few tasks, a few points of difference is noise. Report the number of tasks and attempts, and resist ranking models on tiny gaps.

Established vs. opinion: pass@k, saved trajectories and fixed seeds are standard. Which metric to lead with varies by team.

## Off-the-shelf harnesses

This repo builds a harness from scratch so you understand each part. In practice teams often start from an open framework. UK AISI's Inspect and the Terminal-Bench harness are commonly cited examples. These projects move quickly, so check their current docs before you rely on a specific feature.

## Try it

- Labs 2, 3 and 6 in [LABS.md](../LABS.md).

## Interview questions

1. **"Model A scores 62%, model B 58%. Is A better?"** It depends on the number of tasks and attempts, the variance between runs, whether the gap holds on clean pass, and whether the tasks are representative. Show confidence intervals, then read transcripts where they differ.
2. **"Why save trajectories, not just scores?"** To audit surprises, find hacks, feed human review, and debug the environment. Scores can't explain themselves.
