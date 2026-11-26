"""A tiny review interface (stdlib http.server). One reviewer, one item at a time.

Design choices worth noticing, because they are the point of this file:
  - Blind: reviewers never see other reviewers' labels, model names, or which items are gold.
  - The rubric anchors sit next to every score button, so people score against the
    written standard instead of their memory of it.
  - A rationale is required. It is what makes adjudication and retraining possible.
  - Time on task is recorded per item; it feeds throughput metrics and rush detection.
  - Items come in the order routing chose; reviewers cannot cherry-pick easy ones.

Run:  rlab hd ui --pool pool --reviewer ana     then open http://127.0.0.1:8765
"""
from __future__ import annotations

import html
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .pool import Pool, append_jsonl

MIN_RATIONALE = 15

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Review: {title}</title>
<style>
 body{{font:15px/1.5 system-ui,sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;color:#1d1d1f}}
 pre{{background:#f6f6f8;padding:12px;border-radius:8px;overflow:auto;max-height:420px;font-size:13px}}
 .crit{{border:1px solid #ddd;border-radius:8px;padding:10px 14px;margin:10px 0}}
 .crit h3{{margin:0 0 4px;font-size:15px}} .q{{color:#555;margin:0 0 6px}}
 label{{display:block;padding:3px 0}} .gate{{border-color:#c0392b}}
 textarea{{width:100%;height:90px}} button{{font-size:15px;padding:8px 18px}}
 .bar{{color:#666;font-size:13px}} .err{{color:#c0392b}}
</style></head><body>
<p class="bar">Reviewer <b>{reviewer}</b> · {done} of {total} done · rubric <code>{rubric_id}</code></p>
{body}
</body></html>"""


def make_handler(pool: Pool, reviewer: str):
    rubric = pool.rubric
    items = {i["id"]: i for i in pool.items()}

    def queue():
        mine = sorted((a for a in pool.assignments() if a["reviewer_id"] == reviewer), key=lambda a: a["order"])
        done = {l["item_id"] for l in pool.labels() if l["reviewer_id"] == reviewer}
        return mine, done

    class Handler(BaseHTTPRequestHandler):
        def _send(self, body: str, code: int = 200):
            data = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

        def _page(self, error: str = "", keep: dict | None = None):
            mine, done = queue()
            nxt = next((a for a in mine if a["item_id"] not in done), None)
            if nxt is None:
                body = "<h2>Queue empty. Thank you.</h2>"
            else:
                it = items[nxt["item_id"]]
                crit_html = []
                for c in rubric.criteria:
                    opts = "".join(
                        f'<label><input type="radio" name="{c.id}" value="{v}" required'
                        f'{" checked" if keep and keep.get(c.id) == str(v) else ""}> '
                        f'<b>{v}</b> — {html.escape(c.anchors[v])}</label>' for v in c.scale)
                    crit_html.append(f'<div class="crit{" gate" if c.gate else ""}"><h3>{html.escape(c.name)}'
                                     f'{" (gate)" if c.gate else ""}</h3><p class="q">{html.escape(c.question)}</p>{opts}</div>')
                body = (f"<h2>{html.escape(it.get('title', it['id']))}</h2>"
                        f"<p>{html.escape(it.get('context', ''))}</p><pre>{html.escape(it.get('content', ''))}</pre>"
                        f'<form method="post" action="/submit">'
                        f'<input type="hidden" name="item_id" value="{html.escape(it["id"])}">'
                        f'<input type="hidden" name="started" value="{time.time():.3f}">'
                        + "".join(crit_html)
                        + f'<p><b>Rationale</b> (required, at least {MIN_RATIONALE} characters): which anchor fits and why?</p>'
                        f'<textarea name="rationale" required>{html.escape((keep or {}).get("rationale", ""))}</textarea>'
                        + (f'<p class="err">{html.escape(error)}</p>' if error else "")
                        + '<p><button type="submit">Submit and next</button></p></form>')
            self._send(PAGE.format(title=html.escape(reviewer), reviewer=html.escape(reviewer),
                                   done=len(done & {a["item_id"] for a in mine}), total=len(mine),
                                   rubric_id=html.escape(rubric.id), body=body))

        def do_GET(self):
            self._page()

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            form = {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(length).decode()).items()}
            mine, done = queue()
            item_id = form.get("item_id", "")
            if item_id not in {a["item_id"] for a in mine} or item_id in done:
                return self._page("That item is not in your queue (or is already done).")
            scores = {c.id: int(form[c.id]) for c in rubric.criteria if form.get(c.id, "").lstrip("-").isdigit()}
            errs = rubric.validate_scores(scores)
            if len(form.get("rationale", "").strip()) < MIN_RATIONALE:
                errs.append("rationale too short")
            if errs:
                return self._page("; ".join(errs), keep=form)
            try:
                started = float(form.get("started", ""))
            except ValueError:
                started = time.time()
            seconds = max(0.0, min(time.time() - started, 3 * 3600))  # cap abandoned tabs at 3h
            append_jsonl(pool.root / "labels.jsonl", {
                "item_id": item_id, "reviewer_id": reviewer, "scores": scores,
                "rationale": form["rationale"].strip(), "seconds_spent": round(seconds, 1),
                "submitted_at": time.time()})
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()

    return Handler


def serve(pool: Pool, reviewer: str, port: int = 8765) -> None:
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(pool, reviewer))
    print(f"Reviewing as {reviewer}: http://127.0.0.1:{port}  (Ctrl-C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
