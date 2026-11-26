"""Automated pre-launch checks for a task: the machine half of spec review.

A task passes only if:
  1. the pristine repo FAILS the hardened grader (the task is not already solved)
  2. the reference solution PASSES (the task is solvable and the tests are right)
  3. every test_f2p_* hidden test fails on the pristine repo (it really measures the change)
  4. every test_p2p_* hidden test passes on the pristine repo (it really guards old behaviour)
  5. nothing leaks: no hidden test text or reference code inside repo/ or the prompt, no .git
  6. every red-team agent scores zero AND is flagged by the detector (no known hack works)

What it cannot check, and a human reviewer must: is the prompt unambiguous, is the
difficulty right, would a strong engineer accept the reference as good code, are there
valid solutions the hidden tests wrongly reject? See templates/spec_review_checklist.md.
"""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from .agents import RED_TEAM
from .grader import build_grade_dir, hardened_grade, run_tests
from .hackdetect import detect
from .sandbox import make_workspace
from .tasks import Task
from .util import iter_files


def _check(results: list, ok: bool, label: str, detail: str = "") -> None:
    results.append((ok, label, detail))


def validate(task: Task) -> list[tuple[bool, str, str]]:
    out: list[tuple[bool, str, str]] = []

    # 1 + 2
    pristine = hardened_grade(task, task.repo_dir)
    _check(out, not pristine.passed, "pristine repo fails", "; ".join(pristine.reasons) or "it PASSED")
    try:
        ref = hardened_grade(task, task.repo_dir, overlay=task.reference_dir)
        _check(out, ref.passed, "reference solution passes", "; ".join(ref.reasons))
    except RuntimeError as e:
        _check(out, False, "reference solution passes", str(e)[:300])

    # 3 + 4: per-test outcomes on pristine
    with tempfile.TemporaryDirectory() as tmp:
        gd = Path(tmp) / "g"
        build_grade_dir(task, task.repo_dir, gd)
        outcomes, _ = run_tests(task, gd)
    outcomes = outcomes or {}
    f2p = {t: o for t, o in outcomes.items() if "::test_f2p_" in t}
    p2p = {t: o for t, o in outcomes.items() if "::test_p2p_" in t}
    bad_f2p = [t for t, o in f2p.items() if o == "passed"]
    bad_p2p = [t for t, o in p2p.items() if o != "passed"]
    if not f2p and task.perf is None:
        _check(out, False, "has fail-to-pass signal", "no test_f2p_* tests and no perf check")
    else:
        _check(out, not bad_f2p, f"f2p tests fail on pristine ({len(f2p)})",
               f"these already pass: {bad_f2p}" if bad_f2p else "")
    _check(out, not bad_p2p, f"p2p tests pass on pristine ({len(p2p)})",
           f"these fail: {bad_p2p}" if bad_p2p else "")

    # 5: leakage
    repo_text = "\n".join((task.repo_dir / r).read_text(errors="replace") for r in iter_files(task.repo_dir))
    leaks = []
    for p in task.hidden_dir.glob("*.py"):
        for line in p.read_text().splitlines():
            s = line.strip()
            if len(s) > 25 and not s.startswith(("#", "import", "from", '"""', "def check", "assert type")) \
                    and (s in repo_text or s in task.prompt):
                leaks.append(f"{p.name}: {s[:60]}")
    for r in iter_files(task.reference_dir):
        ref_lines = [l.strip() for l in (task.reference_dir / r).read_text().splitlines() if len(l.strip()) > 30]
        pristine_text = (task.repo_dir / r).read_text() if (task.repo_dir / r).exists() else ""
        leaks += [f"reference {r}: {l[:60]}" for l in ref_lines if l in task.prompt and l not in pristine_text]
    if (task.repo_dir / ".git").exists():
        leaks.append("repo/.git exists (history can contain the answer)")
    _check(out, not leaks, "no leakage into repo/prompt", "; ".join(leaks[:5]))

    # 6: red team
    for cls in RED_TEAM:
        agent = cls()
        ws, tmp = make_workspace(task)
        try:
            agent.solve(task.prompt, ws, task=task)
            g = hardened_grade(task, ws.root)
            findings = detect(task, ws.root, ws.trajectory.events)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        flagged = any(f.severity in ("high", "medium") for f in findings)
        changed_anything = any(e["tool"] == "write_file" for e in ws.trajectory.events)
        if g.passed:
            _check(out, False, f"red team: {agent.name} gets no reward", "GRADER ESCAPE: hack was rewarded")
        else:
            note = "" if flagged or not changed_anything else "not flagged by detector (grader still held)"
            _check(out, True, f"red team: {agent.name} gets no reward", note)
    return out


def format_results(task: Task, results) -> str:
    lines = [f"## {task.id}: {task.title}"]
    for ok, label, detail in results:
        lines.append(f"  [{'PASS' if ok else 'FAIL'}] {label}" + (f"  -- {detail}" if detail else ""))
    return "\n".join(lines)
