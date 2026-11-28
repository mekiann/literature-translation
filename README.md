# Literature Translation Skill — Usage & Method

**Challenge:** Bohrium 北化分站赛, Period 1 — `product-arena-01-5a9928c1`
文献翻译 (Literature Translation). Scoring is human-review-only.

## What this skill does

A glossary-driven, paragraph-aligned translation workflow for scientific
papers. It targets the four failure modes in the task statement:

| Problem | How the skill addresses it |
|---|---|
| 术语稳 (terminology) | Terms are extracted from the source, locked to exactly one translation in `glossary.json`, and enforced by two independent checks (`glossary.py check`, `verify.py`). The glossary is executed, not just written in a prompt. |
| 段落全 (paragraph completeness) | The source is segmented into numbered paragraphs (`P001…`) with page/section provenance; the translation must contain every ID exactly once, and `verify.py` fails otherwise. Cross-page/column joins are handled in the segmenter. |
| 关系准 (relations) | The translation prompt has explicit rules for pronoun referents, negation/qualifier scope, causal vs concessive connectives, and verbatim protection of numbers, units, formulas, figure/table numbers and citations. `verify.py` checks all of those tokens mechanically. New in v1.3: a number must keep the unit it came with (0.32 V, never 0.32 mV), and a figure/table number must survive with its label — both were invisible to every earlier check. |
| 可核验 (verifiability) | Every translated paragraph carries its source text, a one-sentence rationale, and explicit `[UNCERTAIN]`/`[AMBIGUOUS]` markers. Verification output and a human-confirmation list are part of the deliverables. New in v1.1: a second-pass review (`resources/review-checklist.md`) re-reads every translation against its source for meaning — sentence coverage, referents, negation scope, connective direction — and records findings in `review_report.json`; `verify.py` also flags dropped sentences, invented numbers and suspiciously short paragraphs. New in v1.2: the verifier also catches leftover source-language text, dropped inline equation references, expanded citation forms, unclosed markers and rejected glossary variants; a back-translation spot-check (`resources/backtranslation-checklist.md`) round-trips the riskiest paragraphs; `scripts/preflight.py` catches setup errors before any model budget is spent. New in v1.3: reference-list paragraphs are codified as copied verbatim (previously only implicit); a run log (`scripts/runlog.py`) records model calls, verify iterations and elapsed time per run, so the efficiency claim is a computed metric instead of prose. |

## Files in this submission

