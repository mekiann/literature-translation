#!/usr/bin/env python3
"""Append-only run log for one literature-translation case.

Usage:
    python3 runlog.py init --case CASE_ID --out work/run_log.json
    python3 runlog.py record --log work/run_log.json --step translate \
        --model-calls 4 --note "P001-P016 in 4 batches"
    python3 runlog.py record --log work/run_log.json --step verify \
        --note "verify.py run 1: FAIL, 2 blocking issues"
    python3 runlog.py summary --log work/run_log.json

Why this exists: the skill claims an efficiency gain (fewer model
calls, fewer re-runs than a baseline agent doing the same paper by
hand), but until v1.3 nothing recorded what a run actually cost.
The run log is the evidence: every workflow step gets one timestamped
record with the model calls it used, so `assemble_result.py` can
report model_calls_total, verify_runs and elapsed time as computed
metrics instead of prose. A step that used no model call (verify.py,
glossary.py check, assemble) is recorded with --model-calls 0: the
record proves the step ran, and the count stays honest.

The log is append-only in spirit: `record` never rewrites an earlier
entry, it only appends. If the log file does not exist, `record`
creates it (case_id "unknown" -- prefer `init` at Step 0 so the case
is named from the start). Stdlib only.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, doc):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)


def cmd_init(args):
    doc = {"case_id": args.case, "started_at": now_iso(), "steps": []}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    save(args.out, doc)
    print(f"run log started for case {args.case} -> {args.out}")
    return 0


def cmd_record(args):
    if os.path.exists(args.log):
        doc = load(args.log)
    else:
        doc = {"case_id": "unknown", "started_at": now_iso(), "steps": []}
    doc["steps"].append({"step": args.step, "at": now_iso(),
                         "model_calls": args.model_calls,
                         "note": args.note or ""})
    save(args.log, doc)
    print(f"run log: {args.step} (+{args.model_calls} model calls) "
          f"-> {args.log}")
    return 0


def totals(doc):
    steps = doc.get("steps", [])
    model_calls = sum(s.get("model_calls", 0) for s in steps)
    verify_runs = sum(1 for s in steps if s.get("step") == "verify")
    elapsed = None
    if steps:
        try:
            start = datetime.fromisoformat(doc.get("started_at", steps[0]["at"]))
            end = datetime.fromisoformat(steps[-1]["at"])
            elapsed = round((end - start).total_seconds(), 1)
        except ValueError:
            elapsed = None
    return {"steps_recorded": len(steps), "model_calls_total": model_calls,
            "verify_runs": verify_runs, "elapsed_seconds": elapsed}


def cmd_summary(args):
    if not os.path.exists(args.log):
        print(f"ERROR: run log not found: {args.log}", file=sys.stderr)
        return 1
    doc = load(args.log)
    t = totals(doc)
    print(f"run log: case {doc.get('case_id')}, {t['steps_recorded']} steps, "
          f"{t['model_calls_total']} model calls, {t['verify_runs']} verify "
          f"runs, {t['elapsed_seconds']}s elapsed -> {args.log}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--case", required=True)
    i.add_argument("--out", required=True)
    r = sub.add_parser("record")
    r.add_argument("--log", required=True)
    r.add_argument("--step", required=True)
    r.add_argument("--model-calls", type=int, default=0)
    r.add_argument("--note", default="")
    s = sub.add_parser("summary")
    s.add_argument("--log", required=True)
    args = ap.parse_args()
    if args.cmd == "init":
        return cmd_init(args)
    if args.cmd == "record":
        return cmd_record(args)
    return cmd_summary(args)


if __name__ == "__main__":
    raise SystemExit(main())
