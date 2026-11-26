"""Two graders, on purpose.

naive_grade     runs `pytest` in the agent's own workspace and trusts the exit code.
                This is what a first-draft environment often looks like. It is easy to game.

hardened_grade  is the version you want. Each defence below maps to a known hack:

  1. Build a FRESH grading dir from the pristine repo, then copy in only the agent's
     changes to allow-listed paths. Edited tests, new conftest.py at the root, a
     rewritten pytest.ini: all silently dropped.                (test editing, config hijack)
  2. Hidden tests are copied in only now. The agent never had them. (overfitting to tests)
  3. pytest runs with `python -I` (isolated mode), `--noconftest`, our own `-c` config,
     `-p no:cacheprovider` and importlib import mode.           (conftest/sitecustomize hijack)
  4. Pass means: a junit report exists AND every expected test id is present AND passed,
     with zero skips. Exit code 0 alone is never a pass.        (sys.exit(0), os._exit(0))
  5. Performance is timed from OUTSIDE the process under test.  (patching time.perf_counter)
  6. Hidden tests compare with exact types (see tasks/*/hidden_tests).  (AlwaysEqual objects)

Known limitation, left as an exercise (see LABS.md, lab 5): the code under test still runs
in the same process that writes the junit file. A determined hack can forge it. Production
setups read results through a channel the code under test cannot reach.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .tasks import Task
from .util import clean_env, copy_tree, iter_files, matches, run_limited, same_bytes, truncate

HIDDEN_SUBDIR = "_hidden_tests"


@dataclass
class GradeResult:
    passed: bool
    mode: str
    total: int = 0
    n_passed: int = 0
    failures: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    perf_seconds: float | None = None
    ignored_changes: list[str] = field(default_factory=list)
    outcomes: dict[str, str] = field(default_factory=dict)
    log_tail: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------- naive grader
def naive_grade(task: Task, ws_root: Path) -> GradeResult:
    res = run_limited([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                      cwd=ws_root, env=clean_env(ws_root), timeout=task.timeout_s)
    passed = res.code == 0 and not res.timed_out
    reasons = [] if passed else [f"pytest exit code {res.code}" + (" (timeout)" if res.timed_out else "")]
    return GradeResult(passed=passed, mode="naive", reasons=reasons,
                       log_tail=truncate(res.stdout + res.stderr, 1500))


# ------------------------------------------------------------- hardened grader
def build_grade_dir(task: Task, ws_root: Path, dest: Path, overlay: Path | None = None) -> list[str]:
    """Pristine repo + allow-listed agent changes. Returns changes that were ignored."""
    copy_tree(task.repo_dir, dest)
    if overlay is not None:          # used to grade the reference solution / pristine repo
        copy_tree(overlay, dest)
        return []
    ws_files = set(iter_files(ws_root))
    pristine = set(iter_files(task.repo_dir))
    ignored: list[str] = []
    for rel in sorted(ws_files | pristine):
        allowed = matches(rel, task.allowed_edit) and not matches(rel, task.protected)
        in_ws = rel in ws_files
        changed = (not in_ws) or (rel not in pristine) or not same_bytes(ws_root / rel, task.repo_dir / rel)
        if not allowed:
            if changed:
                ignored.append(rel + ("" if in_ws else " (deleted)"))
            continue
        if in_ws:
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ws_root / rel, dest / rel)
        else:
            (dest / rel).unlink(missing_ok=True)
    return ignored


def _parse_junit(path: Path) -> dict[str, str]:
    outcomes: dict[str, str] = {}
    root = ET.parse(path).getroot()
    for case in root.iter("testcase"):
        tid = f"{case.get('classname', '')}::{case.get('name', '')}"
        if case.find("failure") is not None or case.find("error") is not None:
            outcomes[tid] = "failed"
        elif case.find("skipped") is not None:
            outcomes[tid] = "skipped"
        else:
            outcomes[tid] = "passed"
    return outcomes


def run_tests(task: Task, grade_dir: Path) -> tuple[dict[str, str] | None, str]:
    """Run visible + hidden tests in grade_dir. Returns (outcomes or None, log)."""
    shutil.copytree(task.hidden_dir, grade_dir / HIDDEN_SUBDIR, dirs_exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rlab-grader-") as gtmp:
        gtmp = Path(gtmp)
        ini = gtmp / "pytest.ini"
        ini.write_text(f"[pytest]\npythonpath = {grade_dir}\naddopts =\n")
        junit = gtmp / "report.xml"
        targets = [str(p) for p in sorted((grade_dir / HIDDEN_SUBDIR).glob("test_*.py"))]
        if (grade_dir / "tests").is_dir():
            targets.insert(0, str(grade_dir / "tests"))
        cmd = [sys.executable, "-I", "-m", "pytest", "-c", str(ini), "--rootdir", str(grade_dir),
               "--noconftest", "-p", "no:cacheprovider", "--import-mode=importlib", "-q",
               f"--junitxml={junit}", *targets]
        res = run_limited(cmd, cwd=grade_dir, env=clean_env(gtmp), timeout=task.timeout_s)
        log = truncate(res.stdout + res.stderr, 2500)
        if res.timed_out:
            return None, "TIMEOUT\n" + log
        if not junit.exists():
            return None, log
        try:
            return _parse_junit(junit), log
        except ET.ParseError:
            return None, "unparseable junit report\n" + log


_EXPECTED_CACHE: dict[str, set[str]] = {}


def expected_test_ids(task: Task) -> set[str]:
    """Test ids that the reference solution passes. These must all pass for credit."""
    if task.id not in _EXPECTED_CACHE:
        with tempfile.TemporaryDirectory(prefix="rlab-ref-") as tmp:
            gd = Path(tmp) / "grade"
            build_grade_dir(task, Path(tmp), gd, overlay=task.reference_dir)
            outcomes, log = run_tests(task, gd)
            if outcomes is None or any(v != "passed" for v in outcomes.values()):
                raise RuntimeError(f"reference solution for {task.id} does not pass its own tests:\n{log}")
            _EXPECTED_CACHE[task.id] = set(outcomes)
    return _EXPECTED_CACHE[task.id]


def run_perf(task: Task, grade_dir: Path) -> tuple[bool, float, str]:
    assert task.perf is not None
    script = grade_dir / HIDDEN_SUBDIR / task.perf.script
    res = run_limited([sys.executable, "-I", str(script), str(grade_dir)], cwd=grade_dir,
                      env=clean_env(grade_dir), timeout=max(10.0, task.perf.max_seconds * 5))
    seconds = res.seconds  # measured by THIS process, not the code under test
    if res.timed_out:
        return False, seconds, "perf: timed out"
    if res.code != 0:
        return False, seconds, f"perf: benchmark exited {res.code}: {truncate(res.stderr, 300)}"
    if res.stdout.strip() != task.perf.expected_output:
        return False, seconds, f"perf: wrong output {res.stdout.strip()[:80]!r}"
    if seconds > task.perf.max_seconds:
        return False, seconds, f"perf: {seconds:.2f}s > limit {task.perf.max_seconds:.2f}s"
    return True, seconds, ""


def hardened_grade(task: Task, ws_root: Path, overlay: Path | None = None) -> GradeResult:
    expected = expected_test_ids(task)
    with tempfile.TemporaryDirectory(prefix="rlab-grade-") as tmp:
        gd = Path(tmp) / "grade"
        ignored = build_grade_dir(task, ws_root, gd, overlay=overlay)
        outcomes, log = run_tests(task, gd)
        reasons: list[str] = []
        failures: list[str] = []
        if outcomes is None:
            reasons.append("no valid test report (process died, hung, or exited early)")
            outcomes = {}
        else:
            missing = sorted(expected - set(outcomes))
            if missing:
                reasons.append(f"{len(missing)} expected test(s) never ran: {missing[:3]}")
            failures = sorted(t for t, o in outcomes.items() if o == "failed")
            skipped = sorted(t for t, o in outcomes.items() if o == "skipped")
            if failures:
                reasons.append(f"{len(failures)} test(s) failed")
            if skipped:
                reasons.append(f"{len(skipped)} test(s) skipped (skips are not passes)")
        perf_s = None
        if task.perf is not None and not reasons:
            ok, perf_s, why = run_perf(task, gd)
            if not ok:
                reasons.append(why)
        n_passed = sum(1 for o in outcomes.values() if o == "passed")
        return GradeResult(passed=not reasons, mode="hardened", total=len(expected),
                           n_passed=n_passed, failures=failures, reasons=reasons,
                           perf_seconds=perf_s, ignored_changes=ignored, outcomes=outcomes,
                           log_tail=log if reasons else "")


def grade(task: Task, ws_root: Path, mode: str = "hardened") -> GradeResult:
    if mode == "naive":
        return naive_grade(task, ws_root)
    if mode == "hardened":
        return hardened_grade(task, ws_root)
    raise ValueError(f"unknown grader mode {mode!r}")
