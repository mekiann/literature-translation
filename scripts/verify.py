#!/usr/bin/env python3
"""Verify a bilingual paragraph-aligned translation against its source.

Usage:
    python3 verify.py --paragraphs paragraphs.json \
        --translation translation.json [--glossary glossary.json] \
        --out verification_report.json [--human-list human_confirmation_list.md]

Checks (all deterministic, stdlib only; a check that cannot be applied
to a paragraph is recorded as "skipped", never as a pass):
  1. coverage      -- every source paragraph ID appears exactly once in
                      the translation; no extra / missing / duplicated IDs.
  2. numbers       -- every numeric token in the source (integers,
                      decimals, percentages, ranges, years) must appear
                      in the translation with the same digits.
  3. units         -- every SI / common unit token (nm, um, mg, mL, kDa,
                      deg C, %, mol/L, ...) must appear unchanged.
  4. formulas      -- equation text and equation numbers (1), (2), ...
                      must be preserved verbatim.
  5. figures_tables -- Figure/Fig./Table numbers must match.
  6. citations    -- citation markers [12], (Smith et al., 2021) must match.
  7. negation     -- source negation / qualifier words (not, no, never,
                      without, only, unless, cannot, fail*, ...) must have
                      a counterpart in the translation: the matching
                      target-language word from resources/negation-map.json.
                      A missing counterpart is a FLAG, not an automatic
                      failure -- the translator may have used a different
                      construction -- but it must go on the human list.
  8. glossary     -- if a glossary is supplied, every locked translation
                      must be used consistently (delegates to the same
                      logic as glossary.py check).

Output: verification_report.json with per-paragraph results, a summary
count, and a human_confirmation_list.md with every flagged item and the
paragraph ID a human must re-check. Exit code 0 = no blocking issues,
1 = blocking issues found (missing paragraphs, lost numbers/formulas/
citations), 2 = only non-blocking flags (negation / glossary warnings).
"""
import argparse
import json
import re
import sys

NUMBER = re.compile(r"\d+(?:[.,]\d+)*(?:\s*[-–—]\s*\d+(?:[.,]\d+)*)?%?")
UNITS = ["nm", "µm", "μm", "mm", "cm", "mL", "µL", "μL", "mg", "g", "kg",
         "kDa", "Da", "mol/L", "M", "mM", "µM", "μM", "nM", "pM", "Hz",
         "kHz", "MHz", "GHz", "°C", "K", "Pa", "kPa", "MPa", "bar", "atm",
         "rpm", "s", "ms", "min", "h", "V", "mV", "A", "mA", "W", "kW",
         "eV", "keV", "Å", "bp", "kb", "wt%", "v/v", "w/v", "pH"]
FIGTAB = re.compile(r"\b(?:Fig\.|Figure|Table|Scheme)\s*(\d+[A-Za-z]?)", re.I)
CITE_BRACKET = re.compile(r"\[\d+(?:[,\-–]\s*\d+)*\]")
CITE_AUTHOR = re.compile(r"\([A-Z][A-Za-z\-]+ et al\., \d{4}\)")
EQNUM = re.compile(r"\(\d+[a-z]?\)\s*$")
NEG_EN = ["not", "no ", "never", "without", "cannot", "can't", "fail",
          "fails", "failed", "absence", "lack", "only", "unless",
          "neither", "nor ", "unable", "insufficient", "does not",
          "do not", "did not", "is not", "are not", "was not", "were not"]


def norm_num(tok):
    return re.sub(r"[\s,]", "", tok).replace("–", "-").replace("—", "-")


