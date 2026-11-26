# 5. Program lead

> **In one sentence:** running a team of human reviewers so the data that comes out is good enough, fast enough, and cheap enough. You do that by organising people into pods, measuring quality and throughput every week, and fixing the system before you blame individuals.

## What it is

A program lead owns the pipeline from "researcher needs 5,000 graded trajectories" to "delivered, with quality numbers they trust". The work covers:

- **Pods:** small groups (say 5-10 reviewers) with a lead, a shared skill area, and their own metrics.
- **Quality metrics:** gold accuracy, agreement, adjudication rate, rework rate.
- **Throughput and cost:** labels per hour, turnaround, backlog, cost per finished item.
- **People:** qualification, retraining, feedback, removal.
- **The researcher relationship:** turning their goal into a rubric, and reporting honestly when quality is below what they need.

## Why it matters

Human data is expensive and slow, and bad data is worse than none because people trust it. Epoch AI (Jan 2026) reports per-task prices commonly in the $200-$2,000 range for RL tasks, and quarterly contracts in the six to seven figures. At those prices, a 5% quality problem is a budget problem.

## Say it in 20 seconds

> "I run reviewers in small pods, each with a lead, and I watch four numbers every week: gold accuracy, agreement, adjudication rate and cost per finished item. When quality dips I check the rubric and the queue before I look at people, because most problems are system problems. When it really is a person, they get specific feedback on their gold misses and re-qualify before getting full volume."

## How it connects to your work

- You've run a ten-person company as CTO, so hiring, feedback and operating rhythms are familiar. What's new is running quality as a measured, statistical process.
- **New to you, probably:** pod-level metrics and throughput-versus-quality trade-offs. Here's how I'd approach it: run `rlab hd demo`, read the report as if it were Monday morning, and write the three decisions you'd make (lab 10).

## The weekly numbers

Definitions are in [templates/program_metrics.md](../templates/program_metrics.md), and `rlab hd analyze` computes them.

| Metric | Healthy looks like | When it's bad, look at |
|---|---|---|
| Gold within-1 / exact | Stable, ≥ program target | Rubric change, new reviewers, drift |
| Krippendorff's alpha per criterion | ≥ 0.8 on key criteria | That criterion's anchors |
| Adjudication rate | Low and falling | Rubric clarity, reviewer mix |
| Rework rate (labels redone) | Low | Training, rushed work |
| Labels/hour and median time/label | Stable within each pod | Very fast + inaccurate = rushing |
| Cost per finished item | Within budget | Overlap level, gold rate, adjudication |
| Backlog and oldest item age | Within SLA | Capacity, routing rules |

## The levers you control

- **Overlap** (labels per item): more overlap gives better consensus and agreement numbers but costs proportionally more. Many programs use high overlap at launch and on a sample afterwards.
- **Gold rate:** more gold means faster drift detection and less time on real work.
- **Routing rules:** skills, qualification tiers, load caps.
- **Rubric versions:** clearer anchors cut adjudication.
- **People:** qualification bars, retraining, pod assignment.

## Running the pods

- One lead per pod, who reviews adjudications and runs a short weekly calibration session on recent disagreements.
- Pods share one rubric and one gold set, so their numbers are comparable.
- Watch for pod-level differences: in the demo, pod-b has lower readability agreement than pod-a. That's a training or rubric-interpretation gap in one pod, not a company-wide problem.
- Make the metrics visible to reviewers. People calibrate faster when they see their own gold results.

Established vs. opinion: gold seeding, overlap sampling and adjudication are standard. Pod size, targets and SLAs vary by vendor and program.

## Try it

- Lab 10 in [LABS.md](../LABS.md): write a weekly report from the simulated program.
- Template: [templates/weekly_program_report.md](../templates/weekly_program_report.md).

## Interview questions

1. **"Quality dropped this week. What do you do?"** Find where it dropped first: which criterion, which pod, which reviewers, since when. Check what changed: rubric, task mix, new hires, tooling. Then fix the system (anchors, routing, training) and re-review the affected labels.
2. **"A researcher wants twice the throughput at the same budget."** Options: lower overlap on easy items, use an LLM pre-score so humans only review uncertain items, tune the gold rate, cut adjudication by improving the rubric. State the quality risk of each in numbers.
