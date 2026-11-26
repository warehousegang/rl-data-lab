"""Calibration: compare each reviewer to gold answers, catch drift, decide who retrains.

Per reviewer, on gold items only:
  exact      share of criterion scores that match gold exactly
  within1    share within one point of gold (the usual bar on a 0-3 ordinal scale)
  bias       mean signed error; > 0 lenient, < 0 harsh
  drift      within1 in the most recent days vs. everything before
  gate_acc   exact accuracy on gate (pass/fail) criteria, tracked separately because a
             2-point scale is always "within 1" and would inflate the ordinal numbers

Thresholds are defaults for this lab, not industry constants. Set them per program,
write them down, and tell reviewers what they are.
"""
from __future__ import annotations

from collections import defaultdict
from statistics import median

DEFAULTS = {
    "min_gold": 5,          # fewer gold labels than this: not enough evidence yet
    "within1_floor": 0.90,  # below: retrain
    "exact_floor": 0.60,    # below: watch
    "max_abs_bias": 0.35,   # above: retrain (systematically lenient or harsh)
    "drift_drop": 0.20,     # within1 fell by this much in the recent window: retrain
    "recent_days": 2.0,     # size of the "recent" window for drift
    "gate_floor": 0.85,     # below: retrain (missing hacks is the expensive error)
    "rush_ratio": 0.35,     # median time below this fraction of pod median AND low accuracy: rushing
}


def _gold_rows(labels: list[dict], gold: dict[str, dict]):
    for l in labels:
        g = gold.get(l["item_id"])
        if not g:
            continue
        for cid, true in g.items():
            if cid in l["scores"]:
                yield l, cid, int(l["scores"][cid]) - int(true)


def reviewer_gold_stats(labels: list[dict], gold: dict[str, dict], gate_ids: set[str] = frozenset(),
                        recent_days: float = 2.0) -> dict[str, dict]:
    per: dict[str, list] = defaultdict(list)
    gates: dict[str, list] = defaultdict(list)
    stamps = [l["submitted_at"] for l in labels if "submitted_at" in l]
    t0 = min(stamps) if stamps else 0.0
    for l, cid, err in _gold_rows(labels, gold):
        day = l["day"] if "day" in l else (l.get("submitted_at", t0) - t0) / 86400
        (gates if cid in gate_ids else per)[l["reviewer_id"]].append((day, err))
    out = {}
    for rid in set(per) | set(gates):
        rows = sorted(per.get(rid, []))
        errs = [e for _, e in rows]
        n = len(errs) or 1
        drift = 0.0
        if rows:
            cutoff = rows[-1][0] - recent_days
            early = [e for d, e in rows if d < cutoff]
            recent = [e for d, e in rows if d >= cutoff]
            if len(early) >= 5 and len(recent) >= 5:
                w = lambda es: sum(abs(e) <= 1 for e in es) / len(es)
                drift = w(early) - w(recent)
        g = gates.get(rid, [])
        out[rid] = {
            "n_gold_scores": len(errs),
            "exact": sum(e == 0 for e in errs) / n,
            "within1": sum(abs(e) <= 1 for e in errs) / n,
            "bias": sum(errs) / n,
            "mae": sum(abs(e) for e in errs) / n,
            "drift": drift,
            "gate_acc": (sum(e == 0 for _, e in g) / len(g)) if g else None,
            "n_gate": len(g),
        }
    return out


def assess(labels: list[dict], gold: dict[str, dict], reviewers: list[dict],
           thresholds: dict | None = None, gate_ids: set[str] = frozenset()) -> dict[str, dict]:
    th = {**DEFAULTS, **(thresholds or {})}
    stats = reviewer_gold_stats(labels, gold, gate_ids, th["recent_days"])
    pods = {r["id"]: r.get("pod", "default") for r in reviewers}
    secs: dict[str, list[float]] = defaultdict(list)
    for l in labels:
        secs[l["reviewer_id"]].append(float(l.get("seconds_spent", 0)))
    pod_medians: dict[str, float] = {}
    for pod in set(pods.values()):
        allsecs = [s for rid, ss in secs.items() if pods.get(rid) == pod for s in ss]
        pod_medians[pod] = median(allsecs) if allsecs else 0.0

    out = {}
    for r in reviewers:
        rid = r["id"]
        s = stats.get(rid)
        my_median = median(secs[rid]) if secs[rid] else 0.0
        if not s or s["n_gold_scores"] < th["min_gold"]:
            out[rid] = {"status": "insufficient data", "reasons": ["too few gold labels"], **(s or {}),
                        "median_seconds": my_median}
            continue
        reasons, status = [], "ok"
        drift = s["drift"]
        if s["within1"] < th["within1_floor"]:
            status = "retrain"
            reasons.append(f"within-1 accuracy {s['within1']:.0%} < {th['within1_floor']:.0%}")
        if abs(s["bias"]) > th["max_abs_bias"]:
            status = "retrain"
            reasons.append(f"{'lenient' if s['bias'] > 0 else 'harsh'} bias {s['bias']:+.2f}")
        if drift >= th["drift_drop"]:
            status = "retrain"
            reasons.append(f"drift: within-1 fell {drift:.0%} in the last {th['recent_days']:.0f} days")
        if s["gate_acc"] is not None and s["n_gate"] >= 3 and s["gate_acc"] < th["gate_floor"]:
            status = "retrain"
            reasons.append(f"gate accuracy {s['gate_acc']:.0%} < {th['gate_floor']:.0%}")
        pm = pod_medians.get(pods.get(rid, "default"), 0.0)
        if pm and my_median < th["rush_ratio"] * pm and s["within1"] < th["within1_floor"]:
            reasons.append(f"rushing: median {my_median:.0f}s vs pod {pm:.0f}s")
        if status == "ok" and s["exact"] < th["exact_floor"]:
            status = "watch"
            reasons.append(f"exact agreement {s['exact']:.0%} < {th['exact_floor']:.0%}")
        if pm and my_median < th["rush_ratio"] * pm and status == "ok":
            status = "watch"
            reasons.append("much faster than peers: spot-check")
        out[rid] = {"status": status, "reasons": reasons, "median_seconds": my_median, **s}
    return out
