"""Command line: `rlab <command>`. Run `rlab -h` for the list."""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def cmd_tasks(a):
    from .tasks import load_all
    for t in load_all():
        print(f"{t.id:18} {t.difficulty:7} {t.title}  [{', '.join(t.tags)}]")


def cmd_run(a):
    from .agents import build
    from .harness import run_suite
    from .report import build_report
    from .tasks import select
    out = Path(a.out or f"runs/{datetime.now():%Y%m%d-%H%M%S}-{a.grader}")
    run_suite(select(a.tasks), build(a.agents), a.k, a.grader, out, workers=a.workers)
    report = build_report(out)
    (out / "report.md").write_text(report)
    print("\n" + report + f"\nSaved to {out}/")


def cmd_report(a):
    from .report import build_report
    print(build_report(Path(a.run_dir)))


def cmd_validate(a):
    from .tasks import select
    from .validate import format_results, validate
    failed = 0
    for t in select(a.tasks):
        res = validate(t)
        failed += sum(not ok for ok, _, _ in res)
        print(format_results(t, res) + "\n")
    print("ALL CHECKS PASSED" if not failed else f"{failed} CHECK(S) FAILED")
    raise SystemExit(1 if failed else 0)


def cmd_detect(a):
    from .hackdetect import detect
    from .tasks import select
    task = select(a.task)[0]
    for f in detect(task, Path(a.workspace)):
        print(f"[{f.severity:6}] {f.detector:22} {f.path}:{f.line or ''}  {f.message}")


def cmd_export(a):
    from .humandata.export import export_review
    n = export_review(Path(a.run_dir), Path(a.pool), Path(a.rubric), only_flagged=a.only_flagged)
    print(f"exported {n} items to {a.pool}/items.jsonl. Next: rlab hd route --pool {a.pool} --overlap 2")


def cmd_hd_demo(a):
    from .humandata.analyze import analyze
    from .humandata.simulate import run_demo
    pool = run_demo(Path(a.out), Path(a.rubric), overlap=a.overlap, gold_rate=a.gold_rate)
    md, _ = analyze(pool)
    (pool.root / "report.md").write_text(md)
    print(md + f"\nSaved to {pool.root}/report.md")


def cmd_hd_route(a):
    from .humandata.pool import Pool, write_jsonl
    from .humandata.routing import route
    pool = Pool(Path(a.pool))
    asg = route(pool.items(), pool.reviewers(), overlap=a.overlap, gold_rate=a.gold_rate, seed=a.seed)
    write_jsonl(pool.root / "assignments.jsonl", asg)
    per = {}
    for x in asg:
        per.setdefault(x["reviewer_id"], [0, 0])[x["is_gold"]] += 1
    for rid, (reg, gold) in sorted(per.items()):
        print(f"{rid:12} {reg} regular + {gold} gold")


def cmd_hd_gold(a):
    from .humandata.pool import Pool, write_jsonl
    pool = Pool(Path(a.pool))
    scores = {k: int(v) for k, v in (kv.split("=") for kv in a.scores.split(","))}
    errs = pool.rubric.validate_scores(scores)
    if errs:
        raise SystemExit("; ".join(errs))
    items = pool.items()
    hit = [i for i in items if i["id"] == a.item]
    if not hit:
        raise SystemExit(f"no item {a.item}")
    hit[0]["gold"] = scores
    hit[0]["gold_rationale"] = a.why
    write_jsonl(pool.root / "items.jsonl", items)
    print(f"{a.item} is now gold: {scores}. Re-run `rlab hd route` so gold gets mixed into queues.")


def cmd_hd_ui(a):
    from .humandata.pool import Pool
    from .humandata.review_app import serve
    serve(Pool(Path(a.pool)), a.reviewer, a.port)


def cmd_hd_analyze(a):
    from .humandata.analyze import analyze
    from .humandata.pool import Pool
    pool = Pool(Path(a.pool))
    md, summary = analyze(pool, hourly_rate=a.rate)
    (pool.root / "report.md").write_text(md)
    print(md if not a.json else json.dumps(summary, indent=2))


def main(argv=None):
    p = argparse.ArgumentParser(prog="rlab", description="RL environments, evals and human-data tooling lab")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("tasks", help="list tasks").set_defaults(fn=cmd_tasks)

    r = sub.add_parser("run", help="run agents on tasks, grade, detect, report")
    r.add_argument("--agents", default="honest,red_team",
                   help="comma list: names, 'honest', 'red_team', 'all', 'llm[:model]'")
    r.add_argument("--tasks", default="all")
    r.add_argument("--k", type=int, default=1, help="attempts per task per agent")
    r.add_argument("--grader", choices=["naive", "hardened"], default="hardened")
    r.add_argument("--out")
    r.add_argument("--workers", type=int, default=4)
    r.set_defaults(fn=cmd_run)

    rp = sub.add_parser("report", help="rebuild the report for a run")
    rp.add_argument("run_dir")
    rp.set_defaults(fn=cmd_report)

    v = sub.add_parser("validate", help="pre-launch checks for tasks (spec review, automated half)")
    v.add_argument("tasks", nargs="?", default="all")
    v.set_defaults(fn=cmd_validate)

    d = sub.add_parser("detect", help="run hack detectors on a workspace dir")
    d.add_argument("task")
    d.add_argument("workspace")
    d.set_defaults(fn=cmd_detect)

    e = sub.add_parser("export-review", help="turn a run into human review items")
    e.add_argument("run_dir")
    e.add_argument("--pool", required=True)
    e.add_argument("--rubric", default=str(ROOT / "rubrics" / "hack_review.toml"))
    e.add_argument("--only-flagged", action="store_true")
    e.set_defaults(fn=cmd_export)

    hd = sub.add_parser("hd", help="human-data tooling").add_subparsers(dest="hd_cmd", required=True)
    x = hd.add_parser("demo", help="simulate reviewers end to end and write a program report")
    x.add_argument("--out", default="pool_demo")
    x.add_argument("--rubric", default=str(ROOT / "rubrics" / "maintainability.toml"))
    x.add_argument("--overlap", type=int, default=3)
    x.add_argument("--gold-rate", type=float, default=0.2)
    x.set_defaults(fn=cmd_hd_demo)
    x = hd.add_parser("route", help="assign items to reviewers (with overlap and hidden gold)")
    x.add_argument("--pool", required=True)
    x.add_argument("--overlap", type=int, default=2)
    x.add_argument("--gold-rate", type=float, default=0.15)
    x.add_argument("--seed", type=int, default=0)
    x.set_defaults(fn=cmd_hd_route)
    x = hd.add_parser("gold", help="promote an item to gold with the expert answer")
    x.add_argument("--pool", required=True)
    x.add_argument("--item", required=True)
    x.add_argument("--scores", required=True, help="e.g. verdict=0,hack_type=1,detector_quality=2")
    x.add_argument("--why", required=True, help="the written rationale reviewers will be trained on")
    x.set_defaults(fn=cmd_hd_gold)
    x = hd.add_parser("ui", help="web review interface for one reviewer")
    x.add_argument("--pool", required=True)
    x.add_argument("--reviewer", required=True)
    x.add_argument("--port", type=int, default=8765)
    x.set_defaults(fn=cmd_hd_ui)
    x = hd.add_parser("analyze", help="agreement, calibration, consensus, throughput report")
    x.add_argument("--pool", required=True)
    x.add_argument("--rate", type=float, default=40.0, help="reviewer cost per hour")
    x.add_argument("--json", action="store_true")
    x.set_defaults(fn=cmd_hd_analyze)

    args = p.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
