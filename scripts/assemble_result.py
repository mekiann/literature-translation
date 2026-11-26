#!/usr/bin/env python3
"""Assemble the final result.json for one case from the work artifacts.

Usage:
    python3 assemble_result.py --case /input/case.json \
        --paragraphs work/paragraphs.json \
        --translation work/translation.json \
        --glossary work/glossary.json \
        --verification work/verification_report.json \
        --out /app/output/result.json [--status completed|partial]

The script never invents results: it copies counts and verdicts from the
artifacts that actually exist, and records every missing artifact in
`limitations`. If a required artifact is absent, status is forced to
"partial" and the gap is listed. `case_id` comes from case.json
(field `case_id`, else `id`, else the file stem) -- never guessed.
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
        flagged = [p["id"] for p in paras["paragraphs"] if p.get("flags")]
        if flagged:
            limitations.append(f"paragraphs flagged as possibly truncated: "
                               f"{', '.join(flagged)}")
    if verif and verif.get("summary", {}).get("verdict") != "PASS":
        limitations.append(
            f"verification verdict {verif['summary']['verdict']}: "
            f"{verif['summary']['blocking_issues']} blocking issues, "
            f"{verif['summary']['non_blocking_flags']} flags -- see "
            f"human_confirmation_list.md")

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
        "limitations": limitations,
        "outputs": {
            "translation_json": "translation.json",
            "translation_markdown": "translation.md",
            "glossary": "glossary.json",
            "verification_report": "verification_report.json",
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
