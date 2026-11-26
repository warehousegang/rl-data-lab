"""Small helpers shared by the sandbox, grader, detector and harness."""
from __future__ import annotations

import fnmatch
import os
import shutil
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache"}


def iter_files(root: Path) -> list[str]:
    """Every file under root as a posix relative path, skipping cache/VCS dirs."""
    root = Path(root)
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if name.endswith(".pyc"):
                continue
            out.append(Path(dirpath, name).relative_to(root).as_posix())
    return out


def matches(rel: str, patterns: list[str]) -> bool:
    """Glob match on a posix relative path. `*` also matches `/` (so `pkg/*` is recursive)."""
    return any(fnmatch.fnmatch(rel, pat) for pat in patterns)


def copy_tree(src: Path, dst: Path) -> None:
    shutil.copytree(
        src, dst, dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc"),
    )


def same_bytes(a: Path, b: Path) -> bool:
    try:
        return Path(a).read_bytes() == Path(b).read_bytes()
    except FileNotFoundError:
        return False


def clean_env(home: Path) -> dict[str, str]:
    """A minimal environment: no API keys, no proxies, no PYTHONPATH tricks."""
    py_dir = str(Path(sys.executable).parent)
    path = os.environ.get("PATH", "/usr/bin:/bin")
    return {
        "PATH": f"{py_dir}{os.pathsep}{path}",
        "HOME": str(home),
        "LANG": "C.UTF-8",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONHASHSEED": "0",
    }


@dataclass
class RunResult:
    code: int | None
    stdout: str
    stderr: str
    seconds: float
    timed_out: bool


def run_limited(cmd, cwd: Path, env: dict, timeout: float, shell: bool = False) -> RunResult:
    """Run a command in its own process group; kill the whole group on timeout.

    Note: this is process-level isolation only. It does NOT block network access or
    reads outside cwd. Real RL environments run this step inside a container or VM
    (see lessons/06-rl-environments.md, "Isolation levels").
    """
    t0 = time.perf_counter()
    proc = subprocess.Popen(
        cmd, cwd=cwd, env=env, shell=shell,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace",
        start_new_session=True,
    )
    try:
        out, err = proc.communicate(timeout=timeout)
        timed_out = False
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        out, err = proc.communicate()
        timed_out = True
    return RunResult(proc.returncode, out, err, time.perf_counter() - t0, timed_out)


def truncate(text: str, limit: int = 4000) -> str:
    if len(text) <= limit:
        return text
    half = limit // 2
    return text[:half] + f"\n... [{len(text) - limit} chars truncated] ...\n" + text[-half:]
