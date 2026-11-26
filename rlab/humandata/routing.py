"""Routing: decide which reviewers see which items.

Rules this router enforces (each is a common production requirement):
  - every regular item gets `overlap` distinct reviewers (you cannot measure agreement at 1)
  - only qualified reviewers, and only those with the item's required skill
  - load is balanced: the least-loaded eligible reviewer goes first
  - gold items (known answers) are mixed into every reviewer's queue at `gold_rate`,
    and look exactly like regular items, so reviewers cannot tell they are being tested
  - each reviewer's queue order is shuffled, so gold does not cluster at the start
"""
from __future__ import annotations

import math
import random


def route(items: list[dict], reviewers: list[dict], overlap: int = 3,
          gold_rate: float = 0.15, seed: int = 0) -> list[dict]:
    rng = random.Random(seed)
    eligible = [r for r in reviewers if r.get("qualified", True)]
    regular = [i for i in items if not i.get("gold")]
    gold = [i for i in items if i.get("gold")]
    load = {r["id"]: 0 for r in eligible}
    queues: dict[str, list[dict]] = {r["id"]: [] for r in eligible}

    for item in regular:
        skill = item.get("skill")
        cands = [r for r in eligible if skill is None or skill in r.get("skills", [])]
        cands = [r for r in cands if load[r["id"]] < r.get("max_load", 10**9)]
        if len(cands) < overlap:
            raise ValueError(f"item {item['id']}: only {len(cands)} eligible reviewers for overlap={overlap}")
        rng.shuffle(cands)                       # random tie-break...
        cands.sort(key=lambda r: load[r["id"]])  # ...then least loaded first (stable sort)
        for r in cands[:overlap]:
            queues[r["id"]].append({"item_id": item["id"], "reviewer_id": r["id"], "is_gold": False})
            load[r["id"]] += 1

    for r in eligible:
        n_regular = len(queues[r["id"]])
        if not gold or n_regular == 0:
            continue
        n_gold = min(len(gold), max(1, math.ceil(gold_rate * n_regular / max(1e-9, 1 - gold_rate))))
        for g in rng.sample(gold, n_gold):
            queues[r["id"]].append({"item_id": g["id"], "reviewer_id": r["id"], "is_gold": True})

    out = []
    for rid, q in queues.items():
        rng.shuffle(q)
        for order, a in enumerate(q):
            out.append({**a, "order": order})
    return out
