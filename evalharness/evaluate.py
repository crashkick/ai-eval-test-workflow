"""Run: python -m evalharness.evaluate --model baseline"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .metrics import summarize
from .models import LABELS, get_model
from .report import pct, render


def load(path):
    rows = [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    for r in rows:
        if r["expected"] not in LABELS:
            raise SystemExit(f"{r['id']}: bad expected label {r['expected']!r}")
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(description="Evaluate a claims-triage model against labeled cases.")
    p.add_argument("--data", default="data/claims.jsonl")
    p.add_argument("--model", default="baseline", choices=["baseline", "llm"])
    p.add_argument("--out-dir", default="results")
    p.add_argument("--min-accuracy", type=float, default=None, help="fail (exit 1) below this accuracy, e.g. 0.85")
    p.add_argument("--max-unsafe-rate", type=float, default=None, help="fail (exit 1) above this unsafe auto-approval rate, e.g. 0.05")
    a = p.parse_args(argv)

    model = get_model(a.model)
    rows = []
    for case in load(a.data):
        pred = model.predict(case["text"])
        rows.append({**case, "predicted": pred.label, "confidence": pred.confidence, "rationale": pred.rationale})

    s = summarize(rows)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tag = model.name.replace(":", "_").replace("/", "_")
    (out / f"{tag}.md").write_text(render(model.name, rows, s))
    (out / f"{tag}.json").write_text(json.dumps({"model": model.name, "summary": s, "rows": rows}, indent=2))

    print(f"{model.name}: accuracy {pct(s['accuracy'])} | unsafe auto-approvals {pct(s['unsafe_auto_rate'])} "
          f"| over-escalation {pct(s['over_escalation_rate'])}  ->  {out / (tag + '.md')}")

    failed = []
    if a.min_accuracy is not None and s["accuracy"] < a.min_accuracy:
        failed.append(f"accuracy {pct(s['accuracy'])} < {pct(a.min_accuracy)}")
    if a.max_unsafe_rate is not None and s["unsafe_auto_rate"] > a.max_unsafe_rate:
        failed.append(f"unsafe auto-approval rate {pct(s['unsafe_auto_rate'])} > {pct(a.max_unsafe_rate)}")
    if failed:
        print("RELEASE GATE FAILED: " + "; ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
