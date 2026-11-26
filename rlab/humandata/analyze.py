"""One report for a program lead: quality, calibration, consensus, throughput, cost, backlog."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from statistics import median

from .agreement import krippendorff_alpha
from .calibration import assess
from .consensus import consensus
from .pool import Pool


def _pct(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def analyze(pool: Pool, hourly_rate: float = 40.0) -> tuple[str, dict]:
    rubric = pool.rubric
    items = pool.items()
    gold = pool.gold()
    reviewers = pool.reviewers()
    pods = {r["id"]: r.get("pod", "default") for r in reviewers}
    labels = pool.labels()
    assignments = pool.assignments()
    regular_labels = [l for l in labels if l["item_id"] not in gold]

    gate_ids = {c.id for c in rubric.criteria if c.gate}
    cal = assess(labels, gold, reviewers, gate_ids=gate_ids)
    # weight = inverse mean absolute error on gold; unknown reviewers get a middling weight
    weights = {rid: 1.0 / (0.25 + c["mae"]) if "mae" in c else 1.0 for rid, c in cal.items()}
    cons_plain = consensus(regular_labels, rubric)
    cons_w = consensus(regular_labels, rubric, weights=weights)
    adjud = {i: c for i, c in cons_w.items() if c["needs_adjudication"]}

    md = [f"# Program report: {rubric.title}", "",
          f"Pool `{pool.root.name}`: {len(items)} items ({len(gold)} gold), {len(reviewers)} reviewers, "
          f"{len(labels)} labels, rate ${hourly_rate:.0f}/hour.", ""]

    # --- quality: agreement
    md += ["## 1. Agreement on regular items (Krippendorff's alpha)", "",
           "| criterion | all | " + " | ".join(sorted(set(pods.values()))) + " |",
           "|---|---|" + "---|" * len(set(pods.values()))]
    alphas = {}
    for c in rubric.criteria:
        level = c.level
        units = defaultdict(list)
        for l in regular_labels:
            units[l["item_id"]].append(int(l["scores"][c.id]))
        row = [krippendorff_alpha(units, level)]
        for pod in sorted(set(pods.values())):
            pu = defaultdict(list)
            for l in regular_labels:
                if pods.get(l["reviewer_id"]) == pod:
                    pu[l["item_id"]].append(int(l["scores"][c.id]))
            row.append(krippendorff_alpha(pu, level))
        alphas[c.id] = row[0]
        md.append(f"| {c.id}{' (gate)' if c.gate else ''}{' [nominal]' if c.level == 'nominal' else ''} | " + " | ".join("n/a" if a != a else f"{a:.2f}" for a in row) + " |")
    md += ["", "Reading guide: >= 0.80 reliable; 0.67-0.80 tentative; below that, fix the rubric or retrain.", ""]

    # --- calibration
    md += ["## 2. Calibration against gold", "",
           "Ordinal criteria only for exact / within-1 / bias / drift; gate criteria are scored separately.", "",
           "| reviewer | pod | status | gold scores | exact | within-1 | bias | drift | gate acc | median s | why |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    order = {"retrain": 0, "watch": 1, "insufficient data": 2, "ok": 3}
    for rid, c in sorted(cal.items(), key=lambda kv: (order.get(kv[1]["status"], 9), kv[0])):
        md.append(f"| {rid} | {pods.get(rid)} | **{c['status']}** | {c.get('n_gold_scores', 0)} | "
                  f"{_pct(c.get('exact'))} | {_pct(c.get('within1'))} | {c.get('bias', 0):+.2f} | "
                  f"{c.get('drift', 0):+.0%} | {_pct(c.get('gate_acc'))} | {c.get('median_seconds', 0):.0f} | "
                  f"{'; '.join(c['reasons'])} |")
    md.append("")

    # --- consensus
    reasons = Counter(w.split(":")[0] for c in adjud.values() for w in c["why"])
    md += ["## 3. Consensus and adjudication", "",
           f"- Items with consensus: {len(cons_w)}",
           f"- Sent to adjudication: {len(adjud)} ({_pct(len(adjud) / max(1, len(cons_w)))})",
           "- Top reasons: " + (", ".join(f"{k} x{v}" for k, v in reasons.most_common(5)) or "none"), ""]
    truth_path = pool.root / "_truth.json"
    if truth_path.exists():
        truth = json.loads(truth_path.read_text())

        def acc(cons):
            hits = tot = 0
            for iid, c in cons.items():
                for cid, v in c["scores"].items():
                    tot += 1
                    hits += abs(v - truth[iid][cid]) <= 0
            return hits / max(1, tot)
        flagged = {rid for rid, c in cal.items() if c["status"] == "retrain"}
        cons_x = consensus([l for l in regular_labels if l["reviewer_id"] not in flagged], rubric)
        adj_x = sum(c["needs_adjudication"] for c in cons_x.values()) / max(1, len(cons_x))
        planted = {r["id"]: r["_sim"]["behaviour"] for r in reviewers if r.get("_sim", {}).get("behaviour")}
        md += ["Simulation only (ground truth is known):", "",
               f"- Consensus exact-match vs. truth: plain median {_pct(acc(cons_plain))}; "
               f"calibration-weighted {_pct(acc(cons_w))}; dropping 'retrain' reviewers {_pct(acc(cons_x))} "
               f"(adjudication rate would be {_pct(adj_x)}).",
               "- Planted reviewers: " + ", ".join(f"{k} ({v}) -> {cal.get(k, {}).get('status')}" for k, v in planted.items()),
               ""]
    if adjud:
        md += ["First items in the adjudication queue:", ""]
        for iid, c in list(adjud.items())[:10]:
            md.append(f"- `{iid}`: {'; '.join(c['why'])}")
        md.append("")

    # --- throughput, cost, backlog
    md += ["## 4. Throughput and cost", "",
           "| pod | reviewers | labels | hours | labels/hour | median s/label | cost | cost per finished item |",
           "|---|---|---|---|---|---|---|---|"]
    finished = max(1, len(cons_w) - len(adjud))
    for pod in sorted(set(pods.values())) + ["ALL"]:
        ls = [l for l in labels if pod == "ALL" or pods.get(l["reviewer_id"]) == pod]
        if not ls:
            continue
        secs = [float(l.get("seconds_spent", 0)) for l in ls]
        hours = sum(secs) / 3600
        cost = hours * hourly_rate
        n_rev = len({l["reviewer_id"] for l in ls})
        per_item = f"${cost / finished:.2f}" if pod == "ALL" else ""
        md.append(f"| {pod} | {n_rev} | {len(ls)} | {hours:.1f} | {len(ls) / max(hours, 1e-9):.1f} | "
                  f"{median(secs):.0f} | ${cost:,.0f} | {per_item} |")
    gold_share = sum(1 for l in labels if l["item_id"] in gold) / max(1, len(labels))
    done = {(l["item_id"], l["reviewer_id"]) for l in labels}
    pending = [a for a in assignments if (a["item_id"], a["reviewer_id"]) not in done]
    md += ["", f"- Share of labeling time spent on gold (the cost of measuring quality): {_pct(gold_share)}",
           f"- Backlog: {len(pending)} assignments not yet labeled", ""]

    summary = {"alpha": alphas, "calibration": {k: v["status"] for k, v in cal.items()},
               "adjudication_rate": len(adjud) / max(1, len(cons_w)), "pending": len(pending)}
    return "\n".join(md), summary
