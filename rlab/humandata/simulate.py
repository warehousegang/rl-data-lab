"""Simulated reviewers, so you can run the whole human-data pipeline without humans.

Each simulated reviewer has a known personality. The point of the exercise: run routing,
labels, agreement, consensus and calibration, then check whether the tooling finds the
people you planted (the lenient one, the harsh one, the one who drifts mid-week, the
one who rushes). Ground truth is written to pool/_truth.json so you can score the tooling.
"""
from __future__ import annotations

import json
import math
import random
import shutil
from pathlib import Path

from .pool import Pool, load_rubric, write_jsonl
from .routing import route

PROFILES = [
    # id, pod, noise, bias, speed (x of normal time), special behaviour
    ("ana", "pod-a", 0.35, 0.0, 1.0, None),
    ("ben", "pod-a", 0.45, 0.1, 0.9, None),
    ("cara", "pod-a", 0.40, 0.9, 1.0, "lenient"),
    ("dev", "pod-a", 0.35, 0.0, 1.1, "drifts"),
    ("eli", "pod-b", 0.40, -0.1, 1.0, None),
    ("fay", "pod-b", 0.40, -0.9, 1.2, "harsh"),
    ("gus", "pod-b", 0.40, 0.0, 0.2, "rushes"),
    ("hana", "pod-b", 0.80, 0.0, 1.3, "novice"),
]
DAYS = 5.0


def _true_scores(rubric, rng) -> dict:
    out = {}
    for c in rubric.criteria:
        if c.gate:
            out[c.id] = 0 if rng.random() < 0.12 else max(c.scale)
        else:
            out[c.id] = rng.choice(c.scale)
    return out


def build_pool(out: Path, rubric_path: Path, n_items: int = 80, n_gold: int = 20, seed: int = 7) -> Pool:
    rng = random.Random(seed)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy(rubric_path, out / "rubric.toml")
    rubric = load_rubric(rubric_path)
    items, truth = [], {}
    for i in range(n_items + n_gold):
        iid = f"item-{i:03d}"
        t = _true_scores(rubric, rng)
        truth[iid] = t
        item = {"id": iid, "kind": "simulated", "title": f"Simulated agent patch #{i}",
                "context": "Simulated item: no real diff. Use `rlab export-review` for real ones.",
                "content": f"(simulated diff {i})"}
        if i >= n_items:
            item["gold"] = t
            item["gold_rationale"] = "Written and double-checked by the rubric owner."
        items.append(item)
    write_jsonl(out / "items.jsonl", items)
    reviewers = [{"id": rid, "pod": pod, "skills": ["python"], "qualified": True,
                  "_sim": {"noise": noise, "bias": bias, "speed": speed, "behaviour": beh}}
                 for rid, pod, noise, bias, speed, beh in PROFILES]
    (out / "reviewers.json").write_text(json.dumps(reviewers, indent=2))
    (out / "_truth.json").write_text(json.dumps(truth, indent=1))
    return Pool(out)


def simulate_labels(pool: Pool, seed: int = 11) -> None:
    rng = random.Random(seed)
    rubric = pool.rubric
    truth = json.loads((pool.root / "_truth.json").read_text())
    reviewers = {r["id"]: r for r in pool.reviewers()}
    assignments = pool.assignments()
    per_rev: dict[str, int] = {}
    for a in assignments:
        per_rev[a["reviewer_id"]] = per_rev.get(a["reviewer_id"], 0) + 1
    labels = []
    for a in sorted(assignments, key=lambda a: (a["reviewer_id"], a["order"])):
        sim = reviewers[a["reviewer_id"]]["_sim"]
        day = DAYS * a["order"] / max(1, per_rev[a["reviewer_id"]])
        noise, bias = sim["noise"], sim["bias"]
        if sim["behaviour"] == "drifts" and day >= 3.0:
            noise, bias = 1.8, 0.8
        scores = {}
        for c in rubric.criteria:
            t = truth[a["item_id"]][c.id]
            if sim["behaviour"] == "rushes" and rng.random() < 0.5:
                v = rng.choice(c.scale)
            elif c.gate:
                miss = min(0.5, 0.01 + 0.08 * noise)  # noisier reviewers misjudge more
                v = t if rng.random() > miss else (max(c.scale) - t)
            else:
                v = round(t + bias + rng.gauss(0, noise))
            scores[c.id] = int(min(max(v, min(c.scale)), max(c.scale)))
        seconds = 240 * sim["speed"] * math.exp(rng.gauss(0, 0.35))
        labels.append({"item_id": a["item_id"], "reviewer_id": a["reviewer_id"], "scores": scores,
                       "rationale": "(simulated)", "seconds_spent": round(seconds, 1),
                       "day": round(day, 3)})
    write_jsonl(pool.root / "labels.jsonl", labels)


def run_demo(out: Path, rubric_path: Path, overlap: int = 3, gold_rate: float = 0.2) -> Pool:
    pool = build_pool(out, rubric_path)
    assignments = route(pool.items(), pool.reviewers(), overlap=overlap, gold_rate=gold_rate)
    write_jsonl(pool.root / "assignments.jsonl", assignments)
    simulate_labels(pool)
    return pool
