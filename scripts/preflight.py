#!/usr/bin/env python3
"""Pre-flight check for the literature-translation skill.

Usage:
    python3 preflight.py [--root <submission-dir>]

Run this BEFORE starting a case (SKILL.md Step 0b). It catches setup
problems early -- a missing resource file, a broken JSON map, a
submission that breaks the platform resource limits -- instead of
failing halfway through a translation and wasting the model budget.

Checks (stdlib only):
  * Python >= 3.8.
  * pdftotext present (WARNING only: text input still works without it).
  * Every required skill file exists and is valid UTF-8 text.
  * SKILL.md has a YAML frontmatter block with name and description.
  * resources/glossary-template.json and resources/negation-map.json
    parse as JSON.
  * GITHUB_URL.txt exists and its first line is an https URL.
  * Platform resource limits (task.md): at most 50 text files, each at
    most 500 KB, 2 MB total; no symlinks anywhere in the submission.
  * Every script compiles (py_compile).

Exit 0 = all checks pass (warnings allowed); 1 = any check failed.
"""
import argparse
import json
import os
import shutil
import sys

REQUIRED = [
    "SKILL.md", "README.md", "CHANGELOG.md", "GITHUB_URL.txt",
    "resources/translation-prompt.md",
    "resources/review-checklist.md",
    "resources/backtranslation-checklist.md",
    "resources/glossary-template.json",
    "resources/negation-map.json",
    "scripts/extract_text.py", "scripts/segment.py",
    "scripts/glossary.py", "scripts/verify.py",
    "scripts/assemble_result.py", "scripts/runlog.py",
]
MAX_FILES = 50
MAX_FILE_BYTES = 500 * 1024
MAX_TOTAL_BYTES = 2 * 1024 * 1024


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    args = ap.parse_args()
    root = args.root
    errors, warnings = [], []

    if sys.version_info < (3, 8):
        errors.append(f"Python {sys.version} < 3.8")
    if not shutil.which("pdftotext"):
        warnings.append("pdftotext not found: PDF input will fall back to "
                        "lossy raw-byte recovery (see extract_text.py)")
    for rel in REQUIRED:
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            errors.append(f"missing required file: {rel}")
            continue
        if os.path.islink(p):
            errors.append(f"symlink not allowed: {rel}")
        try:
            with open(p, encoding="utf-8") as f:
                f.read()
        except UnicodeDecodeError:
            errors.append(f"not valid UTF-8 text: {rel}")
        if rel.endswith(".py"):
            # compile() only: py_compile.compile would write a
            # __pycache__/*.pyc into the submission, and a stray bytecode
            # file would break the "text files only" platform rule.
            try:
                with open(p, encoding="utf-8") as f:
                    compile(f.read(), p, "exec")
            except SyntaxError as e:
                errors.append(f"script does not compile: {rel}: {e}")
    skill = os.path.join(root, "SKILL.md")
    if os.path.exists(skill):
        with open(skill, encoding="utf-8") as f:
            head = f.read(400)
        if not head.startswith("---\n") or "name:" not in head \
                or "description:" not in head:
            errors.append("SKILL.md frontmatter missing name/description")
    for rel in ("resources/glossary-template.json",
                "resources/negation-map.json"):
        p = os.path.join(root, rel)
        if os.path.exists(p):
            try:
                with open(p, encoding="utf-8") as f:
                    json.load(f)
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                errors.append(f"invalid JSON: {rel}: {e}")
    gh = os.path.join(root, "GITHUB_URL.txt")
    if os.path.exists(gh):
        with open(gh, encoding="utf-8") as f:
            first = f.readline().strip()
        if not first.startswith("https://"):
            errors.append("GITHUB_URL.txt first line is not an https URL: "
                          f"{first!r}")
    # Platform resource limits over all text files in the submission.
    total, count = 0, 0
    for dirpath, _dirs, files in os.walk(root):
        if ".git" in dirpath:
            continue
        for name in files:
            p = os.path.join(dirpath, name)
            if os.path.islink(p):
                errors.append(f"symlink not allowed: "
                              f"{os.path.relpath(p, root)}")
                continue
            size = os.path.getsize(p)
            count += 1
            total += size
            if size > MAX_FILE_BYTES:
                errors.append(f"file over 500 KB platform limit: "
                              f"{os.path.relpath(p, root)} ({size} bytes)")
    if count > MAX_FILES:
        errors.append(f"{count} files exceeds the 50-file platform limit")
    if total > MAX_TOTAL_BYTES:
        errors.append(f"submission total {total} bytes exceeds the 2 MB "
                      f"platform limit")

    for w in warnings:
        print(f"WARNING: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    print(f"preflight: {count} files, {total} bytes, "
          f"{len(errors)} errors, {len(warnings)} warnings -> {root}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