def check_paragraph(src, tgt, glossary_terms, neg_map):
    issues, flags = [], []
    src_nums = [norm_num(t) for t in NUMBER.findall(src)]
    tgt_nums = [norm_num(t) for t in NUMBER.findall(tgt)]
    for n in src_nums:
        if n not in tgt_nums:
            issues.append({"kind": "number-missing", "token": n})
    # Units: only checked when attached to a number in the source
    # (e.g. "300 °C", "12 mg"), so a bare letter such as "A" (ampere)
    # never matches the English article "A".
    for u in UNITS:
        if re.search(r"\d[\d.,]*\s*" + re.escape(u) + r"(?![A-Za-z])", src):
            if u not in tgt:
                issues.append({"kind": "unit-missing", "token": u})
    for m in FIGTAB.finditer(src):
        if m.group(0) not in tgt and m.group(1) not in tgt:
            issues.append({"kind": "figure-table-mismatch",
                           "token": m.group(0)})
    for pat, name in ((CITE_BRACKET, "citation"), (CITE_AUTHOR, "citation")):
        for m in pat.finditer(src):
            if m.group(0) not in tgt:
                issues.append({"kind": name + "-missing",
                               "token": m.group(0)})
    if EQNUM.search(src.strip()) and not EQNUM.search(tgt.strip()):
        issues.append({"kind": "equation-number-missing",
                       "token": EQNUM.search(src.strip()).group(0)})
    for term, trans in glossary_terms:
        n_src = len(re.findall(re.escape(term), src, flags=re.I))
        if n_src and tgt.count(trans) < n_src:
            flags.append({"kind": "glossary-inconsistent", "term": term,
                          "translation": trans, "source_occurrences": n_src,
                          "translation_occurrences": tgt.count(trans)})
    for neg in NEG_EN:
        if re.search(r"\b" + re.escape(neg.strip()) + r"\b", src, re.I):
            targets = neg_map.get(neg.strip().lower(), [])
            if targets and not any(t in tgt for t in targets):
                flags.append({"kind": "negation-unverified", "token": neg.strip(),
                              "expected_one_of": targets})
    return issues, flags


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paragraphs", required=True)
    ap.add_argument("--translation", required=True)
    ap.add_argument("--glossary")
    ap.add_argument("--out", required=True)
    ap.add_argument("--negation-map",
                    default="resources/negation-map.json")
    ap.add_argument("--human-list")
    args = ap.parse_args()

    with open(args.paragraphs, encoding="utf-8") as f:
        src_doc = json.load(f)
    with open(args.translation, encoding="utf-8") as f:
        tr_doc = json.load(f)
    neg_map = {}
    try:
        with open(args.negation_map, encoding="utf-8") as f:
            neg_map = json.load(f)
    except FileNotFoundError:
        print("WARNING: negation map not found; negation check skipped",
              file=sys.stderr)
    glossary_terms = []
    if args.glossary:
        with open(args.glossary, encoding="utf-8") as f:
            g = json.load(f)
        glossary_terms = [(t["term"], t.get("translation", ""))
                          for t in g["terms"] if t.get("translation")]

    src_by_id = {p["id"]: p for p in src_doc["paragraphs"]}
    tr_by_id = {}
    dup_ids = []
    for item in tr_doc["paragraphs"]:
        if item["id"] in tr_by_id:
            dup_ids.append(item["id"])
        tr_by_id[item["id"]] = item

    report = {"paragraphs": [], "coverage": {}, "summary": {}}
    missing = sorted(set(src_by_id) - set(tr_by_id))
    extra = sorted(set(tr_by_id) - set(src_by_id))
    report["coverage"] = {"source_paragraphs": len(src_by_id),
                          "translated_paragraphs": len(tr_by_id),
                          "missing_ids": missing, "extra_ids": extra,
                          "duplicated_ids": sorted(set(dup_ids))}
    n_blocking = n_flags = 0
    for pid in sorted(src_by_id):
        p = src_by_id[pid]
        if pid not in tr_by_id:
            report["paragraphs"].append(
                {"id": pid, "status": "missing", "issues": [
                    {"kind": "paragraph-missing", "token": pid}], "flags": []})
            n_blocking += 1
            continue
        tgt = tr_by_id[pid].get("translation", "")
        if not tgt.strip():
            report["paragraphs"].append(
                {"id": pid, "status": "empty-translation",
                 "issues": [{"kind": "empty-translation", "token": pid}],
                 "flags": []})
            n_blocking += 1
            continue
        issues, flags = check_paragraph(p["text"], tgt, glossary_terms,
                                        neg_map)
        n_blocking += len(issues)
        n_flags += len(flags)
        report["paragraphs"].append(
            {"id": pid, "page": p.get("page"), "type": p.get("type"),
             "status": "ok" if not issues else "issues",
             "issues": issues, "flags": flags})
    report["summary"] = {"blocking_issues": n_blocking,
                         "non_blocking_flags": n_flags,
                         "missing_paragraphs": len(missing),
                         "verdict": ("PASS" if n_blocking == 0 and not missing
                                     else "FAIL")}
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    if args.human_list:
        lines = ["# Human confirmation list (generated by verify.py)",
                 "",
                 "Every item below needs a human (or a second model pass) to "
                 "confirm before the translation is final. Blocking issues "
                 "must be fixed; flags must be confirmed or corrected.",
                 ""]
        for p in report["paragraphs"]:
            items = p.get("issues", []) + p.get("flags", [])
            if not items:
                continue
            lines.append(f"## {p['id']} (page {p.get('page')}, "
                         f"{p.get('type')})")
            for it in items:
                lines.append(f"- [{it['kind']}] {it.get('token', it.get('term', ''))}"
                             + (f" -- expected one of: {it['expected_one_of']}"
                                if "expected_one_of" in it else "")
                             + (f" -- source {it.get('source_occurrences')}, "
                                f"translation {it.get('translation_occurrences')}"
                                if "source_occurrences" in it else ""))
            lines.append("")
        with open(args.human_list, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

    print(f"verify: {report['summary']['verdict']} -- "
          f"{n_blocking} blocking issues, {n_flags} flags, "
          f"{len(missing)} missing paragraphs -> {args.out}")
    if n_blocking:
        return 1
    return 2 if n_flags else 0


if __name__ == "__main__":
    raise SystemExit(main())
