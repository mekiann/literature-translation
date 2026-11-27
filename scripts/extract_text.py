#!/usr/bin/env python3
"""Extract source text from a case input file.

Usage:
    python3 extract_text.py --input <file.pdf|file.txt|file.md> --out <source.txt>
    python3 extract_text.py --input <dir> --out <source.txt>   # picks the largest PDF/TXT in dir

Behaviour (stdlib only, no PDF libraries):
  * .txt / .md  -> copied through, one page marker [PAGE 1] prepended.
  * .pdf        -> tries `pdftotext -layout` (poppler, platform resource
                   pdf-text-tool). If pdftotext is missing or fails, falls back
                   to a raw byte scan that recovers printable text streams
                   (lossy, flagged in the header) and exits non-zero only if
                   nothing readable is found.
  * No text layer at all (scanned PDF) -> writes an empty body with a
                   NO_TEXT_LAYER marker and exit code 2, so the caller can
                   route to OCR (platform resource ocr-tool) instead of
                   silently translating nothing.

Output format: plain UTF-8 text. Page breaks are marked as a line
    === PAGE <n> ===
so downstream segmentation can record page provenance per paragraph.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys


def extract_pdf(path, out):
    tool = shutil.which("pdftotext")
    if tool:
        r = subprocess.run([tool, "-layout", "-enc", "UTF-8", path, out],
                           capture_output=True, text=True)
        if r.returncode == 0 and os.path.getsize(out) > 0:
            return "pdftotext -layout"
        # pdftotext ran but produced nothing -> likely scanned PDF
    # Fallback: recover printable ASCII/UTF-8 runs from the raw stream.
    with open(path, "rb") as f:
        data = f.read()
    text = re.sub(rb"[^\x09\x0a\x0d\x20-\x7e\xc0-\xff]+", b"\n", data).decode(
        "utf-8", errors="ignore")
    lines = [ln.strip() for ln in text.splitlines()
             if len(ln.strip()) > 20 and sum(c.isalpha() for c in ln) > 10]
    with open(out, "w", encoding="utf-8") as f:
        f.write("=== PAGE 1 ===\n")
        f.write("\n".join(lines))
        f.write("\n")
    if not lines:
        with open(out, "w", encoding="utf-8") as f:
            f.write("=== PAGE 1 ===\nNO_TEXT_LAYER\n")
        return None
    return "raw-byte-fallback (lossy: pdftotext unavailable or empty output)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    src = args.input
    if os.path.isdir(src):
        cands = [os.path.join(src, f) for f in os.listdir(src)
                 if f.lower().endswith((".pdf", ".txt", ".md"))]
        if not cands:
            print("ERROR: no .pdf/.txt/.md input found in directory", file=sys.stderr)
            return 1
        # Largest file wins, but say so: a large supplement must not
        # silently replace the paper. If the pick looks wrong, pass the
        # file path directly instead of the directory.
        src = max(cands, key=os.path.getsize)
        skipped = sorted(c for c in cands if c != src)
        if skipped:
            print(f"NOTE: picked largest file {src}; skipped: "
                  f"{', '.join(skipped)}", file=sys.stderr)

    method = None
    if src.lower().endswith(".pdf"):
        method = extract_pdf(src, args.out)
        if method is None:
            print("NO_TEXT_LAYER: PDF has no extractable text; route to OCR.",
                  file=sys.stderr)
            return 2
    elif src.lower().endswith((".txt", ".md")):
        with open(src, encoding="utf-8", errors="ignore") as f:
            body = f.read()
        with open(args.out, "w", encoding="utf-8") as f:
            f.write("=== PAGE 1 ===\n")
            f.write(body if body.endswith("\n") else body + "\n")
        method = "plain-text passthrough"
    else:
        print(f"ERROR: unsupported input type: {src}", file=sys.stderr)
        return 1

    n_chars = os.path.getsize(args.out)
    print(f"extracted {n_chars} bytes from {src} via {method}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
