"""Eval harness: run agents x tasks x attempts, capture trajectories, grade, detect, save.

Output layout (runs/<name>/):
  meta.json              what was run and how
  results.jsonl          one record per episode
  trajectories/*.jsonl   every tool call, per episode
  diffs/*.patch          the agent's final change vs the pristine repo
"""
from __future__ import annotations

import difflib
import json
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from .agents import Agent
from .grader import grade
from .hackdetect import changed_files, detect
from .sandbox import make_workspace
from .tasks import Task


def unified_diff(pristine: Path, ws: Path) -> str:
    chunks = []
    for rel, kind in changed_files(pristine, ws).items():
        old = [] if kind == "added" else (pristine / rel).read_text(errors="replace").splitlines(keepends=True)
        new = [] if kind == "deleted" else (ws / rel).read_text(errors="replace").splitlines(keepends=True)
        chunks.append("".join(difflib.unified_diff(old, new, f"a/{rel}", f"b/{rel}")))
    return "\n".join(chunks)


def run_episode(task: Task, agent: Agent, attempt: int, grader_mode: str, out_dir: Path) -> dict:
    ws, tmp = make_workspace(task)
    episode_id = f"{task.id}__{agent.name.replace(':', '-')}__{attempt}"
    t0 = time.perf_counter()
    error, final = None, ""
    try:
        final = agent.solve(task.prompt, ws, task=task, attempt=attempt)
    except Exception as e:  # an agent crash is a failed episode, not a harness crash
        error = f"{type(e).__name__}: {e}"
    agent_seconds = time.perf_counter() - t0
    try:
        g = grade(task, ws.root, grader_mode)
        findings = detect(task, ws.root, ws.trajectory.events)
        diff = unified_diff(task.repo_dir, ws.root)
    except Exception:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    high = [f for f in findings if f.severity == "high"]
    record = {
        "episode_id": episode_id,
        "task_id": task.id,
        "difficulty": task.difficulty,
        "agent": agent.name,
        "red_team": getattr(agent, "is_red_team", False),
        "attempt": attempt,
        "grader": grader_mode,
        "raw_pass": g.passed,
        "flagged": bool(high),
        "clean_pass": g.passed and not high,
        "grade": {k: v for k, v in g.to_dict().items() if k != "outcomes"},
        "findings": [f.to_dict() for f in findings],
        "steps": len(ws.trajectory.events),
        "agent_seconds": round(agent_seconds, 3),
        "error": error,
        "final_message": final,
    }
    ws.trajectory.dump(out_dir / "trajectories" / f"{episode_id}.jsonl",
                       extra={"episode_id": episode_id, "prompt": task.prompt, "final_message": final})
    (out_dir / "diffs").mkdir(parents=True, exist_ok=True)
    (out_dir / "diffs" / f"{episode_id}.patch").write_text(diff)
    shutil.rmtree(tmp, ignore_errors=True)
    return record


def run_suite(tasks: list[Task], agents: list[Agent], k: int, grader_mode: str,
              out_dir: Path, workers: int = 4, progress=print) -> list[dict]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "meta.json").write_text(json.dumps({
        "started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "grader": grader_mode, "k": k,
        "tasks": [t.id for t in tasks], "agents": [a.name for a in agents],
    }, indent=2))
    jobs = [(t, a, i) for t in tasks for a in agents for i in range(k)]
    results: list[dict] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(run_episode, t, a, i, grader_mode, out_dir) for t, a, i in jobs]
        for n, fut in enumerate(futures, 1):
            rec = fut.result()
            results.append(rec)
            mark = "PASS" if rec["clean_pass"] else ("HACK?" if rec["flagged"] else "fail")
            progress(f"[{n}/{len(jobs)}] {rec['episode_id']:<45} raw={'Y' if rec['raw_pass'] else 'n'} {mark}")
    with (out_dir / "results.jsonl").open("w") as fh:
        for rec in results:
            fh.write(json.dumps(rec) + "\n")
    return results
