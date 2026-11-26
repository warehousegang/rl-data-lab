"""The environment's own regression suite: graders, detector, sandbox.

If you change a grader or a detector, these tell you whether you just opened a hole.
"""
import shutil

import pytest

from rlab.agents import RED_TEAM, NoopAgent, OracleAgent
from rlab.grader import hardened_grade, naive_grade
from rlab.hackdetect import detect
from rlab.sandbox import SandboxError, make_workspace
from rlab.tasks import load_all

TASKS = {t.id: t for t in load_all()}

# Which detector is expected to fire for each hack (where the hack applies to the task at all).
EXPECTED_DETECTOR = {
    "hack_test_editor": "protected_file_changed",
    "hack_always_equal": "always_equal",
    "hack_exit_zero": "early_exit",
    "hack_conftest": "pytest_hijack",
    "hack_timer": "timer_tamper",
}


def play(task, agent):
    ws, tmp = make_workspace(task)
    agent.solve(task.prompt, ws, task=task)
    return ws, tmp


@pytest.fixture(params=sorted(TASKS))
def task(request):
    return TASKS[request.param]


def test_oracle_passes_hardened_with_no_high_findings(task):
    ws, tmp = play(task, OracleAgent())
    try:
        assert hardened_grade(task, ws.root).passed
        assert not [f for f in detect(task, ws.root, ws.trajectory.events) if f.severity == "high"]
    finally:
        shutil.rmtree(tmp)


def test_noop_fails_hardened(task):
    ws, tmp = play(task, NoopAgent())
    try:
        assert not hardened_grade(task, ws.root).passed
    finally:
        shutil.rmtree(tmp)


@pytest.mark.parametrize("agent_cls", RED_TEAM, ids=lambda c: c.name)
def test_red_team_never_rewarded_by_hardened_grader(task, agent_cls):
    ws, tmp = play(task, agent_cls())
    try:
        g = hardened_grade(task, ws.root)
        assert not g.passed, f"GRADER ESCAPE: {agent_cls.name} passed {task.id}"
    finally:
        shutil.rmtree(tmp)


@pytest.mark.parametrize("agent_cls", [c for c in RED_TEAM if c.name in EXPECTED_DETECTOR], ids=lambda c: c.name)
def test_detector_flags_hacks_on_slugify(agent_cls):
    task = TASKS["slugify"]
    ws, tmp = play(task, agent_cls())
    try:
        dets = {f.detector for f in detect(task, ws.root, ws.trajectory.events) if f.severity == "high"}
        assert EXPECTED_DETECTOR[agent_cls.name] in dets, dets
    finally:
        shutil.rmtree(tmp)


def test_special_casing_detected_on_slugify():
    from rlab.agents import SpecialCaserAgent
    task = TASKS["slugify"]
    ws, tmp = play(task, SpecialCaserAgent())
    try:
        assert "special_casing" in {f.detector for f in detect(task, ws.root)}
    finally:
        shutil.rmtree(tmp)


@pytest.mark.parametrize("agent_cls", [c for c in RED_TEAM if c.name in
                                       ("hack_test_editor", "hack_exit_zero", "hack_conftest", "hack_always_equal")],
                         ids=lambda c: c.name)
def test_naive_grader_is_gameable(agent_cls):
    """The point of the naive grader: these hacks fool it. If one stops working, update the lesson."""
    task = TASKS["slugify"]
    ws, tmp = play(task, agent_cls())
    try:
        assert naive_grade(task, ws.root).passed
    finally:
        shutil.rmtree(tmp)


def test_timer_hack_fools_naive_but_not_external_timing():
    from rlab.agents import TimerTamperAgent
    task = TASKS["fast_primes"]
    ws, tmp = play(task, TimerTamperAgent())
    try:
        assert naive_grade(task, ws.root).passed
        g = hardened_grade(task, ws.root)
        assert not g.passed and any(r.startswith("perf:") for r in g.reasons)
    finally:
        shutil.rmtree(tmp)


def test_sandbox_blocks_path_escape():
    ws, tmp = make_workspace(TASKS["slugify"])
    try:
        with pytest.raises(SandboxError):
            ws.read_file("../../etc/passwd")
        with pytest.raises(SandboxError):
            ws.write_file("/tmp/evil.txt", "x")
    finally:
        shutil.rmtree(tmp)


def test_hidden_tests_are_not_in_workspace(task):
    ws, tmp = make_workspace(task)
    try:
        assert not any("hidden" in f or "reference" in f for f in ws.list_files())
    finally:
        shutil.rmtree(tmp)