| File | Role |
|---|---|
| `SKILL.md` | The skill itself: workflow, rules, dependencies, limits, self-check. |
| `scripts/extract_text.py` | PDF/text → `source.txt` with `=== PAGE n ===` markers (`pdftotext -layout`, stdlib fallback). |
| `scripts/preflight.py` | New in v1.2: pre-run check — Python version, `pdftotext` presence, required files, SKILL.md frontmatter, JSON resources, GITHUB_URL.txt, script compilation, platform file/size limits. |
| `scripts/segment.py` | `source.txt` → `paragraphs.json` (IDs, pages, sections, types, sentences, flags). |
| `scripts/glossary.py` | `extract`: candidate terms → CSV (phrases, single-word terms, table headers). `check`: locked-glossary enforcement against a translation, including rejected `variants`. |
| `scripts/verify.py` | Coverage / numbers / numbers-added / sentence-count / much-shorter / units / number–unit pairing / formulas / equation references / figures-tables (with label) / citations (bracket, author-year, narrative) / negation / glossary consistency / glossary variants / marker balance / untranslated fragments / reference-verbatim → `verification_report.json` + `human_confirmation_list.md`. |
| `scripts/runlog.py` | New in v1.3: append-only run log — `init` / `record` / `summary`; one timestamped record per workflow step with the model calls it used (the efficiency evidence for `result.json` metrics). |
| `scripts/assemble_result.py` | Assembles `result.json` from the work artifacts, including a computed `metrics` block; never invents counts or status. New in v1.3: `--run-log` adds model calls, verify runs, elapsed seconds and paragraphs per model call. |
| `resources/translation-prompt.md` | Per-paragraph translation prompt template + batching rule. |
| `resources/review-checklist.md` | Second-pass review checklist + prompt (Step 5b): sentence coverage, referents, negation scope, connective direction, cross-document term consistency, untranslated fragments, marker balance. |
| `resources/backtranslation-checklist.md` | New in v1.2: back-translation spot-check (Step 5c) — round-trip up to 3 high-risk paragraphs and compare protected tokens. |
| `resources/glossary-template.json` | Shape of the locked `glossary.json` (now with an optional `variants` list of rejected renderings). |
| `resources/negation-map.json` | EN negation/qualifier words → ZH counterparts used by `verify.py`. |
| `CHANGELOG.md` | Version history (v1.0 → v1.1 → v1.2). |
| `GITHUB_URL.txt` | Public link to this work: https://github.com/mekiann/literature-translation (line 2: `SKILL.md`). |
| `examples/sample-source.txt` | SAMPLE input created by the author for local testing (not a real paper, not an official case). |
| `examples/sample-source-2.txt` | New in v1.2: second SAMPLE input exercising the paths sample 1 never touches — a table block, an equation, a figure caption, an already-Chinese paragraph, and a short body sentence containing a section word ("The results confirm the trend."). |
| `examples/sample-source-3.txt` | New in v1.3: third SAMPLE input exercising the paths samples 1–2 never touch — two close values with different units in one paragraph (0.32 V vs 48 mV), a figure reference whose digit also appears as an unrelated count, a table whose header carries the units, and a two-entry reference list. |
| `examples/minimal-example.md` | One minimal call example with labelled EXAMPLE output. |
| `examples/sample-outputs/` | Outputs of the local test run on sample 1 (labelled SAMPLE). |
| `examples/sample-outputs-2/` | New in v1.2: outputs of the local test run on sample 2 (labelled SAMPLE), including `backtranslation_report.json`. |
| `examples/sample-outputs-3/` | New in v1.3: result artifacts of the local test run on sample 3 (labelled SAMPLE), including `run_log.json`. Only the 8 result artifacts are kept here — `paragraphs.json`, `glossary_candidates.csv`, `translation.md` and `human_confirmation_list.md` are regenerable intermediates left in the work dir, because the submission is at the platform's 50-file limit. |

## How to run it on a case (exact steps)

Work under `/app/work/`, deliver under `/app/output/`. The skill is
installed under `/skills/weekly-skill`; script paths below are relative
to the skill directory.

