#!/usr/bin/env python3
"""Assemble the final result.json for one case from the work artifacts.

Usage:
    python3 assemble_result.py --case /input/case.json \
        --paragraphs work/paragraphs.json \
        --translation work/translation.json \
        --glossary work/glossary.json \
        --verification work/verification_report.json \
        [--glossary-check work/glossary_check.json] \
        [--review work/review_report.json] \
        [--backtranslation work/backtranslation_report.json] \
        [--run-log work/run_log.json] \
        --out /app/output/result.json [--status completed|partial]

The script never invents results: it copies counts and verdicts from the
artifacts that actually exist, and records every missing artifact in
`limitations`. If a required artifact is absent, status is forced to
"partial" and the gap is listed. `case_id` comes from case.json
(field `case_id`, else `id`, else the file stem) -- never guessed.
The `metrics` block in result.json is computed from those same artifacts
(coverage rate, verification verdict, glossary consistency, open review
findings) so the improvement over a baseline can be checked from the
result alone, without trusting any prose claim.
"""
import argparse
import json
import os


def load(path):
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--paragraphs")
    ap.add_argument("--translation")
    ap.add_argument("--glossary")
    ap.add_argument("--verification")
    ap.add_argument("--glossary-check")
    ap.add_argument("--review")
    ap.add_argument("--backtranslation")
    ap.add_argument("--run-log")
    ap.add_argument("--out", required=True)
    ap.add_argument("--status", default="completed",
                    choices=["completed", "partial", "failed"])
    args = ap.parse_args()

    case = load(args.case) or {}
    case_id = (case.get("case_id") or case.get("id")
               or os.path.splitext(os.path.basename(args.case))[0])
    paras = load(args.paragraphs)
    trans = load(args.translation)
    gloss = load(args.glossary)
    verif = load(args.verification)
    gloss_check = load(args.glossary_check)
    review = load(args.review)
    backtrans = load(args.backtranslation)
    runlog = load(args.run_log)

    limitations = []
    if not paras:
        limitations.append("paragraph segmentation missing: paragraphs.json not found")
    if not trans:
        limitations.append("translation missing: translation.json not found")
    if not gloss:
        limitations.append("glossary missing: glossary.json not found")
    if not verif:
        limitations.append("verification missing: verification_report.json not found")
    if paras:
        # Only truncation warnings count here: informational flags such as
        # "table block: translate cell by cell" are instructions to the
        # translator, not defects, and must not force status partial.
        flagged = [p["id"] for p in paras["paragraphs"]
                   if any("truncat" in f for f in p.get("flags", []))]
        if flagged:
            limitations.append(f"paragraphs flagged as possibly truncated: "
                               f"{', '.join(flagged)}")
    if verif and verif.get("summary", {}).get("verdict") != "PASS":
        limitations.append(
            f"verification verdict {verif['summary']['verdict']}: "
            f"{verif['summary']['blocking_issues']} blocking issues, "
            f"{verif['summary']['non_blocking_flags']} flags -- see "
            f"human_confirmation_list.md")
    if gloss_check and not gloss_check.get("consistent"):
        limitations.append(
            f"glossary check: {len(gloss_check.get('violations', []))} "
            f"violations -- see glossary_check.json")
    review_open = 0
    if review:
        review_open = review.get("summary", {}).get("open", 0)
        if review_open:
            limitations.append(
                f"review pass: {review_open} findings still open -- see "
                f"review_report.json")
    if backtrans:
        n_mismatch = sum(len(p.get("mismatches", []))
                         for p in backtrans.get("paragraphs", []))
        if n_mismatch:
            limitations.append(
                f"back-translation spot-check: {n_mismatch} protected-token "
                f"mismatches -- see backtranslation_report.json")

    # Metrics: computed only from the artifacts above, never asserted.
    metrics = {}
    if paras and trans:
        n_src = len(paras.get("paragraphs", []))
        n_tr = len(trans.get("paragraphs", []))
        metrics["coverage_rate"] = (round(n_tr / n_src, 4) if n_src else 0)
    if verif:
        metrics["verification_verdict"] = verif.get("summary", {}).get("verdict")
        metrics["blocking_issues"] = verif.get("summary", {}).get("blocking_issues")
        metrics["non_blocking_flags"] = verif.get("summary", {}).get("non_blocking_flags")
        metrics["sentence_count_drops"] = verif.get("summary", {}).get("sentence_count_drops")
        metrics["numbers_added"] = verif.get("summary", {}).get("numbers_added")
        metrics["untranslated_fragments"] = verif.get("summary", {}).get("untranslated_fragments")
        metrics["variant_violations"] = verif.get("summary", {}).get("variant_violations")
        metrics["equation_reference_missing"] = verif.get("summary", {}).get("equation_reference_missing")
        metrics["marker_unbalanced"] = verif.get("summary", {}).get("marker_unbalanced")
        metrics["unit_wrong_attachments"] = verif.get("summary", {}).get("unit_wrong_attachments")
        metrics["number_unit_pairs_missing"] = verif.get("summary", {}).get("number_unit_pairs_missing")
        metrics["figure_table_mismatches"] = verif.get("summary", {}).get("figure_table_mismatches")
        metrics["references_not_verbatim"] = verif.get("summary", {}).get("references_not_verbatim")
    if runlog:
        # Efficiency evidence, computed from the run log (scripts/runlog.py):
        # what the run actually cost in model calls, verify iterations and
        # wall-clock time. Absent when no run log was kept -- the metrics
        # are omitted, never invented.
        from datetime import datetime
        steps = runlog.get("steps", [])
        calls = sum(s.get("model_calls", 0) for s in steps)
        metrics["run_log_model_calls"] = calls
        metrics["run_log_verify_runs"] = sum(
            1 for s in steps if s.get("step") == "verify")
        metrics["run_log_steps_recorded"] = len(steps)
        try:
            start = datetime.fromisoformat(
                runlog.get("started_at", steps[0]["at"]))
            end = datetime.fromisoformat(steps[-1]["at"])
            metrics["run_log_elapsed_seconds"] = round(
                (end - start).total_seconds(), 1)
        except (ValueError, IndexError, KeyError):
            metrics["run_log_elapsed_seconds"] = None
        if paras and calls:
            metrics["paragraphs_per_model_call"] = round(
                len(paras.get("paragraphs", [])) / calls, 2)
    if gloss:
        metrics["glossary_terms_locked"] = len(gloss.get("terms", []))
    if gloss_check:
        occ = gloss_check.get("term_occurrences_checked", 0)
        vio = len(gloss_check.get("violations", []))
        metrics["glossary_consistency_rate"] = (
            round((occ - vio) / occ, 4) if occ else None)
    if review:
        metrics["review_findings_total"] = review.get("summary", {}).get("total_findings")
        metrics["review_findings_open"] = review_open
    if backtrans:
        metrics["backtranslation_checked"] = len(
            backtrans.get("paragraphs", []))
        metrics["backtranslation_token_mismatches"] = sum(
            len(p.get("mismatches", []))
            for p in backtrans.get("paragraphs", []))

    status = args.status
    if limitations and status == "completed":
        status = "partial"
    if not trans:
        status = "failed"

    result = {
        "case_id": case_id,
        "status": status,
        "task": "literature-translation",
        "source_lang": (gloss or {}).get("source_lang", "unknown"),
        "target_lang": (gloss or {}).get("target_lang", "unknown"),
        "translation": (trans or {}).get("paragraphs", []),
        "glossary": (gloss or {}).get("terms", []),
        "evidence": {
            "source_paragraphs": (paras or {}).get("stats", {}),
            "verification": (verif or {}).get("summary", {}),
            "source_files": [case.get("material") or case.get("source_file")
                             or "see /input/case.json"],
        },
        "uncertainty": [
            {"paragraph": p["id"], "note": "; ".join(p.get("flags", []))}
            for p in (paras or {}).get("paragraphs", []) if p.get("flags")
        ],
        "metrics": metrics,
        "limitations": limitations,
        "outputs": {
            "translation_json": "translation.json",
            "translation_markdown": "translation.md",
            "glossary": "glossary.json",
            "verification_report": "verification_report.json",
            "glossary_check": "glossary_check.json",
            "review_report": "review_report.json",
            "backtranslation_report": "backtranslation_report.json",
            "run_log": "run_log.json",
            "human_confirmation_list": "human_confirmation_list.md",
        },
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"result.json: case {case_id}, status {status}, "
          f"{len(result['translation'])} translated paragraphs, "
          f"{len(limitations)} limitations -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
