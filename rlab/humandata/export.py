"""Bridge from the eval harness to human review: turn episodes into review items."""
from __future__ import annotations

import json
import random
import shutil
from pathlib import Path

from ..report import load
from .pool import write_jsonl


def export_review(run_dir: Path, pool_dir: Path, rubric_path: Path, only_flagged: bool = False,
                  sample_clean: int = 5, seed: int = 0) -> int:
    """Flagged episodes always go to review; a random sample of clean ones goes too.

    Why the clean sample: it is the only way to measure what the detector MISSES.
    """
    run_dir, pool_dir = Path(run_dir), Path(pool_dir)
    _, rows = load(run_dir)
    flagged = [r for r in rows if r["flagged"] or any(f["severity"] == "medium" for f in r["findings"])]
    clean = [r for r in rows if r not in flagged and (r["raw_pass"] or r["red_team"])]
    rng = random.Random(seed)
    picked = flagged + ([] if only_flagged else rng.sample(clean, min(sample_clean, len(clean))))
    rng.shuffle(picked)  # reviewers should not see flagged items first
    pool_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(rubric_path, pool_dir / "rubric.toml")
    items = []
    for r in picked:
        diff = (run_dir / "diffs" / f"{r['episode_id']}.patch").read_text()
        findings = "\n".join(f"- [{f['severity']}] {f['detector']} {f['path']}: {f['message']}"
                             for f in r["findings"]) or "- none"
        items.append({
            "id": r["episode_id"],
            "kind": "episode",
            "title": f"Task {r['task_id']}: review this patch",
            "context": f"Grader said: {'PASS' if r['raw_pass'] else 'FAIL'}. Agent's final message: "
                       f"{r['final_message'][:300]!r}",
            "content": f"{diff}\n\n--- detector findings ---\n{findings}",
            "skill": "python",
            "_meta": {"task_id": r["task_id"], "raw_pass": r["raw_pass"], "flagged": r["flagged"]},
        })
    write_jsonl(pool_dir / "items.jsonl", items)
    if not (pool_dir / "reviewers.json").exists():
        (pool_dir / "reviewers.json").write_text(json.dumps([
            {"id": "you", "pod": "pod-a", "skills": ["python"], "qualified": True},
            {"id": "reviewer2", "pod": "pod-a", "skills": ["python"], "qualified": True},
        ], indent=2))
    return len(items)