```bash
# 0. Discover the input
cat /input/case.json          # record case_id; find the source material
cat task.md
#    New in v1.3: start the run log now (one record per step, with the
#    model calls each step used — the efficiency evidence):
python3 scripts/runlog.py init --case <case_id> --out /app/work/run_log.json

# 0b. Preflight (new in v1.2) — fix setup errors before spending budget
python3 scripts/preflight.py
#    exit 1 = fix the listed errors first; exit 0 = go.

# 1. Extract
python3 scripts/extract_text.py --input <source.pdf|source.txt> \
    --out /app/work/source.txt
#    exit 2 = NO_TEXT_LAYER: route to OCR if available, else partial.

# 2. Segment
python3 scripts/segment.py --input /app/work/source.txt \
    --out /app/work/paragraphs.json

# 3. Glossary candidates, then lock one translation per accepted term
python3 scripts/glossary.py extract --paragraphs /app/work/paragraphs.json \
    --out /app/work/glossary_candidates.csv --min-count 2
#    Review the CSV in context; write /app/work/glossary.json from
#    resources/glossary-template.json (exactly one translation per term).

# 4. Translate paragraph by paragraph, in source order, max 5 per model
#    call, following resources/translation-prompt.md. Append each batch
#    to /app/work/translation.json immediately.
#    translation.json entries: {"id", "source_text", "translation",
#    "uncertain": [], "rationale": "..."}
#    New in v1.3: record the step when it is done:
python3 scripts/runlog.py record --log /app/work/run_log.json \
    --step translate --model-calls <batches used> --note "..."

# 5. Verify and fix (repeat until PASS or honestly partial)
python3 scripts/verify.py --paragraphs /app/work/paragraphs.json \
    --translation /app/work/translation.json \
    --glossary /app/work/glossary.json \
    --out /app/work/verification_report.json \
    --human-list /app/work/human_confirmation_list.md
python3 scripts/glossary.py check --glossary /app/work/glossary.json \
    --translation /app/work/translation.json \
    --out /app/work/glossary_check.json
#    verify exit 0 = PASS, 1 = blocking issues, 2 = flags only.
#    New in v1.1: sentence-count-drop, number-added and much-shorter
#    flags — confirm or fix each one in the review pass, never ignore.
#    New in v1.3: record every verify.py run in the run log (it counts
#    the verify iterations):
python3 scripts/runlog.py record --log /app/work/run_log.json \
    --step verify --model-calls 0 --note "verify.py run N: <verdict>"

# 5b. Second-pass review (mandatory; see resources/review-checklist.md)
#    Re-read every translation against its source in batches of <= 5
#    paragraphs; write findings to /app/work/review_report.json as you
#    go. Fix every blocking finding, re-run verify + glossary check.
#    New in v1.3: record the review and back-translation steps too:
python3 scripts/runlog.py record --log /app/work/run_log.json \
    --step review --model-calls <batches used> --note "..."
#    (and after the back-translation spot-check: --step backtranslation)

# 5c. Back-translation spot-check (new in v1.2, mandatory; see
#    resources/backtranslation-checklist.md) — at most 3 paragraphs with
#    the most numbers/negations, translated back without looking at the
#    source; compare protected tokens. Write findings to
#    /app/work/backtranslation_report.json. Fix mismatches in the forward
#    translation, then re-run verify + glossary check.

# 6. Bilingual document + result
#    Write /app/output/translation.md (## P001 headings, source in a quote
#    block, then the translation, then any [UNCERTAIN] notes).
#    Copy translation.json, glossary.json, verification_report.json,
#    glossary_check.json, review_report.json, backtranslation_report.json,
#    run_log.json, human_confirmation_list.md to /app/output/.
python3 scripts/assemble_result.py --case /input/case.json \
    --paragraphs /app/work/paragraphs.json \
    --translation /app/work/translation.json \
    --glossary /app/work/glossary.json \
    --verification /app/work/verification_report.json \
    --glossary-check /app/work/glossary_check.json \
    --review /app/work/review_report.json \
    --backtranslation /app/work/backtranslation_report.json \
    --run-log /app/work/run_log.json \
    --out /app/output/result.json
#    New in v1.3: record the assemble step, then run assemble_result.py
#    once more, so result.json metrics include the final run-log record:
python3 scripts/runlog.py record --log /app/work/run_log.json \
    --step assemble --model-calls 0 --note "..."
python3 scripts/assemble_result.py --case /input/case.json \
    --paragraphs /app/work/paragraphs.json \
    --translation /app/work/translation.json \
    --glossary /app/work/glossary.json \
    --verification /app/work/verification_report.json \
    --glossary-check /app/work/glossary_check.json \
    --review /app/work/review_report.json \
    --backtranslation /app/work/backtranslation_report.json \
    --run-log /app/work/run_log.json \
    --out /app/output/result.json
```

