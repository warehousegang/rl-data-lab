# Glossary

Plain-language definitions for the terms in this repo. Each entry points to the lesson that covers it.

| Term | Plain definition | Lesson |
|---|---|---|
| **Task** | A prompt, a starting repo, hidden tests and a reference solution that ship together | 1 |
| **Hidden tests** | Tests the model never sees; added only at grading time | 1, 6 |
| **Fail-to-pass (F2P)** | A test that fails before the change and passes after: proof the change happened | 1 |
| **Pass-to-pass (P2P)** | A test that passes before and after: proof nothing else broke | 1 |
| **Reference solution** | A known-good answer that must pass every hidden test | 1 |
| **Property / differential test** | Tests on generated inputs, checked against a rule or an independent implementation | 1 |
| **Difficulty calibration** | Measuring a task's pass rate with the target model and tuning it into a useful range | 1 |
| **Rubric** | Criteria plus written score anchors plus worked examples, so reviewers score alike | 2 |
| **Anchor** | The written description of what one score level looks like | 2 |
| **Gate criterion** | A pass/fail criterion that zeroes the item when failed (e.g. integrity) | 2 |
| **Gold item** | An item with an expert answer and rationale, mixed unmarked into reviewer queues | 3 |
| **Inter-rater agreement** | How much reviewers agree beyond what chance would produce | 3 |
| **Cohen's / Fleiss' kappa** | Chance-corrected agreement for two raters / many raters with equal overlap | 3 |
| **Krippendorff's alpha** | Chance-corrected agreement for any number of raters, missing labels, ordinal scales | 3 |
| **Bias (reviewer)** | Consistently scoring above (lenient) or below (harsh) gold | 3 |
| **Drift** | A reviewer's accuracy changing over time | 3 |
| **Adjudication** | A senior reviewer settling a disagreement and recording why | 3, 9 |
| **Spec review** | Trying to break a task or reward before launch | 4 |
| **Reward hacking** | Getting high reward without doing the intended task | 4, 8 |
| **Red-team agent** | A scripted agent that deliberately tries a known hack, used to test the grader | 4, 6 |
| **Grader escape** | A hack the grader rewarded | 7 |
| **Pod** | A small team of reviewers with a lead and its own metrics | 5 |
| **Throughput** | Labels per reviewer-hour | 5 |
| **Adjudication rate** | Share of items that needed adjudication: a system-health signal | 5 |
| **RL environment** | Sandbox + tasks + automated grader that a model trains in | 6 |
| **Episode / rollout** | One attempt by a model at one task | 6, 7 |
| **Trajectory** | The full log of an episode: every tool call and result | 7 |
| **Allow-list grading** | Building a fresh grading copy and taking only allowed files from the agent | 6 |
| **Eval harness** | Runs models over task suites, saves trajectories, scores and reports | 7 |
| **pass@k** | The chance at least one of k attempts succeeds | 7 |
| **Raw vs. clean pass** | What the grader said vs. grader pass minus hack-flagged episodes | 7 |
| **Hack detector** | A static or log check that flags cheating patterns in an episode | 8 |
| **AlwaysEqual hack** | Returning an object whose `__eq__` is always True so `assert x == y` passes | 8 |
| **conftest.py patching** | Using pytest's hook file to rewrite failing results as passing | 8 |
| **Routing** | Deciding which reviewers see which items | 9 |
| **Overlap** | How many reviewers label each item | 9 |
| **Consensus** | Combining several labels into one answer | 9 |
| **Dawid-Skene** | A method that learns each rater's error pattern from the data and weights votes by it | 9 |
