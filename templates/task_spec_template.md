# Task spec: `<task_id>`

Copy this file to `tasks/<task_id>/SPEC.md` and fill it in **before** writing tests.

## 1. Identity
- **Title:**
- **Type:** bug fix / implement from spec / refactor / performance / other
- **Target difficulty:** expected pass rate for the target model: ___% (measure it later; see lesson 1)
- **Skills it exercises:**

## 2. Prompt (what the model sees)
Write it as numbered rules. Every rule must be testable.

1.
2.
3.

## 3. Rule → test map
| Rule | Hidden test(s) | F2P or P2P |
|---|---|---|
| 1 | | |
| 2 | | |

Every rule has a test. Every test has a rule. If a test has no rule, add the rule or delete the test.

## 4. Anti-gaming design
- [ ] Generated inputs (property / differential / oracle test): which one?
- [ ] Exact type checks before value comparisons
- [ ] Trap for the obvious wrong fix: what is it?
- [ ] Timing, if any, is done by the grader, not inside the tests
- [ ] Visible tests agree with the hidden tests and give no extra hints

## 5. Grading config (`task.toml`)
- `allowed_edit` =
- `protected` =
- `timeout_s` =
- perf? script / max_seconds / expected_output

## 6. Reference solution
- Written by: ______  Time it took: ______
- Blind solve by someone else from the prompt only? yes / no. Result:

## 7. Validation
- [ ] `rlab validate <task_id>`: all checks pass
- [ ] Ran target model k=8: pass rate ___%. Read the top 3 transcripts by hand.
- [ ] Spec review done by someone other than the author (templates/spec_review_checklist.md)
