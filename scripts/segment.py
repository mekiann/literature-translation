#!/usr/bin/env python3
"""Segment extracted source text into numbered, traceable paragraphs.

Usage:
    python3 segment.py --input source.txt --out paragraphs.json

Rules (deterministic, stdlib only):
  * Page markers `=== PAGE n ===` are consumed; every paragraph records
    its page number(s).
  * Blank lines separate paragraphs. A line ending in a hyphen is joined
    to the next line (de-hyphenation); a line that does NOT end in
    sentence-final punctuation and whose next line starts lowercase is
    joined as a continuation (cross-page / cross-column / wrapped-line
    join) -- this is the main defence against dropped or split paragraphs.
  * Each paragraph gets a stable ID: P001, P002, ... in source order.
  * Type classification (heuristic, recorded, never silently dropped):
      heading   -- short line, no final period, next line is a paragraph
      caption   -- starts with Fig./Figure/Table/Figure-number (EN or ZH)
      table     -- two or more digit groups separated by wide (>=3 space)
                   column gaps, as `pdftotext -layout` renders tables
      equation  -- contains '=' with math symbols and few words, or (n) number
      reference -- inside a References section, or starts with [n]
      paragraph -- default
  * A JSON manifest records counts by type and any paragraph whose text
    looks truncated (ends mid-sentence at a page boundary), so the
    translator can flag it rather than invent an ending.

Output: paragraphs.json
    {"source_file": ..., "paragraphs": [
        {"id": "P001", "page": 1, "pages": [1], "type": "paragraph",
         "section": "Abstract", "text": "...", "sentences": [...],
         "flags": []}, ...],
     "stats": {...}}
"""
import argparse
import json
import re

SENT_END = re.compile(r"[.!?\u3002\uff01\uff1f\u2026][\"'\u201d\u2019\uff09)]?\s*$")
CAPTION = re.compile(r"^(Fig\.|Figure|Table|Scheme|Algorithm)\b", re.I)
CAPTION_ZH = re.compile(r"^(\u56fe|\u8868)\s*\d+")
# A table row from `pdftotext -layout` keeps its columns apart with wide
# gaps: a digit group, then 3+ spaces, then another cell. Two or more
# such gaps in one block mark it as a table, not prose.
TABLE_GAP = re.compile(r"\d[\d.,]*\s{3,}\S")
REF_START = re.compile(r"^\[\d+\]\s")
ABBR = ("et al.", "e.g.", "i.e.", "Fig.", "Eq.", "Dr.", "Prof.", "vs.",
        "No.", "pp.", "al.")


def split_sentences(text):
    """Split into sentences, EN- and ZH-aware.

    Splits after a terminal mark (English . ! ? or Chinese 。！？…) even
    when no space follows -- Chinese sentences end in 。 with no following
    space, so requiring whitespace would leave a whole Chinese paragraph
    as one "sentence". Fragments ending in a known abbreviation
    (et al., Fig.) are re-joined, as are fragments cut by a file
    extension (extract_text.py splits after the dot). Mirrors the
    counting logic in verify.py so the two scripts agree on sentence
    counts.
    """
    parts = re.split(r"(?<=[.!?\u2026\u3002\uff01\uff1f])(?![0-9])",
                     text.strip())
    out, buf = [], ""
    for i, p in enumerate(parts):
        buf = (buf + p).strip() if buf else p.strip()
        if not buf:
            continue
        nxt = parts[i + 1].strip() if i + 1 < len(parts) else ""
        if nxt and re.match(r"^(?:py|md|json|txt|csv|js|ts|html|pdf|xml|"
                            r"yml|yaml)\b", nxt):
            continue
        if any(buf.endswith(a) for a in ABBR):
            continue
        out.append(buf)
        buf = ""
    if buf:
        out.append(buf)
    return [s for s in out if s.strip()]


# A section heading is a line that STARTS with a section word (optionally
# numbered: "2. Methods", "3.1 Results"). The old substring test matched
# any line containing the word, so a short body sentence such as "The
# results confirm the trend." was split out as a heading paragraph.
SEC_HEAD = re.compile(
    r"^(\d+(\.\d+)*\.?\s*)?(abstract|introduction|methods?|results?|"
    r"discussion|conclusions?|references?|acknowledgements?|appendix|"
    r"background|related work|"
    r"\u6458\u8981|\u5f15\u8a00|\u65b9\u6cd5|\u7ed3\u679c|\u8ba8\u8bba|"
    r"\u7ed3\u8bba|\u53c2\u8003\u6587\u732e)\b", re.I)