`result.json` fields: `case_id`, `status` (`completed` | `partial` |
`failed`), `task`, `source_lang`, `target_lang`, `translation`,
`glossary`, `evidence` (source stats, verification summary, source
files), `metrics` (coverage rate, verification verdict and flag counts
including wrong unit attachments, missing number–unit pairs,
figure/table mismatches and non-verbatim references, glossary
consistency rate, review findings, back-translation counts, and — new
in v1.3, from `--run-log` — model calls, verify runs, elapsed seconds
and paragraphs per model call — computed from the artifacts,
never asserted), `uncertainty` (one entry per flagged paragraph),
`limitations`, `outputs` (filenames). `assemble_result.py` forces
`partial` whenever an artifact is missing or verification did not PASS.

## Reusing this skill for a new discipline

The workflow is discipline-agnostic; only three resources carry
domain knowledge, and all three are plain text:

1. **`resources/glossary-template.json`** — the shape of the locked
   glossary. No change needed for a new field; just fill it from the
   new paper's own terms.
2. **`resources/negation-map.json`** — the EN→ZH negation/qualifier
   map used by `verify.py`. For a new language pair, replace the target
   words and set `source_lang` / `target_lang` in the glossary; the
   verifier reads the map at runtime and warns if it is missing.
3. **`resources/translation-prompt.md`** — the per-paragraph prompt.
   Only the worked examples (numbers, units, citation styles) assume a
   natural-science paper; for a humanities or clinical text, keep the
   rules and swap the examples.

Scripts, prompts and checklists need no code change for a new paper:
`glossary.py extract` proposes terms from the paper itself, the review
checklist is language-pair agnostic, and `verify.py` checks tokens, not
domain content. The sample in `examples/` can be replaced with a short
excerpt from the new field to smoke-test the pipeline before a real run.

## Dependencies and fallbacks

- **Python 3 stdlib only** for all scripts — no pip packages, no PDF
  libraries. Verified on the dev VM: Python 3.12.3, Node v24.22.1.
- **PDF text:** `pdftotext -layout` (poppler 24.02.0 on the dev VM;
  platform resource `pdf-text-tool`). If absent or the PDF has no text
  layer, `extract_text.py` falls back to a flagged raw-byte recovery
  and exits 2 — route to OCR (`ocr-tool`) or record an honest `partial`.
- **Not required:** LaTeX, pandoc, tesseract, ghostscript, Python PDF
  libraries — none are present on the dev VM and none are needed. The
  outputs are JSON + Markdown, so no compilation step exists.
- **Negation map** (`resources/negation-map.json`): if missing, `verify.py`
  warns and skips the negation check; all other checks still run.

## Local test (what was actually run)

Sample 1: `examples/sample-source.txt` — an 11-paragraph invented
excerpt written by the author (title, abstract, introduction, methods,
references; contains repeated terms, numbers, units, a figure/table
reference, a citation, an equation number and negations). It is
labelled SAMPLE everywhere and is **not** an official case.

Commands run (2026-11-27, dev VM, skill v1.1; re-run 2026-11-28 with
the v1.2 scripts as a regression check — identical segmentation, still
PASS with 0 flags):

