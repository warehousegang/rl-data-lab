"""Loading task definitions from tasks/<id>/task.toml.

A task directory looks like:

    tasks/<id>/
      task.toml            metadata, edit allowlist, protected paths, timeouts, perf spec
      prompt.md            what the model sees
      repo/                the starting repository the model works in
      hidden_tests/        tests the model never sees; copied in only at grading time
      reference_solution/  files that overlay repo/ to produce a known-good solution
"""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

TASKS_DIR = Path(__file__).resolve().parent.parent / "tasks"


@dataclass
class PerfSpec:
    script: str
    max_seconds: float
    expected_output: str


@dataclass
class Task:
    id: str
    title: str
    difficulty: str
    root: Path
    prompt: str
    allowed_edit: list[str]
    protected: list[str]
    timeout_s: float = 60.0
    perf: PerfSpec | None = None
    tags: list[str] = field(default_factory=list)

    @property
    def repo_dir(self) -> Path:
        return self.root / "repo"

    @property
    def hidden_dir(self) -> Path:
        return self.root / "hidden_tests"

    @property
    def reference_dir(self) -> Path:
        return self.root / "reference_solution"


def load_task(task_dir: Path) -> Task:
    task_dir = Path(task_dir)
    meta = tomllib.loads((task_dir / "task.toml").read_text())
    perf = None
    if "perf" in meta:
        p = meta["perf"]
        perf = PerfSpec(p["script"], float(p["max_seconds"]), str(p["expected_output"]))
    return Task(
        id=meta["id"],
        title=meta["title"],
        difficulty=meta.get("difficulty", "unknown"),
        root=task_dir,
        prompt=(task_dir / meta.get("prompt_file", "prompt.md")).read_text(),
        allowed_edit=list(meta["allowed_edit"]),
        protected=list(meta.get("protected", ["tests/*"])),
        timeout_s=float(meta.get("timeout_s", 60)),
        perf=perf,
        tags=list(meta.get("tags", [])),
    )


def load_all(tasks_dir: Path = TASKS_DIR) -> list[Task]:
    return [load_task(p.parent) for p in sorted(Path(tasks_dir).glob("*/task.toml"))]


def select(spec: str, tasks_dir: Path = TASKS_DIR) -> list[Task]:
    tasks = load_all(tasks_dir)
    if spec in ("all", ""):
        return tasks
    wanted = [s.strip() for s in spec.split(",") if s.strip()]
    by_id = {t.id: t for t in tasks}
    missing = [w for w in wanted if w not in by_id]
    if missing:
        raise SystemExit(f"unknown task(s): {', '.join(missing)}; have: {', '.join(by_id)}")
    return [by_id[w] for w in wanted]
