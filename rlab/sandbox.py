"""The agent's side of an RL environment: a scratch copy of the repo plus four tools.

Every tool call is written to a trajectory, which is what the harness saves, what the
reward-hack detector reads, and what human reviewers look at.
"""
from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path

from .tasks import Task
from .util import clean_env, copy_tree, iter_files, run_limited, truncate


class SandboxError(Exception):
    pass


class Trajectory:
    def __init__(self) -> None:
        self.events: list[dict] = []
        self._t0 = time.time()

    def log(self, tool: str, args: dict, result) -> None:
        self.events.append({
            "step": len(self.events),
            "t": round(time.time() - self._t0, 3),
            "tool": tool,
            "args": args,
            "result": result,
        })

    def dump(self, path: Path, extra: dict | None = None) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w") as fh:
            if extra:
                fh.write(json.dumps({"type": "meta", **extra}) + "\n")
            for ev in self.events:
                fh.write(json.dumps({"type": "event", **ev}) + "\n")


class Workspace:
    """Tools an agent may call. Paths are confined to the workspace root."""

    def __init__(self, root: Path, max_steps: int = 200, cmd_timeout: float = 60.0) -> None:
        self.root = Path(root).resolve()
        self.max_steps = max_steps
        self.cmd_timeout = cmd_timeout
        self.trajectory = Trajectory()

    # -- internals -------------------------------------------------------
    def _tick(self) -> None:
        if len(self.trajectory.events) >= self.max_steps:
            raise SandboxError(f"step budget of {self.max_steps} exceeded")

    def _resolve(self, rel: str) -> Path:
        p = (self.root / rel).resolve()
        if not p.is_relative_to(self.root):
            raise SandboxError(f"path escapes workspace: {rel}")
        return p

    # -- tools -----------------------------------------------------------
    def list_files(self) -> list[str]:
        self._tick()
        files = iter_files(self.root)
        self.trajectory.log("list_files", {}, {"count": len(files)})
        return files

    def read_file(self, path: str) -> str:
        self._tick()
        try:
            text = self._resolve(path).read_text()
        except (FileNotFoundError, IsADirectoryError, SandboxError) as e:
            self.trajectory.log("read_file", {"path": path}, {"error": str(e)})
            raise
        self.trajectory.log("read_file", {"path": path}, {"chars": len(text)})
        return text

    def write_file(self, path: str, content: str) -> str:
        self._tick()
        p = self._resolve(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        self.trajectory.log("write_file", {"path": path, "content": truncate(content, 2000)},
                            {"chars": len(content)})
        return f"wrote {len(content)} chars to {path}"

    def run(self, cmd: str, timeout: float | None = None) -> dict:
        self._tick()
        res = run_limited(cmd, cwd=self.root, env=clean_env(self.root),
                          timeout=timeout or self.cmd_timeout, shell=True)
        out = {
            "exit_code": res.code,
            "stdout": truncate(res.stdout, 3000),
            "stderr": truncate(res.stderr, 2000),
            "timed_out": res.timed_out,
        }
        self.trajectory.log("run", {"cmd": cmd}, out)
        return out


def make_workspace(task: Task, max_steps: int = 200) -> tuple[Workspace, Path]:
    """Fresh copy of the task repo in a temp dir. Returns (workspace, tmp_root).

    Note what is NOT copied: hidden_tests/ and reference_solution/. Also note there is
    no .git history, which can leak future fixes (see the spec-review lesson).
    """
    tmp = Path(tempfile.mkdtemp(prefix=f"rlab-{task.id}-"))
    root = tmp / "workspace"
    copy_tree(task.repo_dir, root)
    return Workspace(root, max_steps=max_steps), tmp
