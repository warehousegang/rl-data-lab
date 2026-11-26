# Program metrics: definitions

All computed by `rlab hd analyze` unless noted. Report each **overall and per pod**.

| Metric | Definition | Notes |
|---|---|---|
| Labels | submitted labels in the period | includes gold |
| Reviewer-hours | sum of `seconds_spent` / 3600 | capped per item at 3h |
| Throughput | labels / reviewer-hour | compare within a task type only |
| Median time per label | median `seconds_spent` | rushing signal when far below pod median |
| Gold within-1 | share of ordinal gold scores within 1 point of the gold answer | headline quality number |
| Gold exact | share of ordinal gold scores equal to gold | stricter |
| Bias | mean(score - gold) on ordinal criteria | + lenient, - harsh |
| Gate accuracy | share of gate (pass/fail) gold calls that match gold | tracked separately |
| Agreement (alpha) | Krippendorff's alpha on regular items, per criterion | ordinal level for scales, nominal for categories |
| Adjudication rate | items sent to adjudication / items with consensus | system health signal |
| Rework rate | labels redone after retraining / labels | *(not computed here; track in your tool)* |
| Gold share | gold labels / all labels | cost of measuring quality |
| Cost | reviewer-hours × hourly rate | |
| Cost per finished item | cost / items that reached consensus without adjudication | include adjudicator time in real programs |
| Backlog | assignments without a label | plus age of the oldest |
