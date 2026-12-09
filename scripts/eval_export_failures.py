"""The failed questions of evaluation runs exported from the console (kap-console.eval-run/1 JSON files).

    python scripts/eval_export_failures.py eval-run_*.json
    python scripts/eval_export_failures.py --all eval-run_*.json     # passed questions too
"""
from __future__ import annotations

import argparse
import json
import pathlib
import textwrap


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--width", type=int, default=500)
    a = ap.parse_args()
    for f in a.files:
        doc = json.loads(pathlib.Path(f).read_text(encoding="utf-8"))
        run, results = doc.get("run") or {}, doc.get("results") or []
        s = run.get("summary") or {}
        print(f"\n=== {run.get('set_name')} · {run.get('agent_name')} {run.get('version') or ''} · {run.get('status')} · {s.get('passed')}/{s.get('done')} passed")
        for r in sorted(results, key=lambda r: r.get("position") or 0):
            if r.get("passed") and not a.all:
                continue
            judge = r.get("judge") or {}
            failed = [c for c in r.get("checks") or [] if not c.get("ok")]
            print(f"\n[{'PASS' if r.get('passed') else 'FAIL'}] {r.get('question')}")
            if failed:
                print("   checks:  " + "; ".join(f"{'must not contain' if c.get('kind') == 'excludes' else 'missing'} '{c.get('term')}'" for c in failed))
            if judge:
                print(f"   judge:   correctness {judge.get('correctness')} grounding {judge.get('grounding')} · {judge.get('reason') or ''}")
            if r.get("error"):
                print(f"   error:   {r['error']}")
            print("   answer:  " + textwrap.shorten(str(r.get("answer") or "(none)"), a.width))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
