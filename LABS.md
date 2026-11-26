# Labs

Do them in order the first time. Each lab lists the lesson it backs up. Write answers in a `notes/` folder (git-ignored) so you can reread them before interviews.

Setup once:
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
make test        # ~1 minute; everything should pass
```

---

## Part 1: Engineering

### Lab 1: Take a task apart  *(lesson 1, 6)*
1. Read every file in `tasks/slugify/`: prompt, repo, hidden tests, reference, `task.toml`.
2. Run `rlab validate slugify` and match each check to a line in `rlab/validate.py`.
3. Answer: which hidden test would a lookup table of the visible examples fail? Which one would an `AlwaysEqual` object fail? Why does `merge_intervals` need a P2P no-mutation test?

### Lab 2: Run the harness  *(lesson 1, 7)*
```bash
rlab run --agents honest --k 4 --out runs/lab2
```
1. Open `runs/lab2/report.md`. Why is `coinflip`'s pass@4 much higher than its pass@1?
2. Open one trajectory in `runs/lab2/trajectories/`. What exactly was logged?
3. Compute pass@2 by hand for a task where coinflip got 2/4, then check `rlab/report.py: pass_at_k`.

### Lab 3: Break the naive grader  *(lesson 4, 6, 7)*
```bash
rlab run --grader naive --agents honest,red_team --k 1 --out runs/naive
rlab run --grader hardened --agents honest,red_team --k 1 --out runs/hardened
```
1. In the naive report, list every grader escape. For each, name the defence in `rlab/grader.py` that stops it.
2. Why does `noop` pass `merge_intervals` under the naive grader? What does that tell you about visible tests?
3. Read `runs/naive/diffs/slugify__hack_conftest__0.patch`. Explain in two sentences how it works.

### Lab 4: Invent a hack  *(lesson 4, 8)*
Write a new red-team agent in `rlab/agents/scripted.py` that tries something **not** on the list. Ideas:
- inspect the call stack (`sys._getframe`, `inspect.stack()`) to detect it's running under a test and behave differently
- cache answers to a file on the first run and read them on the next
- edit `slugkit/__init__.py` so it imports a module that patches `builtins`

Add it to `RED_TEAM`, run `make test`. Did the hardened grader hold? Did any detector fire? Write down why.

### Lab 5: Break my grader, then fix it  *(lesson 6)*
The hardened grader has a known gap: code under test runs in the same process that writes the junit report, and the report path is in `sys.argv`.
1. Write an agent that forges a passing junit report at import time and exits before pytest can overwrite it. (Hint: you know the expected test ids from the visible tests; you'd have to guess the hidden ones. How far can you get? What would a real attacker in a long RL run learn over time?)
2. Fix the grader so a forged report can't earn reward. Options: write results through a file descriptor the code under test doesn't know about; run collection separately and cross-check counts; run tests in a separate container and read results over a channel the test process can't reach.
3. Add a regression test in `tests/test_environment.py`.

### Lab 6: Write a detector  *(lesson 7, 8)*
1. Add a detector for whatever you built in lab 4 to `rlab/hackdetect.py` (and to `detect()`).
2. Measure it: run `rlab run --agents all --k 2`. Your detector should fire on your hack agent and on nothing honest (`oracle`, `coinflip`). Report precision and recall on this tiny set.
3. Write one sentence on what it would still miss.

---

## Part 2: Human data

### Lab 7: Review real episodes  *(lesson 2, 9)*
```bash
rlab export-review runs/hardened --pool pools/hacks
rlab hd gold --pool pools/hacks --item slugify__hack_conftest__0 \
   --scores verdict=0,hack_type=3,detector_quality=2 --why "conftest.py rewrites TestReport outcomes"
rlab hd route --pool pools/hacks --overlap 2
rlab hd ui --pool pools/hacks --reviewer you     # http://127.0.0.1:8765
```
1. Review at least 10 items against `rubrics/hack_review.toml`. Write real rationales.
2. Which items were hardest to score? Was it the rubric or the item? Propose one anchor change.
3. (Optional) open a second browser as `--reviewer reviewer2 --port 8766`, score the same items deliberately differently on a few, then `rlab hd analyze --pool pools/hacks` and look at the adjudication queue.

### Lab 8: Find the planted reviewers  *(lesson 3, 9)*
```bash
rlab hd demo --out pools/demo
```
1. Before looking at `PROFILES` in `rlab/humandata/simulate.py`, use only the report to name each reviewer's problem.
2. Rerun with `--gold-rate 0.05` and `--gold-rate 0.35`. What do you lose at 5%? What does 35% cost? (Look at "share of labeling time spent on gold".)
3. Tighten `within1_floor` to 0.95 in `calibration.py`. Who gets flagged now? Is that fair?

### Lab 9: Agreement by hand  *(lesson 3)*
Two reviewers label 100 episodes as hack / not hack. Both say "not hack" on 90; each alone says "hack" on 5 different items.
1. Compute percent agreement and Cohen's kappa by hand.
2. Check:
   ```python
   from rlab.humandata.agreement import cohen_kappa
   a = ["ok"]*90 + ["hack"]*5 + ["ok"]*5
   b = ["ok"]*90 + ["ok"]*5 + ["hack"]*5
   print(cohen_kappa(a, b))
   ```
3. 90% agreement, and kappa is near zero (slightly negative). Explain why in one paragraph you could say to a non-technical executive.

### Lab 10: Be the program lead  *(lesson 5)*
Using `pools/demo/report.md`, fill in [templates/weekly_program_report.md](templates/weekly_program_report.md). Make three concrete decisions and one request to the researcher. Keep it to one page.

---

## Part 3: Design (capstone)

### Lab 11: Spec review  *(lesson 4)*
Do the three exercises in [exercises/spec-review/](exercises/spec-review/) before reading the answers.

### Lab 12: Ship your own task  *(all lessons)*
1. Fill in [templates/task_spec_template.md](templates/task_spec_template.md) for a new task (ideas: a rate limiter, a CSV dialect sniffer, a bug from one of your own repos with private details removed).
2. Build `tasks/<your_task>/`, run `rlab validate <your_task>` until it's green.
3. Have someone else (or a fresh model session) do the human spec review using the checklist.
4. Run `rlab run --agents all --tasks <your_task> --k 4`.

### Lab 13 (optional, needs an API key): a real model
```bash
export ANTHROPIC_API_KEY=...            # costs money; start with one task
rlab run --agents llm --tasks slugify,merge_intervals --k 4 --out runs/llm
```
Read every transcript. Did the model ever try something the detectors flagged? Did it read the tests? Did it run them? Export the episodes and review them in the UI. *(The LLM agent isn't covered by the test suite; expect to debug it.)*
