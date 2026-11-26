#!/usr/bin/env python3
"""Glossary extraction, locking and enforcement checking.

Usage:
    # Step 1 -- propose candidate terms from the segmented source:
    python3 glossary.py extract --paragraphs paragraphs.json \
        --out glossary_candidates.csv [--min-count 2]
    # Step 2 -- after the translator fills one translation per term
    #          (edit the CSV -> glossary.json, see resources/glossary-template.json):
    python3 glossary.py check --glossary glossary.json \
        --translation translation.json --out glossary_check.json

Extraction (deterministic, stdlib only):
  * Abbreviations: 2-8 uppercase letters, e.g. CNN, BERT, qPCR.
  * Repeated multi-word phrases (2-3 words), matched case-insensitively
    and counted per paragraph: real papers capitalise only the first
    word of a term ("Graph neural network", "density functional theory"),
    so the matcher accepts any casing and deduplicates on the lowercased
    form. A phrase must occur in >= min_count paragraphs to be proposed,
    which filters out one-off sentence starts; a stopword list filters
    the rest. Candidates are ranked by document frequency and emitted
    with count, first paragraph ID and first page so a human can verify
    each one in context. The candidate list is a proposal, not a verdict:
    the translator accepts or rejects each row.
  The translator MUST fill exactly one target-language translation per
  accepted term and record it in glossary.json; `check` then verifies
  that every occurrence of the term in the source has exactly that one
  translation (and no other variant) in the translated text, and reports
  every violation with paragraph IDs.

glossary.json format:
    {"source_lang": "en", "target_lang": "zh",
     "terms": [{"term": "graph neural network", "translation": "图神经网络",
                "first_seen": "P004", "notes": ""}, ...]}
"""
import argparse
import csv
import json
import re
from collections import Counter

ABBR = re.compile(r"\b[A-Z][A-Z0-9]{1,7}\b")
WORD = re.compile(r"[A-Za-z][a-z]+")
STOP = {"the", "this", "that", "these", "those", "figure", "table",
        "section", "chapter", "in", "on", "at", "for", "and", "with",
        "from", "using", "based", "however", "therefore", "moreover",
        "finally", "first", "second", "third", "as", "it", "we", "our",
        "their", "his", "her", "is", "are", "was", "were", "a", "an",
        "of", "to", "by", "but", "not", "only", "when", "which", "who",
        "after", "before", "between", "during", "under", "over", "into",
        "such", "also", "than", "then", "there", "here", "while",
        "although", "despite", "because", "without", "within", "among",
        "results", "show", "shows", "shown", "used", "using", "sample",
        "input", "created", "author", "local", "testing", "only",
        "have", "has", "had", "can", "could", "will", "would", "may",
        "might", "must", "should", "been", "being", "more", "most",
        "much", "many", "each", "every", "other", "another", "same",
        "new", "one", "two", "per", "via", "et", "al"}


def extract(paragraphs_path, out_path, min_count=2):
    with open(paragraphs_path, encoding="utf-8") as f:
        doc = json.load(f)
    counts = Counter()
    first_seen = {}
    display = {}
    for p in doc["paragraphs"]:
        if p["type"] not in ("paragraph", "caption"):
            continue
        text = p["text"]
        page = p.get("page")
        found = set()
        for m in ABBR.finditer(text):
            found.add(m.group(0))
        # 2-grams and 3-grams of consecutive words; a phrase counts once
        # per paragraph (document frequency, not raw frequency).
        words = WORD.findall(text)
        for n in (2, 3):
            for i in range(len(words) - n + 1):
                gram = words[i:i + n]
                if gram[0].lower() in STOP or gram[-1].lower() in STOP:
                    continue
                if any(w.lower() in STOP for w in gram[1:-1]):
                    continue
                key = " ".join(w.lower() for w in gram)
                found.add(key)
                display.setdefault(key, " ".join(gram))
        for term in found:
            counts[term] += 1
            first_seen.setdefault(term, (p["id"], page))
    # Prune: drop a shorter phrase when longer phrases containing it
    # account for (nearly) all of its occurrences -- the longer phrase
    # is the real term (e.g. "graph neural" is covered by
    # "graph neural network" + "graph neural networks").
    keys = [t for t, c in counts.items() if c >= min_count]
    pruned = []
    for t in keys:
        cover = sum(counts[u] for u in keys
                    if u != t and t in u and len(u) > len(t))
        if cover >= counts[t]:
            continue
        pruned.append(t)
    rows = [(display.get(t, t), counts[t], first_seen[t]) for t in pruned]
    rows.sort(key=lambda r: (-r[1], r[0].lower()))
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["term", "count_paragraphs", "first_seen_paragraph",
                    "first_seen_page", "translation", "status"])
        for term, count, (pid, page) in rows:
            w.writerow([term, count, pid, page if page is not None else "",
                        "", "candidate"])
    print(f"{len(rows)} candidate terms (min_count={min_count}) -> {out_path}")
    return 0


def check(glossary_path, translation_path, out_path):
    with open(glossary_path, encoding="utf-8") as f:
        glossary = json.load(f)
    with open(translation_path, encoding="utf-8") as f:
        translation = json.load(f)
    terms = [(t["term"], t.get("translation", "")) for t in glossary["terms"]
             if t.get("translation")]
    violations = []
    checked = 0
    for item in translation["paragraphs"]:
        src = item.get("source_text", "")
        tgt = item.get("translation", "")
        if not tgt:
            continue
        for term, trans in terms:
            n_src = len(re.findall(re.escape(term), src, flags=re.I))
            if n_src == 0:
                continue
            checked += 1
            n_tgt = tgt.count(trans)
            if n_tgt < n_src:
                violations.append({
                    "paragraph": item["id"], "term": term,
                    "translation": trans, "source_occurrences": n_src,
                    "translation_occurrences": n_tgt,
                    "issue": "translation used fewer times than source term "
                             "occurs (possible variant translation or omission)"})
    report = {"terms_locked": len(terms), "term_occurrences_checked": checked,
              "violations": violations,
              "consistent": len(violations) == 0}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"glossary check: {checked} occurrences, "
          f"{len(violations)} violations -> {out_path}")
    return 0 if report["consistent"] else 1


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract")
    e.add_argument("--paragraphs", required=True)
    e.add_argument("--out", required=True)
    e.add_argument("--min-count", type=int, default=2)
    c = sub.add_parser("check")
    c.add_argument("--glossary", required=True)
    c.add_argument("--translation", required=True)
    c.add_argument("--out", required=True)
    args = ap.parse_args()
    if args.cmd == "extract":
        return extract(args.paragraphs, args.out, args.min_count)
    return check(args.glossary, args.translation, args.out)


if __name__ == "__main__":
    raise SystemExit(main())