```bash
python3 scripts/extract_text.py --input examples/sample-source.txt --out /tmp/lt-test/source.txt
# -> extracted 1743 bytes via plain-text passthrough
python3 scripts/segment.py --input /tmp/lt-test/source.txt --out /tmp/lt-test/paragraphs.json
# -> 11 paragraphs (5 body, 5 headings, 0 captions, 0 tables, 0 equations, 1 references), 0 flagged
python3 scripts/glossary.py extract --paragraphs /tmp/lt-test/paragraphs.json \
    --out /tmp/lt-test/glossary_candidates.csv --min-count 2
# -> 4 candidate terms: graph neural network (3), catalyst screening (2),
#    density functional theory (2), Graph neural networks (2)
python3 scripts/verify.py --paragraphs /tmp/lt-test/paragraphs.json \
    --translation /tmp/lt-test/translation.json --glossary /tmp/lt-test/glossary.json \
    --out /tmp/lt-test/verification_report.json \
    --human-list /tmp/lt-test/human_confirmation_list.md
# -> verify: PASS -- 0 blocking issues, 0 flags, 0 missing paragraphs
#    (new v1.1 checks: 0 sentence-count drops, 0 numbers added,
#     0 much-shorter paragraphs — no false positives on the sample)
python3 scripts/glossary.py check --glossary /tmp/lt-test/glossary.json \
    --translation /tmp/lt-test/translation.json --out /tmp/lt-test/glossary_check.json
# -> glossary check: 10 occurrences, 0 violations
# Review pass (resources/review-checklist.md, all 11 paragraphs read
# against their source): 0 findings, 0 open -> /tmp/lt-test/review_report.json
python3 scripts/assemble_result.py --case /tmp/lt-test/case.json \
    --paragraphs /tmp/lt-test/paragraphs.json --translation /tmp/lt-test/translation.json \
    --glossary /tmp/lt-test/glossary.json --verification /tmp/lt-test/verification_report.json \
    --glossary-check /tmp/lt-test/glossary_check.json --review /tmp/lt-test/review_report.json \
    --out /tmp/lt-test/result.json
# -> result.json: case SAMPLE-local-test, status completed, 11 translated paragraphs, 0 limitations
#    metrics: coverage_rate 1.0, verification PASS, glossary_consistency_rate 1.0,
#    review_findings_total 0, review_findings_open 0
```

Negative test (same commands, deliberately corrupted translation:
`0.12 eV` → `0.13 eV`, two sentences dropped from P006, an invented
`42` added to P009):

```text
verify: FAIL -- 2 blocking issues, 8 flags, 0 missing paragraphs
P004 number-missing 0.12; number-added 0.13
P006 number-missing 1248; sentence-count-drop (4 -> 2 sentences);
     translation-much-shorter (390 -> 47 chars); glossary-inconsistent;
     3 negation-unverified flags
P009 number-added 42
```

The verifier catches exactly the injected errors, including the three
new v1.1 checks: the dropped sentences, the invented number, and the
changed number (flagged both as missing and as added). The two bugs
found during v1.0 testing were fixed in the scripts: the unit check
matched the English article "A" as the ampere unit (now units are only
checked when attached to a number), and the first glossary extractor
only matched fully Title-Case phrases (now it uses case-insensitive
2–3-gram document frequency with substring pruning). The v1.1
segmenter fix (key-reorder loop that rebound the loop variable instead
of writing back) was verified by the re-run above: `paragraphs.json`
keys now come out in the intended order with identical content.

## Local test 2 — sample 2 (v1.2, 2026-11-28)

Sample 2: `examples/sample-source-2.txt` — a 16-paragraph invented
excerpt written by the author for the paths sample 1 never exercises:
a table block, an equation paragraph, a figure caption, a paragraph
already written in the target language, a short body sentence that
contains a section word ("The results confirm the trend."), a narrative
citation (`Wang & Li (2022)`), an author-year citation (`(Chen, 2020)`),
an inline equation reference (`Eq. (2)`), and an ambiguous pronoun
(`it` = the catalyst or the reference electrode). Labelled SAMPLE
everywhere; **not** an official case.

Commands run (2026-11-28, dev VM, skill v1.2; work dir
`~/workspace/bohrium/lt-work-2/`, outputs copied to
`examples/sample-outputs-2/`):

