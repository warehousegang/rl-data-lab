"""Consensus: turn several reviewers' labels into one answer, and know when you can't.

Ordinal rubric scores use a (reviewer-weighted) median; nominal ones a weighted majority vote. An item goes to adjudication when:
  - the spread (max - min) on any criterion is larger than `max_spread`, or
  - any reviewer scored a GATE criterion at its minimum (e.g. "integrity: this is a hack").
    One credible hack report outweighs two "looks fine": the costs are asymmetric.

Dawid-Skene is included for categorical labels: it learns each rater's confusion matrix
from the data itself (no gold needed) and weighs their votes accordingly.
"""
from __future__ import annotations

from collections import defaultdict

from .pool import Rubric


def weighted_median(values: list[float], weights: list[float]) -> float:
    pairs = sorted(zip(values, weights))
    total = sum(w for _, w in pairs)
    acc = 0.0
    for v, w in pairs:
        acc += w
        if acc >= total / 2:
            return v
    return pairs[-1][0]


def item_consensus(labels: list[dict], rubric: Rubric, weights: dict[str, float] | None = None,
                   max_spread: int = 1) -> dict:
    weights = weights or {}
    result = {"n_labels": len(labels), "scores": {}, "needs_adjudication": False, "why": []}
    for c in rubric.criteria:
        vals = [int(l["scores"][c.id]) for l in labels if c.id in l["scores"]]
        if not vals:
            continue
        ws = [weights.get(l["reviewer_id"], 1.0) for l in labels if c.id in l["scores"]]
        if c.level == "nominal":
            tally: dict[int, float] = defaultdict(float)
            for v, w in zip(vals, ws):
                tally[v] += w
            top = max(tally.values())
            winners = [v for v, t in tally.items() if t == top]
            result["scores"][c.id] = min(winners)
            if len(winners) > 1 or top <= sum(ws) / 2:
                result["needs_adjudication"] = True
                result["why"].append(f"{c.id}: no weighted majority ({sorted(vals)})")
        else:
            result["scores"][c.id] = weighted_median(vals, ws)
        spread = max(vals) - min(vals)
        if c.level != "nominal" and spread > max_spread:
            result["needs_adjudication"] = True
            result["why"].append(f"{c.id}: spread {spread} ({sorted(vals)})")
        if c.gate and min(vals) == min(c.scale) and max(vals) != min(vals):
            result["needs_adjudication"] = True
            result["why"].append(f"{c.id}: at least one reviewer failed the gate")
    if len(labels) < 2:
        result["needs_adjudication"] = True
        result["why"].append("fewer than 2 labels")
    return result


def consensus(labels: list[dict], rubric: Rubric, weights: dict[str, float] | None = None,
              exclude_items: set[str] | None = None, max_spread: int = 1) -> dict[str, dict]:
    by_item: dict[str, list[dict]] = defaultdict(list)
    for l in labels:
        if exclude_items and l["item_id"] in exclude_items:
            continue
        by_item[l["item_id"]].append(l)
    return {i: item_consensus(ls, rubric, weights, max_spread) for i, ls in by_item.items()}


def dawid_skene(triples: list[tuple], n_iter: int = 50, smoothing: float = 0.01):
    """triples: (item, rater, label). Returns (posteriors {item: {label: p}}, confusion {rater: {true: {obs: p}}})."""
    items = sorted({t[0] for t in triples})
    raters = sorted({t[1] for t in triples})
    classes = sorted({t[2] for t in triples})
    by_item: dict = defaultdict(list)
    for i, r, l in triples:
        by_item[i].append((r, l))
    # init with vote shares
    T = {}
    for i in items:
        counts = {c: smoothing for c in classes}
        for _, l in by_item[i]:
            counts[l] += 1
        z = sum(counts.values())
        T[i] = {c: v / z for c, v in counts.items()}
    conf = {}
    for _ in range(n_iter):
        # M-step: class priors and rater confusion matrices
        prior = {c: sum(T[i][c] for i in items) / len(items) for c in classes}
        conf = {r: {t: {o: smoothing for o in classes} for t in classes} for r in raters}
        for i in items:
            for r, l in by_item[i]:
                for t in classes:
                    conf[r][t][l] += T[i][t]
        for r in raters:
            for t in classes:
                z = sum(conf[r][t].values())
                for o in classes:
                    conf[r][t][o] /= z
        # E-step: item posteriors
        for i in items:
            scores = {}
            for t in classes:
                p = prior[t]
                for r, l in by_item[i]:
                    p *= conf[r][t][l]
                scores[t] = p
            z = sum(scores.values()) or 1.0
            T[i] = {t: s / z for t, s in scores.items()}
    return T, conf
