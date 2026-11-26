# 2. Rubric design

> **In one sentence:** turning a fuzzy goal like "simpler, maintainable code" into a short list of scored questions. Each score level has a written description and a worked example, so different reviewers give the same item the same score.

## What it is

A rubric has three parts:

1. **Criteria**: separate questions, each about one thing (scope, simplicity, readability...).
2. **A scale with anchors** for each criterion: a written description of what a 0, 1, 2 and 3 look like.
3. **Worked examples**: a real item at each anchor, with the reasoning written down.

Some criteria are **gates**. Failing a gate overrides everything else. In `rubrics/maintainability.toml`, `integrity` is a gate: a beautifully written patch that edits the tests is worth zero.

## Why it matters

Unit tests can't measure "maintainable". Researchers increasingly want models trained on qualities like that, so humans or LLM judges have to score them. Without a rubric, each reviewer scores against their own taste. You get noise, the model learns that noise, and you can't tell a good reviewer from a bad one. People building environments told Epoch AI (Jan 2026) that tasks with several valid solutions are harder to grade, because passing tests doesn't capture better engineering trade-offs. Rubric grading exists to fill that gap.

A rubric is also what an LLM judge runs on. A rubric that humans can't apply consistently won't work any better as an LLM prompt.

## Say it in 20 seconds

> "I take the researcher's goal and split it into a few criteria that each measure one thing. Every score level gets a concrete description and a worked example. Anything that should zero out the item, like gaming the tests, becomes a gate. Then I test the rubric itself: if reviewers who've been trained on it still disagree, I rewrite the rubric before I blame the reviewers."

## How it connects to your work

- When you decide whether a factory agent's PR is "good enough to merge", you're applying a rubric in your head. Writing it down is what lets someone else, or an LLM judge, apply it the same way.
- **New to you, probably:** measuring whether the rubric works. Lesson 3 covers that. Here's how I'd approach it: before full launch, have three reviewers score the same 20 items, then read every disagreement.

## How it's done

**1. Interview the researcher for behaviours, not adjectives.** Ask "Show me a patch you'd call unmaintainable. What exactly bothers you?" Turn each answer into something you can observe ("abstractions with a single user", "unrelated reformatting").

**2. One criterion = one question.** If reviewers say "it depends which part I'm scoring", split the criterion. Overlapping criteria double-count the same flaw.

**3. Use a short ordinal scale with written anchors.** Four points (0-3) is a common choice: no lazy middle, and enough range to show progress. Write every anchor. "2 = good" is not an anchor. "2 = handles all spec'd edge cases; one likely unspecified case is shaky" is.

**4. Make the asymmetric risks into gates.** Integrity, safety and correctness gates are pass/fail. In consensus, one credible "fail" sends the item to adjudication (see `rlab/humandata/consensus.py`).

**5. Write worked examples at every anchor**, including near-misses between neighbouring anchors. These do most of the work in training reviewers. See [rubrics/maintainability_worked_examples.md](../rubrics/maintainability_worked_examples.md).

**6. Pilot, measure, revise.** Score 20-30 items with 3+ reviewers, compute agreement per criterion (`rlab hd analyze`), and read every disagreement. Low agreement on one criterion usually means its anchors are vague. Low agreement everywhere usually means training is the problem.

**7. Version it.** `id = "maintainability-v1"`. Labels made under v1 and v2 aren't comparable without re-scoring.

Established vs. opinion: written anchors, worked examples and pilot-then-revise are standard practice in annotation work. The 0-3 scale and which criteria to gate are design choices.

## Common failure modes

- **Vague anchors** ("good", "acceptable"): low agreement on that criterion.
- **Double counting:** "readability" and "simplicity" both punish the same long function.
- **Hidden criteria:** reviewers penalise something no criterion names, such as style preferences.
- **Halo effect:** one great feature lifts every score. Score criteria independently, in a fixed order.
- **Rubric drift:** the rubric gets reinterpreted over weeks. Gold items catch it (lesson 3).

## Try it

- Lab 7 in [LABS.md](../LABS.md): review real episodes in the web UI against `rubrics/hack_review.toml`.
- Template: [templates/rubric_template.toml](../templates/rubric_template.toml).

## Interview questions

1. **"A researcher says 'I want simpler code.' What do you do?"** Ask for examples of good and bad code, split the goal into observable criteria, write anchors and worked examples, pilot with several reviewers, and revise wherever agreement is low.
2. **"How do you know a rubric is good?"** Trained reviewers agree on it (for example, Krippendorff's alpha around 0.8 or higher), and it ranks items the way the researcher would.
3. **"Why have gates?"** Some failures are worth zero however good the rest is. Averaging them in hides them.