def classify(text, in_references):
    if in_references or REF_START.match(text):
        return "reference"
    if CAPTION.match(text) or CAPTION_ZH.match(text):
        return "caption"
    if len(TABLE_GAP.findall(text)) >= 2:
        return "table"
    if "=" in text and len(text.split()) <= 25 and re.search(r"[+\-*/^_(){}\[\]\\]", text):
        return "equation"
    if (len(text) <= 90 and not SENT_END.search(text)
            and not text.endswith(",") and len(text.split()) <= 12):
        return "heading"
    return "paragraph"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.input, encoding="utf-8") as f:
        raw_lines = f.read().splitlines()

    # Attach page numbers to lines, then join wrapped lines.
    page = 1
    tagged = []
    for ln in raw_lines:
        m = re.match(r"^=== PAGE (\d+) ===$", ln.strip())
        if m:
            page = int(m.group(1))
            continue
        tagged.append((page, ln.rstrip()))

    joined = []
    i = 0
    while i < len(tagged):
        pg, ln = tagged[i]
        if not ln.strip():
            joined.append((pg, ""))
            i += 1
            continue
        # Join continuation lines: hyphen break, or no sentence end and
        # next line starts lowercase / with a digit or '('.
        while i + 1 < len(tagged):
            npg, nln = tagged[i + 1]
            if not nln.strip():
                break
            if ln.rstrip().endswith("-"):
                ln = ln.rstrip()[:-1] + nln.strip()
                pg = npg if npg != pg else pg
                i += 1
                continue
            if (not SENT_END.search(ln.rstrip())
                    and re.match(r"^[a-z0-9\(\[]", nln.strip())
                    and not CAPTION.match(nln.strip())
                    and not REF_START.match(nln.strip())):
                ln = ln.rstrip() + " " + nln.strip()
                i += 1
                continue
            break
        joined.append((pg, ln.strip()))
        i += 1

    paragraphs, section, in_refs = [], "unknown", False
    buf, buf_pages = [], []
    def flush():
        nonlocal buf, buf_pages
        if not buf:
            return
        text = " ".join(buf)
        paragraphs.append({"page": buf_pages[0], "pages": sorted(set(buf_pages)),
                           "section": section, "text": text,
                           "type": classify(text, in_refs), "flags": []})
        buf, buf_pages = [], []

    for pg, ln in joined:
        if not ln.strip():
            flush()
            continue
        low = ln.strip().lower()
        if SEC_HEAD.match(ln.strip()) and len(ln.strip()) <= 60:
            flush()
            section = ln.strip()
            if "reference" in low or "\u53c2\u8003\u6587\u732e" in ln:
                in_refs = True
            paragraphs.append({"page": pg, "pages": [pg], "section": section,
                               "text": ln.strip(), "type": "heading",
                               "flags": []})
            continue
        buf.append(ln.strip())
        buf_pages.append(pg)
    flush()

    for idx, p in enumerate(paragraphs, start=1):
        p["id"] = f"P{idx:03d}"
        p["sentences"] = split_sentences(p["text"]) if p["type"] in (
            "paragraph", "caption") else [p["text"]]
        if p["type"] == "table":
            p["flags"].append("table block: translate cell by cell, keep "
                              "the column order and every number; do not "
                              "turn the table into prose")
        if p["type"] == "paragraph" and not SENT_END.search(p["text"]):
            p["flags"].append("ends-mid-sentence: possible truncation at "
                              "page/column boundary; do not invent an ending")
        if p["text"] == "NO_TEXT_LAYER":
            p["flags"].append("no-text-layer")
    # Reorder keys for readability (assign back into the list: rebinding
    # the loop variable alone would leave the stored dicts unchanged).
    for idx, p in enumerate(paragraphs):
        paragraphs[idx] = dict(sorted(p.items(), key=lambda kv: ["id", "page", "pages",
                     "section", "type", "text", "sentences", "flags"].index(kv[0])
                     if kv[0] in ["id", "page", "pages", "section", "type",
                                  "text", "sentences", "flags"] else 99))

    stats = {"total": len(paragraphs)}
    for p in paragraphs:
        stats[p["type"]] = stats.get(p["type"], 0) + 1
    stats["flagged"] = sum(1 for p in paragraphs if p["flags"])
    doc = {"source_file": args.input, "paragraphs": paragraphs, "stats": stats}
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
    print(f"{stats['total']} paragraphs "
          f"({stats.get('paragraph', 0)} body, {stats.get('heading', 0)} headings, "
          f"{stats.get('caption', 0)} captions, {stats.get('table', 0)} tables, "
          f"{stats.get('equation', 0)} equations, "
          f"{stats.get('reference', 0)} references), {stats['flagged']} flagged -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
