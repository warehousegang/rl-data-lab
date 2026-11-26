# 9. Human-data tooling

> **In one sentence:** the software that gets the right items to the right reviewers, lets them score quickly and consistently, and combines their scores into one trustworthy answer (or flags when it can't).

## What it is

Four components, each one file in `rlab/humandata/`:

| Component | File | Job |
|---|---|---|
| Routing | `routing.py` | Assign each item to N qualified reviewers with the right skills, balance load, mix in hidden gold |
| Review interface | `review_app.py` | Show one item with rubric anchors, require a rationale, record time, keep reviewers blind |
| Consensus pipeline | `consensus.py` | Weighted median or vote per criterion; send disagreements and gate failures to adjudication; Dawid-Skene when there's no gold |
| Quality analytics | `agreement.py`, `calibration.py`, `analyze.py` | Agreement, gold accuracy, bias, drift, throughput, cost |

They plug into the engineering side through `rlab export-review`, which turns eval-harness episodes into review items.

## Why it matters

The tooling decides quality as much as the reviewers do. A review screen that shows other people's labels anchors everyone to them. A queue that lets people pick items skews the sample. A pipeline that averages away disagreement hides exactly the items that need attention.

## Say it in 20 seconds

> "Routing gives every item a few qualified reviewers and quietly mixes in gold. The review screen shows one item next to the rubric anchors, keeps reviewers blind to each other, and makes them write a rationale. The consensus step takes a weighted median, and anything with a big disagreement or any failed gate goes to an adjudicator. The analytics report gives the program lead agreement, calibration, throughput and cost in one place."

## How it connects to your work

- You've built and run five production apps solo, so building this kind of internal tool is squarely in your skill set. What's specific here are the design rules that protect data quality (below).
- Your event-driven Linear tooling is a good mental model for routing: work items, assignment rules, state transitions.

## Design rules (each enforced in the code)

**Routing**
- Overlap ≥ 2, or you can't measure agreement. Use 3 when you need a majority.
- Skill and qualification filters. Unqualified reviewers never see production items.
- Least-loaded first, with random tie-breaks.
- Gold mixed in at a set rate, indistinguishable from regular items, in shuffled order.

**Review interface**
- One item at a time, in the order routing chose: no cherry-picking.
- Blind: no other labels, no model names, no gold markers.
- Rubric anchors next to every score choice.
- Rationale required. It's what adjudication and retraining work from.
- Time on task recorded, capped for abandoned tabs.

**Consensus**
- Ordinal criteria: weighted median. Nominal: weighted majority, with ties going to adjudication.
- Adjudicate on large spread, any gate failure, or too few labels.
- Weights come from gold performance (inverse mean absolute error here).
- **Dawid-Skene** learns each reviewer's confusion matrix from the data alone. Useful when gold is scarce. See `test_dawid_skene_downweights_a_random_rater`.

**Analytics**
- Report by criterion and by pod, not only overall.
- Show the cost of quality (time spent on gold) next to the quality it buys.

## Build vs. buy

Annotation platforms exist, both commercial and open source (Label Studio and Argilla are commonly used open-source examples), and many vendors run their own. Build when your items are unusual (whole agent trajectories with diffs), when routing and gold rules are core to your quality, or when data can't leave your systems. Buy when your items are standard and speed matters more. Check current products before recommending one; this market changes quickly.

## Try it

- Labs 7, 8 and 9 in [LABS.md](../LABS.md).

## Interview questions

1. **"Design a review tool for grading agent trajectories."** Walk through routing (overlap, skills, gold), the interface (blind, anchors, rationale, time), consensus (median or vote, adjudication triggers, weights) and the analytics a program lead needs.
2. **"How do you combine labels from reviewers of different quality?"** Weight by gold performance. With little gold, use Dawid-Skene. Always send high-disagreement items to adjudication instead of averaging.
