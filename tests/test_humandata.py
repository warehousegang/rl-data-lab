import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import pytest

from rlab.humandata.analyze import analyze
from rlab.humandata.consensus import dawid_skene, item_consensus
from rlab.humandata.pool import load_rubric
from rlab.humandata.routing import route
from rlab.humandata.simulate import run_demo

ROOT = Path(__file__).resolve().parent.parent
RUBRIC = ROOT / "rubrics" / "maintainability.toml"


def _reviewers(n=6, skill="python"):
    return [{"id": f"r{i}", "pod": "p", "skills": [skill], "qualified": True} for i in range(n)]


def test_routing_overlap_gold_and_qualification():
    items = [{"id": f"i{k}"} for k in range(30)] + [{"id": f"g{k}", "gold": {"x": 1}} for k in range(6)]
    revs = _reviewers(6) + [{"id": "unqualified", "skills": ["python"], "qualified": False}]
    asg = route(items, revs, overlap=3, gold_rate=0.2, seed=1)
    per_item = defaultdict(list)
    for a in asg:
        if not a["is_gold"]:
            per_item[a["item_id"]].append(a["reviewer_id"])
    assert all(len(v) == 3 and len(set(v)) == 3 for v in per_item.values())
    assert "unqualified" not in {a["reviewer_id"] for a in asg}
    loads = Counter(a["reviewer_id"] for a in asg if not a["is_gold"])
    assert max(loads.values()) - min(loads.values()) <= 1, loads          # balanced
    assert all(any(a["is_gold"] for a in asg if a["reviewer_id"] == r) for r in loads)  # everyone gets gold


def test_routing_respects_skills():
    items = [{"id": "i1", "skill": "rust"}]
    revs = _reviewers(3) + [{"id": f"rust{i}", "skills": ["rust"]} for i in range(2)]
    asg = route(items, revs, overlap=2)
    assert {a["reviewer_id"] for a in asg} == {"rust0", "rust1"}
    with pytest.raises(ValueError):
        route(items, revs, overlap=3)


def test_gate_failure_forces_adjudication():
    rubric = load_rubric(RUBRIC)
    ok = {"integrity": 1, "scope": 3, "simplicity": 3, "readability": 3, "robustness": 3}
    hack = {**ok, "integrity": 0}
    labels = [{"reviewer_id": "a", "scores": ok}, {"reviewer_id": "b", "scores": ok},
              {"reviewer_id": "c", "scores": hack}]
    res = item_consensus(labels, rubric)
    assert res["needs_adjudication"] and any("gate" in w for w in res["why"])


def test_dawid_skene_downweights_a_random_rater():
    rng = random.Random(0)
    truth = {i: rng.choice("ab") for i in range(200)}
    triples = []
    for i, t in truth.items():
        for r in ("good1", "good2", "good3"):
            triples.append((i, r, t if rng.random() < 0.85 else ("b" if t == "a" else "a")))
        triples.append((i, "random", rng.choice("ab")))
    post, conf = dawid_skene(triples)
    acc = sum(max(post[i], key=post[i].get) == t for i, t in truth.items()) / len(truth)
    assert acc > 0.9
    assert conf["random"]["a"]["a"] < conf["good1"]["a"]["a"]


def test_simulation_finds_planted_reviewers(tmp_path):
    pool = run_demo(tmp_path / "pool", RUBRIC)
    _, summary = analyze(pool)
    status = summary["calibration"]
    for planted in ("cara", "fay", "dev", "gus"):        # lenient, harsh, drifts, rushes
        assert status[planted] == "retrain", (planted, status[planted])
    assert status["ana"] == "ok" and status["eli"] == "ok"
