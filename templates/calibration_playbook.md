# Calibration playbook

## Before launch
1. Rubric owner writes **gold**: 15-30 items covering every anchor and the known near-misses, each with a written rationale.
2. **Qualification**: every reviewer scores a qualification set (separate from production gold). Bar: within-1 ≥ 90% and |bias| ≤ 0.35 on ordinal criteria, gate accuracy ≥ 90%. *(This repo's defaults; set yours per program.)*
3. **Pilot**: 20-30 items, 3 reviewers each. Compute alpha per criterion. Any criterion below about 0.67: rewrite its anchors and re-pilot.

## Every day
- Gold mixed into every queue at the set rate (default 15-20%).
- Adjudicator clears the queue (items with large spread or any gate failure).

## Every week
| Signal | Threshold (default) | Action |
|---|---|---|
| within-1 on gold | < 90% | Retrain on the anchors they missed; re-qualify |
| bias | > +0.35 or < -0.35 | Show them their gold misses side by side; re-qualify |
| drift | within-1 down ≥ 20 pts in last 2 days | Pause volume, retrain, **re-review labels from the drift window** |
| gate accuracy | < 85% | Retrain immediately; re-review all their gate calls |
| speed | < 35% of pod median time and low accuracy | Spot-check 10 items; talk to the reviewer before concluding anything |
| exact on gold | < 60% (with within-1 OK) | Watch; include in next calibration session |

## Calibration session (30 min, per pod)
1. Show the 3-5 items with the most disagreement this week (anonymous).
2. Everyone re-scores silently, then compares.
3. The lead reads the relevant anchor and worked example.
4. If the anchor itself is the problem, the rubric owner updates the rubric (new version) and worked examples.

## Settling a disagreement
1. Adjudicator reads all labels and rationales, then the item.
2. Decides, writes a rationale that cites the anchor.
3. If the case is new: promote to gold, add as a worked example.
4. If the rubric was ambiguous: log it for the next rubric version.

## Retraining a reviewer
- Private, specific, evidence-based: "these 6 gold items, here's the anchor, here's your score."
- Re-qualify on fresh gold before full volume.
- Re-review or down-weight their labels from the affected period.
- Two failed re-qualifications: move to a different task type or off the program.