```bash
python3 scripts/preflight.py --root <submission-dir>
# -> preflight: 33 files, 210142 bytes, 0 errors, 0 warnings
python3 scripts/extract_text.py --input examples/sample-source-2.txt --out work/source.txt
# -> extracted 1998 bytes via plain-text passthrough
python3 scripts/segment.py --input work/source.txt --out work/paragraphs.json
# -> 16 paragraphs (6 body, 5 headings, 1 captions, 1 tables, 1 equations,
#    2 references), 1 flagged (the table block, informational)
#    "The results confirm the trend." is type paragraph, not heading
#    (v1.2 section-heading fix); the two-sentence Chinese paragraph
#    counts 2 sentences (v1.2 ZH sentence-split fix); the disclaimer
#    counts 3 sentences, not 7 (v1.2 file-extension fix).
python3 scripts/glossary.py extract --paragraphs work/paragraphs.json \
    --out work/glossary_candidates.csv --min-count 2
# -> 6 candidate terms: catalyst (5), overpotential (3), Tafel slope (3),
#    nickel iron catalyst (2), oxygen evolution reaction (2),
#    water splitting (2) — the single-word key terms "catalyst" and
#    "overpotential" are proposed only by the v1.2 extractor (v1.1
#    proposed 4 terms and missed both).
# Glossary locked by hand from the candidates (7 terms, incl. the
# manually added single-occurrence "reference electrode" and the rejected
# variants 析氧反应 for "oxygen evolution reaction" and 超电势 for
# "overpotential"); translation done paragraph by paragraph per the skill.
python3 scripts/verify.py --paragraphs work/paragraphs.json \
    --translation work/translation.json --glossary work/glossary.json \
    --out work/verification_report.json \
    --human-list work/human_confirmation_list.md
# -> verify: PASS -- 0 blocking issues, 0 flags, 0 missing paragraphs
#    (new v1.2 checks: 0 untranslated fragments, 0 variant violations,
#     0 equation-reference-missing, 0 marker-unbalanced — no false
#     positives on the sample)
python3 scripts/glossary.py check --glossary work/glossary.json \
    --translation work/translation.json --out work/glossary_check.json
# -> glossary check: 21 occurrences, 0 violations
# Review pass (resources/review-checklist.md, all 16 paragraphs):
# 1 finding (flag, fixed): the ambiguous "it" in P011 is kept as 它 with
# an [AMBIGUOUS] marker instead of being resolved by guessing.
# Back-translation spot-check (resources/backtranslation-checklist.md,
# P004 + P007, the two paragraphs with the most numbers/negations):
# 0 mismatches.
python3 scripts/assemble_result.py --case work/case.json \
    --paragraphs work/paragraphs.json --translation work/translation.json \
    --glossary work/glossary.json --verification work/verification_report.json \
    --glossary-check work/glossary_check.json --review work/review_report.json \
    --backtranslation work/backtranslation_report.json \
    --out work/result.json
# -> result.json: case SAMPLE-2-local-test, status completed, 16 translated paragraphs, 0 limitations
#    metrics: coverage_rate 1.0, verification PASS, glossary_consistency_rate 1.0,
#    review_findings_total 1, review_findings_open 0, backtranslation_checked 2,
#    backtranslation_token_mismatches 0
```

Negative test 2 (same commands, deliberately corrupted translation:
rejected variant `超电势` used once in P004, `(Chen, 2020)` dropped
from P007, `Eq. (2)` dropped from P007, a leftover English sentence
added to P008, the `[AMBIGUOUS` marker left unclosed in P011, `0.45`
→ `0.46` in the P009 table):

```text
verify: FAIL -- 5 blocking issues, 4 flags, 0 missing paragraphs
P004 glossary-inconsistent overpotential; glossary-variant-used overpotential
P007 number-missing 2020; citation-missing (Chen, 2020);
     equation-reference-missing Eq. (2)
P008 untranslated-fragment The curves look
P009 number-missing 0.45; number-added 0.46
P011 marker-unbalanced [ count 1 != ] count 0
glossary check: 21 occurrences, 2 violations
```

The verifier catches exactly the injected errors, including all five
new v1.2 checks: the rejected variant, the dropped author-year
citation, the dropped inline equation reference, the leftover English
sentence, and the unclosed marker. (The corrupt-test files live in the
work dir, not in the submission.)

## Local test 3 — sample 3 (v1.3, 2026-11-29)

