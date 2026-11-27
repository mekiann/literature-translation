# Minimal call example — literature-translation skill

> **EXAMPLE — not an official case.** The input below is a 3-paragraph
> excerpt invented by the skill author to show the interface. The
> outputs are EXAMPLE outputs produced by running the skill's own
> scripts on that invented input.

## Input

File `sample-mini.txt` (plain text; a real case would point at the PDF
named in `/input/case.json`):

```text
=== PAGE 1 ===
Graph neural networks have attracted attention for catalyst screening.
However, previous models did not account for surface defects, and they
failed when the temperature exceeded 300 °C.

We trained the graph neural network on 1,248 structures at 300 °C and
validated it on 312 structures. The model was not trained on sulfides
alone; sulfides made up only 15% of the training set.
```

## Calls

```bash
python3 scripts/extract_text.py --input sample-mini.txt --out work/source.txt
python3 scripts/segment.py --input work/source.txt --out work/paragraphs.json
python3 scripts/glossary.py extract --paragraphs work/paragraphs.json \
    --out work/glossary_candidates.csv --min-count 2
# Review the CSV, then lock the glossary (one translation per term):
#   graph neural network -> 图神经网络
# Translate P001..P002 per resources/translation-prompt.md (max 5 per call),
# appending results to work/translation.json.
python3 scripts/verify.py --paragraphs work/paragraphs.json \
    --translation work/translation.json --glossary work/glossary.json \
    --out work/verification_report.json \
    --human-list work/human_confirmation_list.md
python3 scripts/glossary.py check --glossary work/glossary.json \
    --translation work/translation.json --out work/glossary_check.json
# Second-pass review (resources/review-checklist.md): re-read each
# translation against its source; write findings to work/review_report.json.
python3 scripts/assemble_result.py --case /input/case.json \
    --paragraphs work/paragraphs.json --translation work/translation.json \
    --glossary work/glossary.json --verification work/verification_report.json \
    --glossary-check work/glossary_check.json --review work/review_report.json \
    --out /app/output/result.json
```

## EXAMPLE output (excerpt)

`translation.json` (EXAMPLE):

```json
{"paragraphs": [
  {"id": "P001",
   "source_text": "Graph neural networks have attracted attention for catalyst screening. However, previous models did not account for surface defects, and they failed when the temperature exceeded 300 °C.",
   "translation": "图神经网络在催化剂筛选中受到关注。然而，先前的模型未考虑表面缺陷，并且当温度超过 300 °C 时会失败。",
   "uncertain": [],
   "rationale": "Glossary: graph neural network -> 图神经网络; negation 'did not' / 'failed' kept as 未/失败."},
  {"id": "P002",
   "source_text": "We trained the graph neural network on 1,248 structures at 300 °C and validated it on 312 structures. The model was not trained on sulfides alone; sulfides made up only 15% of the training set.",
   "translation": "我们在 300 °C 下对 1,248 个结构训练了图神经网络，并在 312 个结构上进行了验证。该模型并非仅在硫化物上训练；硫化物仅占训练集的 15%。",
   "uncertain": [],
   "rationale": "Glossary applied; negation 'was not trained on sulfides alone' kept as 并非仅在硫化物上训练; 'only 15%' kept as 仅占 15%."}
]}
```

`verification_report.json` summary (EXAMPLE):

```json
{"blocking_issues": 0, "non_blocking_flags": 0,
 "missing_paragraphs": 0, "sentence_count_drops": 0, "numbers_added": 0,
 "verdict": "PASS"}
```

`review_report.json` (EXAMPLE — the review pass read both paragraphs
against their source and found nothing to correct):

```json
{"paragraphs": [{"id": "P001", "findings": []},
                {"id": "P002", "findings": []}],
 "summary": {"total_findings": 0, "blocking": 0, "flags": 0,
             "fixed": 0, "open": 0}}
```

`result.json` (EXAMPLE):

```json
{"case_id": "EXAMPLE-mini", "status": "completed",
 "task": "literature-translation", "source_lang": "en",
 "target_lang": "zh",
 "metrics": {"coverage_rate": 1.0, "verification_verdict": "PASS",
             "glossary_consistency_rate": 1.0,
             "review_findings_total": 0, "review_findings_open": 0},
 "limitations": []}
```

The full local-test run on the larger 11-paragraph sample (same
commands, same scripts) is documented in `README.md` under "Local
test", and its outputs are in `examples/sample-outputs/`.
