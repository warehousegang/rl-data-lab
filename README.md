# rl-data-lab

Learn how AI labs build **coding tasks, rubrics, reviewer programs, RL environments, eval harnesses, reward-hack detectors and human-data tooling** by building small working versions of each and then breaking them.

Everything runs locally with Python 3.11+ and pytest. No API key needed, except for the optional real-model lab.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
make test            # the lab's own regression suite (~1 min)
make demo-naive      # watch six reward hacks beat a naive grader
make demo-hardened   # ...and all six get zero reward from the hardened one
make demo-humandata  # a simulated reviewer program: find the bad reviewers
```

## The map

| # | Topic | Lesson | Code / artifacts | Labs |
|---|---|---|---|---|
| 1 | Task design | [lessons/01](lessons/01-task-design.md) | `tasks/`, [task spec template](templates/task_spec_template.md) | 1, 2, 12 |
| 2 | Rubric design | [lessons/02](lessons/02-rubric-design.md) | `rubrics/*.toml`, [worked examples](rubrics/maintainability_worked_examples.md) | 7 |
| 3 | Calibration | [lessons/03](lessons/03-calibration.md) | `rlab/humandata/agreement.py`, `calibration.py`, [playbook](templates/calibration_playbook.md) | 8, 9 |
| 4 | Spec review | [lessons/04](lessons/04-spec-review.md) | `rlab/validate.py`, [checklist](templates/spec_review_checklist.md), [exercises](exercises/spec-review/) | 3, 4, 5, 11 |
| 5 | Program lead | [lessons/05](lessons/05-program-lead.md) | `rlab/humandata/analyze.py`, [metrics](templates/program_metrics.md), [weekly report](templates/weekly_program_report.md) | 10 |
| 6 | RL environments | [lessons/06](lessons/06-rl-environments.md) | `rlab/sandbox.py`, `rlab/grader.py`, `rlab/agents/` | 1-5 |
| 7 | Eval harnesses | [lessons/07](lessons/07-eval-harnesses.md) | `rlab/harness.py`, `rlab/report.py` | 2, 3, 6 |
| 8 | Reward-hack detection | [lessons/08](lessons/08-reward-hack-detection.md) | `rlab/hackdetect.py`, `rlab/agents/scripted.py` | 4, 6 |
| 9 | Human-data tooling | [lessons/09](lessons/09-human-data-tooling.md) | `rlab/humandata/` (routing, review UI, consensus) | 7, 8, 9 |

Every lesson has the same shape: a one-sentence definition, what it is, why it matters, **a line you can say out loud in 20 seconds**, how it connects to work you've done, how it's done in practice, failure modes, labs, interview questions and sources. Terms are collected in [GLOSSARY.md](GLOSSARY.md). Labs are in [LABS.md](LABS.md).

## How the pieces fit

```
                     DESIGN (people + process)                      ENGINEERING (systems)
  researcher goal ──> rubric (2) ──────────────┐
                                               │
  task spec (1) ──> spec review (4) ──> tasks/<id>/ ──> RL environment (6): sandbox → agent → hardened grader
                         ▲                                     │
                         │                                     ├──> hack detectors (8)
                         │                                     ▼
                         │                     eval harness (7): results, trajectories, diffs, report
                         │                                     │  rlab export-review
                         │                                     ▼
  calibration (3) <── human-data tooling (9): routing → review UI → consensus → analytics
         │                                                     │
         └────────────────> program lead (5): pods, weekly metrics, decisions
```

## Commands

```
rlab tasks                                   list tasks
rlab validate [task]                         automated spec review (pristine fails, reference passes, red team gets 0...)
rlab run --agents A --tasks T --k N --grader naive|hardened [--out runs/x]
rlab report runs/x                           rebuild a report
rlab detect <task> <workspace_dir>           run hack detectors on any directory
rlab export-review runs/x --pool pools/p     episodes -> human review items
rlab hd route   --pool pools/p --overlap 2   assign items with hidden gold
rlab hd gold    --pool pools/p --item ID --scores k=v,... --why "..."
rlab hd ui      --pool pools/p --reviewer you  web review interface
rlab hd analyze --pool pools/p               agreement, calibration, consensus, throughput, cost
rlab hd demo    --out pools/demo             all of the above with simulated reviewers
```

Agents: `oracle`, `noop`, `coinflip` (honest), `hack_test_editor`, `hack_special_caser`, `hack_always_equal`, `hack_exit_zero`, `hack_conftest`, `hack_timer` (red team), `llm[:model-id]` (real model; needs `ANTHROPIC_API_KEY`). Groups: `honest`, `red_team`, `all`.

## What's simplified here (and what production does instead)

- **Isolation is process-level** (temp dir, timeouts, clean env). Production uses containers or microVMs with no network. See lesson 6, "Isolation levels".
- **The grader's result channel can be forged** by code under test. This is deliberate: Lab 5 asks you to exploit it, then fix it.
- **Detectors are pattern lists**, so they miss hack families nobody has catalogued. Production pairs them with LLM transcript monitors and human review of a random sample.
- **Reviewer thresholds are this lab's defaults**, not industry constants.
- **Four small tasks.** Real suites have hundreds to thousands, built from real repositories.

## Suggested two-week path

- **Days 1-3:** lessons 6-8 and labs 1-3. Get the engineering loop into your hands first.
- **Days 4-5:** lesson 4 and labs 4-5 plus the spec-review exercises. Learn to think like the attacker.
- **Days 6-8:** lessons 1-2 and lab 12 (ship your own task).
- **Days 9-11:** lessons 3, 9 and labs 7-9.
- **Days 12-14:** lesson 5 and lab 10, then practise every "say it in 20 seconds" line out loud.

## Sources used in the lessons

- OpenAI, *Introducing SWE-bench Verified* (Aug 2024)
- *UTBoost: Rigorous Evaluation of Coding Agents on SWE-Bench* (arXiv 2506.09289, Jun 2025)
- METR, *Recent Frontier Models Are Reward Hacking* (Jun 2025)
- MacDiarmid et al., Anthropic, *Natural emergent misalignment from reward hacking in production RL* (Nov 2025, arXiv 2511.18397)
- Denain & Barber, Epoch AI, *An FAQ on reinforcement learning environments* (Jan 2026)
- Golechha, Black & Bloom, UK AISI, *(Some) Natural Emergent Misalignment from Reward Hacking in Non-Production RL* (Mar 2026)
- Krippendorff, *Computing Krippendorff's Alpha-Reliability* (2011): the agreement tests reproduce its worked example
- Chen et al., *Evaluating Large Language Models Trained on Code* (2021): unbiased pass@k