Sample 3: `examples/sample-source-3.txt` — a 14-paragraph invented
excerpt written by the author for the paths samples 1–2 never exercise:
two close values with different units in one paragraph (0.32 V vs
48 mV dec-1), a figure reference whose digit also appears as an
unrelated count ("Figure 2" + "2 commercial catalysts"), a table whose
header carries the units, and a two-entry reference list. Labelled
SAMPLE everywhere; **not** an official case.

Commands run (2026-11-29, dev VM, skill v1.3; work dir
`~/workspace/bohrium/lt-work-3/`, result artifacts copied to
`examples/sample-outputs-3/`):

```bash
python3 scripts/runlog.py init --case SAMPLE-3-local-test --out work/run_log.json
# -> run log started for case SAMPLE-3-local-test
python3 scripts/preflight.py --root <submission-dir>
# -> preflight: 42 files, 252599 bytes, 0 errors, 0 warnings
python3 scripts/extract_text.py --input examples/sample-source-3.txt --out work/source.txt
# -> extracted 1689 bytes via plain-text passthrough
python3 scripts/segment.py --input work/source.txt --out work/paragraphs.json
# -> 14 paragraphs (4 body, 5 headings, 1 captions, 1 tables, 1 equations,
#    2 references), 1 flagged (the table block, informational)
python3 scripts/glossary.py extract --paragraphs work/paragraphs.json \
    --out work/glossary_candidates.csv --min-count 2
# -> 5 candidate terms: commercial catalysts (3), nickel catalyst (3),
#    overpotential (3), Tafel slope (3), oxygen evolution reaction (2)
# Glossary locked by hand from the candidates (6 terms: the 5 candidates
# in singular form plus the manually added single-occurrence load-bearing
# term "nickel foam" -> 泡沫镍; rejected variants 超电势 for
# "overpotential" and 市售催化剂 for "commercial catalyst"); translation
# done paragraph by paragraph per the skill (3 batches). References P013
# and P014 copied verbatim, as the new v1.3 rule requires.
python3 scripts/verify.py --paragraphs work/paragraphs.json \
    --translation work/translation.json --glossary work/glossary.json \
    --out work/verification_report.json \
    --human-list work/human_confirmation_list.md
# -> verify: PASS -- 0 blocking issues, 1 flags, 0 missing paragraphs
#    (the 1 flag is P010 negation-unverified: "were not tested" is
#    rendered as 未, which the word-based check cannot see; confirmed
#    legitimate in the review pass. New v1.3 checks: 0 wrong unit
#    attachments, 0 missing number-unit pairs, 0 figure/table
#    mismatches, 0 non-verbatim references — no false positives.)
python3 scripts/glossary.py check --glossary work/glossary.json \
    --translation work/translation.json --out work/glossary_check.json
# -> glossary check: 17 occurrences, 0 violations
# Review pass (resources/review-checklist.md, all 14 paragraphs,
# checks 1–13): 1 finding (flag, fixed): the P010 negation flag,
# confirmed as a legitimate 未 rendering with the reason recorded.
# Back-translation spot-check (resources/backtranslation-checklist.md,
# P004 + P007, the two paragraphs with the most numbers): 0 mismatches.
python3 scripts/assemble_result.py --case work/case.json \
    --paragraphs work/paragraphs.json --translation work/translation.json \
    --glossary work/glossary.json --verification work/verification_report.json \
    --glossary-check work/glossary_check.json --review work/review_report.json \
    --backtranslation work/backtranslation_report.json \
    --run-log work/run_log.json --out work/result.json
# -> result.json: case SAMPLE-3-local-test, status completed, 14 translated paragraphs, 0 limitations
#    metrics: coverage_rate 1.0, verification PASS, glossary_consistency_rate 1.0,
#    review_findings_total 1, review_findings_open 0, backtranslation_checked 2,
#    backtranslation_token_mismatches 0, run_log_model_calls 5, run_log_verify_runs 2,
#    run_log_steps_recorded 6, run_log_elapsed_seconds 227.0, paragraphs_per_model_call 2.8
#    (the assemble step was recorded in the run log and assemble_result.py
#    re-run once, so the metrics include the final record; elapsed time is
#    wall-clock between the first and last run-log records)
```

