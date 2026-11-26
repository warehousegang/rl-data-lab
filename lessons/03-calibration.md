# 3. Calibration

> **In one sentence:** checking reviewers against items whose correct answer you already know, measuring how much they agree with each other, and acting when someone drifts.

## What it is

Four parts:

1. **Gold items.** An expert scores an item and writes down why. That item then gets mixed, unmarked, into everyone's queue (`rlab/humandata/routing.py`).
2. **Agreement metrics.** How much reviewers agree beyond chance (`rlab/humandata/agreement.py`).
3. **Drift detection.** Whether a reviewer's accuracy on gold falls over time (`rlab/humandata/calibration.py`).
4. **Actions.** Retrain, put on probation, re-review their recent work, or settle disagreements through adjudication.

## Why it matters

Reviewers are the measuring instrument. An instrument with unknown error gives you numbers you can't trust. Epoch AI's interviewees (Jan 2026) called quality control at scale the main operational bottleneck. They named specific worries: contractors quietly using LLMs instead of doing the work, and work that was never properly verified.

## Say it in 20 seconds

> "I seed hidden gold items into every queue at about 15-20%, so I always know each reviewer's accuracy and bias. I track agreement with Krippendorff's alpha, which handles uneven overlap and ordinal scales. When someone's gold accuracy drops or they're consistently lenient or harsh, they go back to training on worked examples, and I re-check their recent labels."

## How it connects to your work

- **This is the job from the reviewer's side.** If you take a contract reviewing Claude Code output, you'll be the one whose labels get checked against gold. Knowing the machinery helps you do well and ask good questions in onboarding.
- **New to you, probably:** agreement statistics. Here's how I'd approach it: learn percent agreement, Cohen's kappa and Krippendorff's alpha well enough to explain them, and know which to use when (below). The code in this repo reproduces the published worked examples, so you can check your understanding against it.

## How it's done

**Gold items**
- Write the gold answer *and* the rationale. Train reviewers with the rationale.
- Cover every anchor, plus the near-misses where reviewers go wrong.
- Rotate gold items. If reviewers learn which items are gold, those items stop measuring anything.
- Gold costs money. In the demo about a fifth of label time goes to gold. Programs trade that off against how quickly they need to catch problems.

**Which agreement metric**

| Metric | Use when | Watch out |
|---|---|---|
| Percent agreement | Explaining to non-specialists | Inflated when one label dominates |
| Cohen's kappa | Exactly two raters; weighted version for ordinal | Low when one class is rare, even if raters agree a lot |
| Fleiss' kappa | Many raters, same number per item | Needs complete overlap |
| Krippendorff's alpha | Any number of raters, missing labels, nominal/ordinal/interval | The usual default for real pipelines |

Krippendorff's own guidance is the usual reading: alpha ≥ 0.80 reliable, 0.667-0.80 for tentative conclusions only. It's a convention, not a law.

**Per-reviewer numbers** (`rlab hd analyze`, section 2):
- *within-1*: share of scores within one point of gold. *Exact*: share that match.
- *Bias*: average signed error. Positive is lenient, negative is harsh. A biased reviewer can look accurate on within-1 while consistently pushing scores one way.
- *Drift*: accuracy in the last few days against before.
- *Gate accuracy*: tracked separately. On a 0/1 scale everything is "within 1", so mixing gates into within-1 hides missed hacks.
- *Speed*: far faster than peers combined with low accuracy suggests rushing (or an LLM doing the work).

**Settling disagreements**
- Send items to adjudication on large spread or any gate failure.
- An adjudicator (a senior reviewer or the rubric owner) decides, writes the rationale, and may promote the item to gold.
- Count disagreements by criterion. If one criterion keeps causing them, its anchors are the problem, not the people.

**Retraining**
- Show the reviewer their gold misses alongside the worked examples for those anchors.
- Re-qualify them on a fresh gold set before they get full volume again.
- Re-review their labels from the drift window, or down-weight them.

## What the simulation shows

`rlab hd demo` plants eight reviewers with known traits: lenient, harsh, drifting, rushing, novice and three steady ones. Run it, then compare the calibration table with `PROFILES` in `rlab/humandata/simulate.py`. The planted problems get flagged. Also note how little weighted consensus improves accuracy: once labels exist, reweighting them recovers little. The real win is catching reviewers early.

## Try it

- Labs 8 and 9 in [LABS.md](../LABS.md).
- Playbook: [templates/calibration_playbook.md](../templates/calibration_playbook.md).

## Interview questions

1. **"Why not just use percent agreement?"** If 90% of items are "fine", two raters who always say "fine" agree 90% of the time without looking. Chance-corrected metrics remove that.
2. **"A reviewer has 95% within-1 accuracy. Are they good?"** Maybe not. Check bias: they might always score one point high. Check gate accuracy separately too.
3. **"How would you catch a reviewer using an LLM?"** Time per item well below peers, unusually uniform rationales, agreement with an LLM judge that's higher than with humans, and gold items built to trip common LLM mistakes. No single signal is proof. Look at their work before acting.
