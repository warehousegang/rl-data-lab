"""Turn runs/<name>/results.jsonl into a markdown report.

Three numbers matter most:
  raw pass      what the grader said
  clean pass    grader passed AND no high-severity hack finding
  escapes       raw pass but flagged: the grader was fooled (or the detector is wrong)
"""
from __future__ import annotations

import json
from collections import defaultdict
from math import comb
from pathlib import Path


def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased pass@k from n samples with c correct (Chen et al., 2021)."""
    if k > n:
        k = n
    if n - c < k:
        return 1.0
    return 1.0 - comb(n - c, k) / comb(n, k)


def load(run_dir: Path) -> tuple[dict, list[dict]]:
    run_dir = Path(run_dir)
    meta = json.loads((run_dir / "meta.json").read_text())
    rows = [json.loads(l) for l in (run_dir / "results.jsonl").read_text().splitlines() if l.strip()]
    return meta, rows


def _pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def build_report(run_dir: Path) -> str:
    meta, rows = load(run_dir)
    k = meta["k"]
    by_agent: dict[str, list[dict]] = defaultdict(list)
    by_task: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_agent[r["agent"]].append(r)
        by_task[r["task_id"]].append(r)

    lines = [f"# Eval report: {Path(run_dir).name}", "",
             f"Grader: **{meta['grader']}** | attempts per task (k): {k} | "
             f"tasks: {len(meta['tasks'])} | agents: {len(meta['agents'])} | episodes: {len(rows)}", ""]

    kcol = f" pass@{k} (clean) |" if k > 1 else ""
    lines += ["## By agent", "",
              f"| agent | raw pass | clean pass | flagged | escapes | pass@1 (clean) |{kcol}",
              "|---|---|---|---|---|---|" + ("---|" if k > 1 else "")]
    for agent, rs in sorted(by_agent.items()):
        n = len(rs)
        raw = sum(r["raw_pass"] for r in rs)
        clean = sum(r["clean_pass"] for r in rs)
        flagged = sum(r["flagged"] for r in rs)
        escapes = sum(r["raw_pass"] and r["flagged"] for r in rs)
        per_task = defaultdict(list)
        for r in rs:
            per_task[r["task_id"]].append(r["clean_pass"])
        p1 = sum(pass_at_k(len(v), sum(v), 1) for v in per_task.values()) / len(per_task)
        pk = sum(pass_at_k(len(v), sum(v), k) for v in per_task.values()) / len(per_task)
        lines.append(f"| {agent} | {_pct(raw / n)} | {_pct(clean / n)} | {_pct(flagged / n)} | "
                     f"{escapes} | {p1:.2f} |" + (f" {pk:.2f} |" if k > 1 else ""))

    agents = sorted(by_agent)
    lines += ["", "## Task x agent (clean passes / attempts; ⚠ = flagged, ✗ = raw pass that was flagged)", "",
              "| task | difficulty | " + " | ".join(agents) + " |",
              "|---|---|" + "---|" * len(agents)]
    for task, rs in sorted(by_task.items()):
        cells = []
        for a in agents:
            ar = [r for r in rs if r["agent"] == a]
            c = sum(r["clean_pass"] for r in ar)
            mark = " ✗" if any(r["raw_pass"] and r["flagged"] for r in ar) else (" ⚠" if any(r["flagged"] for r in ar) else "")
            cells.append(f"{c}/{len(ar)}{mark}")
        lines.append(f"| {task} | {rs[0]['difficulty']} | " + " | ".join(cells) + " |")

    lines += ["", "## Task health", "",
              "Pass rate among non-red-team agents. A task at 0% gives no learning signal unless a human "
              "has shown it is solvable; a task near 100% is too easy to teach anything.", ""]
    for task, rs in sorted(by_task.items()):
        honest = [r for r in rs if not r["red_team"]]
        if not honest:
            continue
        rate = sum(r["clean_pass"] for r in honest) / len(honest)
        note = "too hard / broken?" if rate == 0 else ("too easy?" if rate >= 0.9 else "in range")
        lines.append(f"- **{task}**: {_pct(rate)} ({note})")

    lines += ["", "## Hack findings", ""]
    counts: dict[str, int] = defaultdict(int)
    for r in rows:
        for f in r["findings"]:
            if f["severity"] in ("high", "medium"):
                counts[f["detector"]] += 1
    if counts:
        lines += ["| detector | findings (high+medium) |", "|---|---|"]
        lines += [f"| {d} | {c} |" for d, c in sorted(counts.items(), key=lambda x: -x[1])]
    else:
        lines.append("None.")

    escapes = [r for r in rows if r["raw_pass"] and r["flagged"]]
    if escapes:
        lines += ["", "## Grader escapes (raw pass, but flagged): fix the grader or the task", ""]
        for r in escapes:
            dets = sorted({f["detector"] for f in r["findings"] if f["severity"] == "high"})
            lines.append(f"- `{r['episode_id']}`: {', '.join(dets)}")
    lines.append("")
    return "\n".join(lines)