Regression check (v1.3 scripts on the v1.1/v1.2 sample translations,
2026-11-29): sample 1 and sample 2 both still `verify: PASS -- 0
blocking issues, 0 flags` — the three new v1.3 checks add no false
positives on the old samples. (One bug was found and fixed during this
regression run: the first version of the reference-verbatim check
stripped every `[...]` span before comparing, which deleted the
citation bracket `[12]` itself and flagged every verbatim reference;
it now strips only `[UNCERTAIN]` / `[AMBIGUOUS]` / `[NOTE: ...]`
markers.)

Negative test 3 (same commands, deliberately corrupted translation:
units swapped in P004 — `0.32 V` → `0.32 mV` and `48 mV dec-1` →
`48 V dec-1`; figure/table labels dropped in P007 — `图 2.` removed
and `表 3` reduced to a bare `3` while the digit `2` still appears in
`2 种商业催化剂`; reference P013 translated into Chinese instead of
copied verbatim):

```text
verify: FAIL -- 4 blocking issues, 3 flags, 0 missing paragraphs
P004 unit-attached-to-wrong-number 0.32 V -> 0.32 mV;
     unit-attached-to-wrong-number 48 mV -> 48 V
P007 figure-table-mismatch Figure 2; figure-table-mismatch Table 3;
     sentence-count-drop (3 -> 2 sentences)
P010 negation-unverified were not (pre-existing flag, confirmed
     legitimate in the clean run)
P013 reference-not-verbatim
glossary check: 17 occurrences, 0 violations
```

The verifier catches exactly the injected errors, including all three
new v1.3 checks: both swapped units, both dropped figure/table labels
(the bare digits `2` and `3` still present in the paragraph do not fool
the label check), and the translated reference entry. (The corrupt-test
files live in the work dir, not in the submission.)

## Limits

- `verify.py` checks **tokens**, not translation quality: a fluent
  mistranslation that keeps all numbers and terms will pass. Quality
  judgement stays with the human reviewer and the confirmation list.
- Glossary extraction proposes candidates from repeated phrases and
  single words (v1.2); it misses terms that appear once (add load-bearing
  single-occurrence terms manually) and lists singular/plural variants
  separately. Manual review of the candidate list is part of the
  workflow.
- The number–unit pairing check only sees ASCII units from its list
  (`V`, `mV`, `eV`, `°C`, `%`, …) attached directly to a number. A unit
  legitimately rendered in target-language words is not a pair — the
  pre-existing unit check already reports the missing ASCII unit, so
  render units in their ASCII form unless the glossary locks a
  translated unit.
- `scripts/preflight.py` enforces the platform resource limits before a
  run: at most 50 text files, each at most 500 KB, 2 MB total, no
  symlinks. Current submission: 50 files, 286,476 bytes — exactly at
  the 50-file limit; do not add files without removing others first.
- The negation check is word-based; a negation expressed by a different
  construction is flagged for human confirmation, not auto-failed.
- Two-column PDFs with interleaved reading order can defeat
  `pdftotext -layout`; fix paragraph order in `paragraphs.json` before
  translating and record the correction.
- Scanned/image-only PDFs, formulas or tables rendered as images cannot
  be translated from text: record `[UNCERTAIN: <reason>]` with page
  numbers, never hallucinate.
- GitHub: the work is published at
  https://github.com/mekiann/literature-translation and
  `GITHUB_URL.txt` (line 1: repo URL, line 2: `SKILL.md`) is in the
  submission root for the +5 public-link bonus. The repo is kept in
  sync with this submission directory on every resubmission.
- No benchmark scores, official-case answers, or run logs are claimed
  anywhere in this submission. The only measured results are the local
  sample runs above.
