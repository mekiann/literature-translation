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
  9. sentence-count -- per paragraph / caption: the translation must not
                      contain fewer sentences than the source (a dropped
                      sentence usually means the paragraph was summarised
                      instead of translated). A drop is a FLAG, not a
                      failure: Chinese legitimately merges short clauses,
                      so the reviewer confirms or fixes it.
 10. numbers-added -- a numeric token in the translation that does not
                      occur in the source is flagged (an invented number
                      is never acceptable). Also a FLAG: a number rendered
                      in target-language words is a translation choice the
                      reviewer must confirm.
 11. much-shorter  -- a body paragraph whose translation is under 25% of
                      the source length (and source > 120 chars) is
                      flagged as possibly summarised.
 12. untranslated-fragment -- a run of 3+ source-language words left in
                      a translation (protected tokens blanked first:
                      citations, abbreviations, file names, units such
                      as mg/mL). A FLAG: a kept proper name can be legit.
 13. equation-reference -- an inline "Eq. (3)" / "Equation (3)" reference
                      in the source must survive in the translation
                      (verbatim, or as "式 (3)"); disappearing is a
                      blocking issue, like a dropped figure number.
 14. marker-unbalanced -- ASCII brackets/parens must balance; an
                      unclosed [UNCERTAIN marker or citation bracket is
                      a blocking issue.
 15. glossary-variant -- a glossary entry may list rejected renderings
                      ("variants"); if one appears in the translation it
                      is flagged even when the locked rendering is also
                      present (the count check alone cannot see it).
 16. number-unit-pair -- a number keeps the unit it came with: for every
                      "number + unit" pair in the source (0.32 V, 48 mV,
                      300 °C), the same number must appear with the same
                      unit in the translation. A number attached to a
                      DIFFERENT unit (0.32 mV for 0.32 V) is a blocking
                      issue -- the digits and the units are all present,
                      so no earlier check sees the swap. A number whose
                      unit is present but detached is a flag.
 17. figure-table-label -- a Figure/Table number must survive WITH its
                      label (Figure 1 -> 图 1, Table 2 -> 表 2). The old
                      check accepted any stray digit, so a translation
                      that dropped "Figure" but kept a "1" somewhere
                      else passed; it no longer does.
 18. reference-verbatim -- a reference-list paragraph is bibliographic
                      data, not prose: it is copied unchanged (see the
                      translation prompt). A translated reference entry
                      is a flag: author names and journal titles must
                      not be rendered into the target language.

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

SENT_ABBR = ("et al.", "e.g.", "i.e.", "Fig.", "Eq.", "Dr.", "Prof.",
             "vs.", "No.", "pp.", "al.", "Sec.", "Eqs.")


def count_sentences(text):
    """Count sentence units, EN- and ZH-aware.

    Splits after a terminal mark (English . ! ? or Chinese 。！？) when
    the next character is not a digit (so 0.12 does not split), then
    re-joins fragments that end in a known abbreviation (et al., Fig.).
    Chinese sentences end in 。 with no following space, so the split
    must not require whitespace after the mark. A fragment ending in a
    file extension (extract_text.py) is not a sentence end: the split
    falls after the dot and the extension starts the next fragment, so
    peek at the next fragment before closing the sentence.
    """
    parts = re.split(r"(?<=[.!?\u2026\u3002\uff01\uff1f])(?![0-9])", text.strip())
    out, buf = [], ""
    for i, p in enumerate(parts):
        buf = (buf + p).strip() if buf else p.strip()
        if not buf:
            continue
        nxt = parts[i + 1].strip() if i + 1 < len(parts) else ""
        if nxt and re.match(r"^(?:py|md|json|txt|csv|js|ts|html|pdf|xml|"
                            r"yml|yaml)\b", nxt):
            continue
        if any(buf.endswith(a) for a in SENT_ABBR):
            continue
        out.append(buf)
        buf = ""
    if buf:
        out.append(buf)
    return len([s for s in out if s.strip()])


NUMBER = re.compile(r"\d+(?:[.,]\d+)*(?:\s*[-–—]\s*\d+(?:[.,]\d+)*)?%?")
UNITS = ["nm", "µm", "μm", "mm", "cm", "mL", "µL", "μL", "mg", "g", "kg",
         "kDa", "Da", "mol/L", "M", "mM", "µM", "μM", "nM", "pM", "Hz",
         "kHz", "MHz", "GHz", "°C", "K", "Pa", "kPa", "MPa", "bar", "atm",
         "rpm", "s", "ms", "min", "h", "V", "mV", "A", "mA", "W", "kW",
         "eV", "keV", "Å", "bp", "kb", "wt%", "v/v", "w/v", "pH"]
FIGTAB = re.compile(r"\b(?:Fig\.|Figure|Table|Scheme)\s*(\d+[A-Za-z]?)", re.I)
CITE_BRACKET = re.compile(r"\[\d+(?:[,\-–]\s*\d+)*\]")
CITE_AUTHOR = re.compile(r"\([A-Z][A-Za-z\-]+ et al\., \d{4}\)")
# Author-year citations in their other real forms: parenthetical with two
# authors or a bare author, and narrative citations ("Smith et al. (2021)",
# "Wang & Li (2022)"). Each form must survive translation verbatim.
CITE_AUTHOR_YEAR = re.compile(r"\([A-Z][A-Za-z\-]+(?: & [A-Z][A-Za-z\-]+)?, \d{4}\)")
CITE_NARRATIVE = re.compile(r"[A-Z][A-Za-z\-]+ et al\. \(\d{4}\)")
CITE_NARRATIVE_AMP = re.compile(r"[A-Z][A-Za-z\-]+ & [A-Z][A-Za-z\-]+ \(\d{4}\)")
# Inline equation references anywhere in the text, not just a trailing
# equation number: "Eq. (3)", "Eqs. (3)-(5)", "Equation (3)".
EQREF = re.compile(r"\b(?:Eqs?\.|Equation)\s*\(\d+[a-z]?\)", re.I)
EQNUM = re.compile(r"\(\d+[a-z]?\)\s*$")
# Markers the translator is allowed (and required) to keep verbatim.
MARKER_OPEN = re.compile(r"\[(?:UNCERTAIN|AMBIGUOUS|NOTE)\b")
# Spans that legitimately stay in the source language inside a translation
# and must not count as untranslated text: citations, figure/table/equation
# references, abbreviations and symbols, file names, versions, units with
# slashes (mg/mL, Pt/C), and bracketed markers / citation numbers.
PROTECTED_SPANS = [
    CITE_BRACKET,
    CITE_AUTHOR, CITE_AUTHOR_YEAR, CITE_NARRATIVE, CITE_NARRATIVE_AMP,
    re.compile(r"\b(?:Eqs?\.|Equation|Fig\.|Figure|Table|Scheme)\s*\(?\d+[A-Za-z]?\)?"),
    re.compile(r"\b[A-Z][A-Z0-9]{1,7}\b"),
    re.compile(r"[A-Za-z0-9_.\-+]*[_.:/][A-Za-z0-9_.\-+/]*"),
    re.compile(r"\[[^\]]*\]"),
]
# Words that may legitimately appear in a target-language translation
# (Latin terms, reference words) and never count towards an untranslated run.
UNTRANSLATED_ALLOW = {"et", "al", "in", "vivo", "vitro", "situ", "ex",
                      "fig", "figure", "table", "eq", "eqs", "vs", "de",
                      "van", "der", "le", "al."}
UNTRANSLATED_RUN = re.compile(r"(?:[A-Za-z]{2,}(?:-[A-Za-z]+)?)(?:\s+[A-Za-z]{2,}(?:-[A-Za-z]+)?){2,}")
CJK = re.compile(r"[\u4e00-\u9fff]")
# Units usable in a number-unit pair check (check 16): the UNITS list
# plus "%". Longest first, so "mV" is tried before "V" and "keV" before
# "eV" -- otherwise "0.12 eV" would match the "V" and miss the "eV".
PAIR_UNITS = sorted(set(UNITS) | {"%"}, key=len, reverse=True)
PAIR_RE = re.compile(
    r"(\d+(?:[.,]\d+)*)\s*(" + "|".join(re.escape(u) for u in PAIR_UNITS)
    + r")(?![A-Za-z])")
NEG_EN = ["not", "no ", "never", "without", "cannot", "can't", "fail",
          "fails", "failed", "absence", "lack", "only", "unless",
          "neither", "nor ", "unable", "insufficient", "does not",
          "do not", "did not", "is not", "are not", "was not", "were not"]


def norm_num(tok):
    return re.sub(r"[\s,]", "", tok).replace("–", "-").replace("—", "-")


def strip_protected(text):
    """Blank out spans that legitimately stay in the source language."""
    out = text
    for pat in PROTECTED_SPANS:
        out = pat.sub(" ", out)
    return out


def check_untranslated(src, tgt, ptype):
    """Flag runs of source-language words left in a translation.

    Only for body paragraphs and captions: references, equations, tables
    and headings legitimately keep source-language text. EN->ZH: three or
    more consecutive plain ASCII words (after protected spans are blanked)
    in a Chinese translation. ZH->EN: a run of 4+ CJK characters left in
    an English translation. Returns a list of flags (never blocking: a
    kept proper name or Latin term can be a legitimate choice).
    """
    if ptype not in ("paragraph", "caption"):
        return []
    if CJK.search(tgt):
        cleaned = strip_protected(tgt)
        for m in UNTRANSLATED_RUN.finditer(cleaned):
            words = [w for w in re.split(r"[\s\-]+", m.group(0))
                     if w.lower() not in UNTRANSLATED_ALLOW]
            if len(words) >= 3:
                return [{"kind": "untranslated-fragment",
                         "token": m.group(0).strip()}]
        return []
    if CJK.search(src):
        runs = re.findall(r"[\u4e00-\u9fff]{4,}", tgt)
        if runs:
            return [{"kind": "untranslated-fragment", "token": runs[0]}]
    return []


def find_number_unit_pairs(text):
    """(number, unit) pairs where a number is directly followed by a
    unit: "0.32 V", "48 mV", "300 °C", "95%". Numbers with no unit
    attached ("1,248 structures", "100 hours") produce no pair and are
    not checked here. The (?![A-Za-z]) guard stops "5 samples" matching
    the "s" unit and "12 hours" matching "h"."""
    return {(norm_num(m.group(1)), m.group(2))
            for m in PAIR_RE.finditer(text)}


def check_marker_balance(tgt):
    """ASCII brackets/parens must balance: an unclosed [UNCERTAIN or
    citation bracket corrupts the audit trail. Full-width Chinese
    brackets are not counted."""
    issues = []
    if tgt.count("[") != tgt.count("]"):
        issues.append({"kind": "marker-unbalanced",
                       "token": f"[ count {tgt.count('[')} != ] count "
                                f"{tgt.count(']')}"})
    if tgt.count("(") != tgt.count(")"):
        issues.append({"kind": "marker-unbalanced",
                       "token": f"( count {tgt.count('(')} != ) count "
                                f"{tgt.count(')')}"})
    return issues


def check_paragraph(src, tgt, glossary_terms, neg_map, ptype="paragraph",
                    glossary_variants=None):
    issues, flags = [], []
    src_nums = [norm_num(t) for t in NUMBER.findall(src)]
    tgt_nums = [norm_num(t) for t in NUMBER.findall(tgt)]
    for n in src_nums:
        if n not in tgt_nums:
            issues.append({"kind": "number-missing", "token": n})
    # Numbers invented in the translation (present in target, absent in
    # source) are flagged, never silently accepted. A number legitimately
    # rendered in target-language words also lands here for human review.
    for n in sorted(set(tgt_nums) - set(src_nums)):
        flags.append({"kind": "number-added", "token": n})
    # Units: only checked when attached to a number in the source
    # (e.g. "300 °C", "12 mg"), so a bare letter such as "A" (ampere)
    # never matches the English article "A".
    for u in UNITS:
        if re.search(r"\d[\d.,]*\s*" + re.escape(u) + r"(?![A-Za-z])", src):
            if u not in tgt:
                issues.append({"kind": "unit-missing", "token": u})
    for m in FIGTAB.finditer(src):
        num = m.group(1)
        # The number must survive WITH its label: verbatim ("Figure 1")
        # or rendered ("图 1", "表 2"). A bare digit somewhere else in
        # the paragraph does not count -- that was the old false pass.
        if m.group(0) in tgt:
            continue
        if re.search(r"(?:Fig\.|Figure|Table|Scheme|\u56fe|\u8868)\s*\(?"
                     + re.escape(num) + r"\)?", tgt, re.I):
            continue
        issues.append({"kind": "figure-table-mismatch",
                       "token": m.group(0)})
    for pat, name in ((CITE_BRACKET, "citation"), (CITE_AUTHOR, "citation"),
                      (CITE_AUTHOR_YEAR, "citation"),
                      (CITE_NARRATIVE, "citation"),
                      (CITE_NARRATIVE_AMP, "citation")):
        for m in pat.finditer(src):
            if m.group(0) not in tgt:
                issues.append({"kind": name + "-missing",
                               "token": m.group(0)})
    # Inline equation references: "Eq. (3)" cited mid-sentence must
    # survive, not just a trailing equation number. Verbatim "Eq. (3)"
    # or the Chinese rendering "式 (3)" / "公式 (3)" both count; what
    # must not happen is the reference disappearing entirely.
    for m in EQREF.finditer(src):
        num = re.search(r"\d+[a-z]?", m.group(0)).group(0)
        ok = (m.group(0) in tgt
              or re.search(r"式\s*\(" + re.escape(num) + r"\)", tgt)
              or re.search(r"公式\s*\(" + re.escape(num) + r"\)", tgt))
        if not ok:
            issues.append({"kind": "equation-reference-missing",
                           "token": m.group(0)})
    # Number-unit pairing (check 16): a number keeps the unit it came
    # with. "0.32 V" rendered as "0.32 mV" keeps every digit and every
    # unit, so the number check and the unit check both pass -- only the
    # pairing sees the swap. Attached to a different unit = blocking;
    # unit present somewhere but detached from its number = flag; unit
    # absent entirely is already a blocking unit-missing issue above,
    # so it is not reported twice here.
    tgt_pairs = find_number_unit_pairs(tgt)
    for num, unit in sorted(find_number_unit_pairs(src)):
        if (num, unit) in tgt_pairs:
            continue
        wrong = sorted({u for (n, u) in tgt_pairs
                        if n == num and u != unit})
        if wrong:
            issues.append({"kind": "unit-attached-to-wrong-number",
                           "token": f"{num} {unit} -> {num} {wrong[0]}"})
        elif unit in tgt:
            flags.append({"kind": "number-unit-pair-missing",
                          "token": f"{num} {unit}"})
    # Reference paragraphs are bibliographic data, copied unchanged
    # (check 18): a translated reference garbles author names and
    # journal titles. Bracketed [NOTE: ...] markers are stripped before
    # comparing, so an added note does not count as a translation.
    if ptype == "reference":
        # Only translator markers are stripped before comparing: the
        # citation bracket itself ("[12]") is part of the reference and
        # must survive. Stripping every "[...]" span would delete it
        # and flag every verbatim reference.
        clean_tgt = re.sub(r"\[(?:UNCERTAIN|AMBIGUOUS|NOTE)\b[^\]]*\]",
                           "", tgt)
        if " ".join(clean_tgt.split()) != " ".join(src.split()):
            flags.append({"kind": "reference-not-verbatim",
                          "token": "reference entry translated instead "
                                   "of copied unchanged"})
    if EQNUM.search(src.strip()) and not EQNUM.search(tgt.strip()):
        issues.append({"kind": "equation-number-missing",
                       "token": EQNUM.search(src.strip()).group(0)})
    # Unbalanced brackets/parens corrupt markers and citations.
    issues.extend(check_marker_balance(tgt))
    for term, trans in glossary_terms:
        # Flexible separators: "nickel-iron catalyst" in the source must
        # match the candidate "nickel iron catalyst" (see term_pattern in
        # glossary.py); a literal space match would count zero and leave
        # the term silently unenforced.
        n_src = len(re.findall(r"[\s\-]+".join(
            re.escape(w) for w in re.split(r"[\s\-]+", term.strip()) if w),
            src, flags=re.I))
        if n_src and tgt.count(trans) < n_src:
            flags.append({"kind": "glossary-inconsistent", "term": term,
                          "translation": trans, "source_occurrences": n_src,
                          "translation_occurrences": tgt.count(trans)})
    # Rejected variants: a term rendered with a translation the glossary
    # explicitly rejected is inconsistent even when the locked rendering
    # is also present (the per-paragraph count check cannot see it).
    for term, variants in (glossary_variants or []):
        for v in variants:
            if v and v in tgt:
                flags.append({"kind": "glossary-variant-used", "term": term,
                              "translation": v})
    for neg in NEG_EN:
        if re.search(r"\b" + re.escape(neg.strip()) + r"\b", src, re.I):
            targets = neg_map.get(neg.strip().lower(), [])
            if targets and not any(t in tgt for t in targets):
                flags.append({"kind": "negation-unverified", "token": neg.strip(),
                              "expected_one_of": targets})
    # Sentence-level completeness: a translation with fewer sentences
    # than its source usually summarised instead of translating. Only
    # applied to body paragraphs and captions, where sentences exist;
    # headings, equations, tables and references have no sentence
    # structure to compare.
    if ptype in ("paragraph", "caption"):
        n_src_sent = count_sentences(src)
        n_tgt_sent = count_sentences(tgt)
        if n_src_sent >= 2 and n_tgt_sent < n_src_sent:
            flags.append({"kind": "sentence-count-drop",
                          "token": f"source {n_src_sent} sentences -> "
                                   f"translation {n_tgt_sent} sentences",
                          "source_sentences": n_src_sent,
                          "translation_sentences": n_tgt_sent})
        if ptype == "paragraph" and len(src) > 120 and len(tgt) < 0.25 * len(src):
            flags.append({"kind": "translation-much-shorter",
                          "token": f"source {len(src)} chars -> "
                                   f"translation {len(tgt)} chars"})
    # Leftover source-language text: a sentence (or phrase) that was
    # never translated, with protected tokens already blanked out.
    flags.extend(check_untranslated(src, tgt, ptype))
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
    glossary_variants = []
    if args.glossary:
        with open(args.glossary, encoding="utf-8") as f:
            g = json.load(f)
        glossary_terms = [(t["term"], t.get("translation", ""))
                          for t in g["terms"] if t.get("translation")]
        glossary_variants = [(t["term"], [v for v in t.get("variants", [])
                                          if v != t.get("translation", "")])
                             for t in g["terms"] if t.get("variants")]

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
    n_sent_drop = n_num_added = n_short = 0
    n_untrans = n_variant = n_eqref = n_marker = 0
    n_unit_wrong = n_pair_missing = n_figtab = n_ref_not_verbatim = 0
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
                                        neg_map, p.get("type", "paragraph"),
                                        glossary_variants)
        n_blocking += len(issues)
        n_flags += len(flags)
        n_sent_drop += sum(1 for f in flags if f["kind"] == "sentence-count-drop")
        n_num_added += sum(1 for f in flags if f["kind"] == "number-added")
        n_short += sum(1 for f in flags if f["kind"] == "translation-much-shorter")
        n_untrans += sum(1 for f in flags if f["kind"] == "untranslated-fragment")
        n_variant += sum(1 for f in flags if f["kind"] == "glossary-variant-used")
        n_eqref += sum(1 for i in issues if i["kind"] == "equation-reference-missing")
        n_marker += sum(1 for i in issues if i["kind"] == "marker-unbalanced")
        n_unit_wrong += sum(1 for i in issues
                            if i["kind"] == "unit-attached-to-wrong-number")
        n_figtab += sum(1 for i in issues
                        if i["kind"] == "figure-table-mismatch")
        n_pair_missing += sum(1 for f in flags
                              if f["kind"] == "number-unit-pair-missing")
        n_ref_not_verbatim += sum(1 for f in flags
                                  if f["kind"] == "reference-not-verbatim")
        report["paragraphs"].append(
            {"id": pid, "page": p.get("page"), "type": p.get("type"),
             "status": "ok" if not issues else "issues",
             "issues": issues, "flags": flags})
    report["summary"] = {"blocking_issues": n_blocking,
                         "non_blocking_flags": n_flags,
                         "missing_paragraphs": len(missing),
                         "sentence_count_drops": n_sent_drop,
                         "numbers_added": n_num_added,
                         "much_shorter_paragraphs": n_short,
                         "untranslated_fragments": n_untrans,
                         "variant_violations": n_variant,
                         "equation_reference_missing": n_eqref,
                         "marker_unbalanced": n_marker,
                         "unit_wrong_attachments": n_unit_wrong,
                         "number_unit_pairs_missing": n_pair_missing,
                         "figure_table_mismatches": n_figtab,
                         "references_not_verbatim": n_ref_not_verbatim,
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
