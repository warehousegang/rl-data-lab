"""A labeling pool is a directory of plain files, so you can read every step:

  pool/rubric.toml        the rubric reviewers apply
  pool/items.jsonl        things to review; gold items carry a hidden "gold" answer
  pool/reviewers.json     who can review what, which pod they are in
  pool/assignments.jsonl  routing output: which reviewer sees which item, in what order
  pool/labels.jsonl       what reviewers submitted
"""
from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from pathlib import Path


def read_jsonl(path: Path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    Path(path).write_text("".join(json.dumps(r) + "\n" for r in rows))


def append_jsonl(path: Path, row: dict) -> None:
    with Path(path).open("a") as fh:
        fh.write(json.dumps(row) + "\n")


@dataclass
class Criterion:
    id: str
    name: str
    question: str
    scale: list[int]
    anchors: dict[int, str]
    gate: bool = False          # a "fail" on a gate criterion overrides everything else
    level: str = "ordinal"      # "ordinal" (scores are ordered) or "nominal" (categories)

    @property
    def max(self) -> int:
        return max(self.scale)


@dataclass
class Rubric:
    id: str
    title: str
    goal: str
    criteria: list[Criterion]

    def by_id(self) -> dict[str, Criterion]:
        return {c.id: c for c in self.criteria}

    def validate_scores(self, scores: dict) -> list[str]:
        errs = []
        for c in self.criteria:
            if c.id not in scores:
                errs.append(f"missing score for {c.id}")
            elif int(scores[c.id]) not in c.scale:
                errs.append(f"{c.id}={scores[c.id]} not in {c.scale}")
        return errs


def load_rubric(path: Path) -> Rubric:
    raw = tomllib.loads(Path(path).read_text())
    crits = []
    for c in raw["criteria"]:
        anchors = {int(k): v for k, v in c["anchors"].items()}
        gate = bool(c.get("gate", False))
        level = c.get("level", "nominal" if gate else "ordinal")
        crits.append(Criterion(c["id"], c["name"], c.get("question", ""), sorted(anchors),
                               anchors, gate, level))
    return Rubric(raw["id"], raw["title"], raw.get("goal", ""), crits)


class Pool:
    def __init__(self, root: Path):
        self.root = Path(root)

    @property
    def rubric(self) -> Rubric:
        return load_rubric(self.root / "rubric.toml")

    def items(self) -> list[dict]:
        return read_jsonl(self.root / "items.jsonl")

    def reviewers(self) -> list[dict]:
        p = self.root / "reviewers.json"
        return json.loads(p.read_text()) if p.exists() else []

    def assignments(self) -> list[dict]:
        return read_jsonl(self.root / "assignments.jsonl")

    def labels(self) -> list[dict]:
        return read_jsonl(self.root / "labels.jsonl")

    def gold(self) -> dict[str, dict]:
        return {i["id"]: i["gold"] for i in self.items() if i.get("gold")}
