---
name: literature-translation
description: Translate a scientific paper into a bilingual, paragraph-aligned document with a locked glossary, full paragraph coverage, and automated verification of numbers, units, formulas, figure/table numbers, citations and negation. Use when the task is to translate literature (EN<->ZH) and the result must be traceable to the source paragraph by paragraph.
---

# Literature Translation — glossary-driven, paragraph-aligned, verifiable

**Version 1.3** (2026-11-29). Changes: number–unit pairing check in
`verify.py` (a swapped unit keeps every digit and every unit, so no
earlier check saw it); figure/table numbers must survive with their
label (the old check accepted any stray digit); reference-list
paragraphs are codified as copied verbatim, with a verifier flag when
one is translated; `scripts/runlog.py` records model calls, verify
iterations and elapsed time per run, and `assemble_result.py` reports
them as computed efficiency metrics. See `CHANGELOG.md`.

## When to use this skill

Use it when the task is to translate a real scientific paper (or a defined
section of one) and the result must be **checkable**, not just fluent:
same term, same translation everywhere; no dropped or duplicated
paragraphs; numbers, units, formulas, figure/table numbers and citations
identical to the source; every translated paragraph traceable to its
source paragraph, with uncertain translations flagged, never fudged.

Default direction is English source → Chinese translation. If the source
is Chinese, swap the languages (glossary `source_lang`/`target_lang`,
negation map direction) and keep everything else identical.

## What you produce (per case)

In `/app/output/` (work in `/app/work/`):

| File | What it is |
|---|---|
| `translation.json` | One entry per source paragraph: `id`, `source_text`, `translation`, `uncertain[]`, `rationale`. The machine-readable result. |
| `translation.md` | Human-readable side-by-side bilingual text, same paragraph IDs, same order. |
| `glossary.json` | Locked glossary: exactly one translation per accepted term. |
| `verification_report.json` | Output of `scripts/verify.py`: coverage, per-paragraph issues and flags, verdict PASS/FAIL. |
| `glossary_check.json` | Output of `scripts/glossary.py check`: term occurrences checked vs violations. |
| `review_report.json` | Output of the Step 5b review pass: per-paragraph findings (blocking / flag, fixed / open). |
| `backtranslation_report.json` | Output of the Step 5c spot-check: back-translations and protected-token mismatches (at most 3 paragraphs). |
| `run_log.json` | Output of `scripts/runlog.py`: one timestamped record per workflow step with the model calls it used — the efficiency evidence (see Step 6). |
| `human_confirmation_list.md` | Every flagged item with its paragraph ID, for a human to confirm. |
| `result.json` | Structured result with `case_id`, `status`, `sources`, `uncertainty`, `limitations`, `metrics`. Built by `scripts/assemble_result.py`. |

## Workflow

### Step 0 — Discover the input (do this first, never assume)

1. Read `/input/case.json` and `task.md`. Record `case_id` from
   `case_id` (else `id`, else the file stem) — never guess it.
2. Find the source material the case points to: a PDF, a text file, or a
   path/URL inside `case.json`. Read the actual file; do not trust a
   label or filename to tell you what the paper is about.
3. Note the requested scope: whole paper or a defined section/paragraph
   range, and the target language. If the scope is unclear, translate the
   whole paper and record the assumption in `result.json` limitations.
4. Create `/app/work/` and `/app/output/` immediately, and save a
   `case-notes.md` there with the case_id, source file, scope and target
   language before doing anything else (save partial deliverables early).
5. Start the run log — it is the efficiency evidence, and it costs one
   command:

```bash
python3 scripts/runlog.py init --case <case_id> --out /app/work/run_log.json
```

Record every step as you go (`runlog.py record --log
/app/work/run_log.json --step <name> --model-calls <n> --note "..."`):
`translate` (model calls = translation batches), `review`,
`backtranslation`, and one `verify` record per `verify.py` run
(model calls 0 — the record proves the run happened and counts the
iterations). Steps that use no model call are still recorded with
`--model-calls 0`; an unrecorded step is an unproven step.

### Step 0b — Preflight (do this before touching the case)

```bash
python3 scripts/preflight.py [--root <submission-dir>]
```

Checks Python >= 3.8, `pdftotext` presence (warning only), that every
required skill file exists and is valid UTF-8, that `SKILL.md` has its
frontmatter, that the JSON resources parse, that `GITHUB_URL.txt`
holds an https URL, that every script compiles, and that the submission
stays inside the platform resource limits (at most 50 text files, each
at most 500 KB, 2 MB total, no symlinks). Exit 0 = go; exit 1 = fix the
listed errors first. A failed run halfway through a translation wastes
model budget; a failed preflight costs nothing.

### Step 1 — Extract text

```bash
python3 scripts/extract_text.py --input <source.pdf|source.txt> --out /app/work/source.txt
```

- PDF: uses `pdftotext -layout` (platform resource `pdf-text-tool`).
  If `pdftotext` is absent or the PDF has no text layer, the script
  exits 2 with a `NO_TEXT_LAYER` marker — do **not** translate nothing
  and call it done. Route to OCR (platform resource `ocr-tool`) if
  available; otherwise record `status: partial`, list the affected pages
  in `limitations`, and translate only the extractable text.
- Plain text / Markdown input is passed through with a page marker.
- Verify the extraction yourself: check the byte count, skim the first
  and last page, and confirm the title/abstract are present. A
  suspiciously short extraction means the PDF is scanned or the wrong
  file was read — stop and investigate.

### Step 2 — Segment into numbered paragraphs

```bash
python3 scripts/segment.py --input /app/work/source.txt --out /app/work/paragraphs.json
```

- Every paragraph gets a stable ID (`P001`, `P002`, …) in source order,
  with page number(s), section, type (`paragraph` / `heading` /
  `caption` / `equation` / `reference`) and sentence boundaries.
- The segmenter joins hyphenated line breaks and wrapped lines that
  continue without sentence-final punctuation, so cross-page,
  cross-column and cross-chapter continuations become one paragraph
  instead of two fragments or a dropped tail.
- **Coverage rule: the paragraph list is the contract.** The final
  translation must contain every paragraph ID exactly once — including
  headings, captions, equations and references. Nothing may be skipped
  as "unimportant"; if a paragraph cannot be translated (formula as
  image, garbled text), translate what is certain and mark the rest
  `[UNCERTAIN: <reason>]`, and keep the ID.
- Read `paragraphs.json` stats. Any paragraph flagged
  `ends-mid-sentence` may be truncated at a page boundary: do not invent
  an ending; flag it `[UNCERTAIN: possible truncation]`.

### Step 3 — Extract and lock the glossary

```bash
python3 scripts/glossary.py extract --paragraphs /app/work/paragraphs.json \
    --out /app/work/glossary_candidates.csv --min-count 2
```

1. Review the candidate CSV in context (each row gives first paragraph
   and page). Accept real domain terms, reject generic phrases.
   Singular/plural variants of one term are listed separately — merge
   them into one locked entry when you accept them. The extractor also
   proposes single-word terms (e.g. `overpotential`) when they occur in
   3+ paragraphs, and it reads table headers, so the key term of a paper
   is proposed even when it is one word or lives in a table.
2. Write `/app/work/glossary.json` from
   `resources/glossary-template.json`: exactly **one** translation per
   term. A term with two competing translations is a defect, not a
   choice — pick one, record why in `notes` if it matters, and list the
   rejected renderings in `variants`: `verify.py` and `glossary.py
   check` flag any variant that shows up in the translation, so a
   rejected rendering cannot sneak back into one paragraph.
3. Terms that appear only once but are load-bearing (a key method name,
   a named model, a gene/protein symbol) may be added manually with
   `first_seen` set to their paragraph.
4. Abbreviations with no established translation stay in the source
   language and are recorded as such (translation = the abbreviation
   itself, note "kept as-is").

### Step 4 — Translate paragraph by paragraph

Follow `resources/translation-prompt.md` for every paragraph. The rules
that matter most:

- **Translate in source order, in batches of at most 5 paragraphs per
  model call** (fewer for long paragraphs). Carry over the previous
  paragraph (source + translation) as context so pronouns and terms
  stay continuous. Append each finished batch to
  `/app/work/translation.json` immediately — a crash must not lose
  finished paragraphs.
- **Resume, don't restart.** If `/app/work/translation.json` already
  contains finished paragraphs (a previous run crashed or was paused),
  skip the IDs that are already there and translate only the missing
  ones. Verify the resumed file first: every existing entry must have a
  non-empty translation and the same `source_text` as `paragraphs.json`
  for that ID; drop and re-translate any entry that fails that check.
- **Already in the target language.** If a paragraph is already written
  in the target language (e.g. a Chinese paragraph inside an English
  paper being translated EN→ZH), copy it unchanged, record
  `[NOTE: already in target language]` in the rationale, and do not
  re-translate it. Mixed-language sources are normal; translating a
  paragraph into its own language is not.
- **Table paragraphs** (type `table` in `paragraphs.json`): translate
  cell by cell, keep the column order and every number; do not turn the
  table into prose sentences.
- **Reference paragraphs** (type `reference`): copy the source text
  unchanged — author names, journal titles and article titles stay in
  the source language. Record "reference kept verbatim in source
  language" in the rationale. Translating a reference entry garbles
  the bibliographic data it exists to preserve; `verify.py` flags a
  translated reference.
- **A number keeps the unit it came with.** "0.32 V" stays "0.32 V",
  never "0.32 mV"; "48 mV" stays "48 mV", never "48 V". When two values
  in one paragraph use different units, check each number against its
  own unit before finishing the paragraph — a swapped unit keeps every
  digit and every unit, so it reads as fluent and correct while
  reversing the science.
- **Locked glossary is mandatory, not advisory.** Every occurrence of a
  locked term uses exactly its locked translation. If a locked
  translation is wrong, fix the glossary and re-translate the affected
  paragraphs — never silently use a different rendering in one place.
- **Protected tokens — copy verbatim:** all numbers and units, formula
  symbols and equation numbers, figure/table numbers, citation markers
  (`[12]`, `(Smith et al., 2021)`), gene/protein symbols, chemical
  formulas. Do not translate, transliterate or reformat them.
- **Relations:** pronouns keep their source referent; negation and
  qualifiers (`not`, `never`, `only`, `unless`, `without`, `cannot`)
  keep their exact scope; causal/concessive connectives keep their
  direction (`although` stays a concession, `because` stays a cause).
- **Uncertainty is explicit:** if a sentence cannot be translated
  faithfully, translate what is certain and mark the rest
  `[UNCERTAIN: <reason>]`. Add `[AMBIGUOUS: <what is unclear>]` where
  the source itself is ambiguous. Never guess a number, a formula, or
  a referent.
- Each entry records a one-sentence `rationale`: which glossary terms
  were applied and any relation/negation decision worth recording.
  That rationale is the audit trail the human reviewer reads.

Budget: a ~60-paragraph paper needs ~12 translation calls plus 1
glossary call — well inside the platform budget (64 model requests,
900 s, 16384 tokens per response). If the paper is much longer, raise
the batch size to 8 only for short paragraphs, and never skip the
verification step to save calls.

### Step 5 — Verify, fix, re-verify (mandatory, not optional)

```bash
python3 scripts/verify.py --paragraphs /app/work/paragraphs.json \
    --translation /app/work/translation.json \
    --glossary /app/work/glossary.json \
    --out /app/work/verification_report.json \
    --human-list /app/work/human_confirmation_list.md
python3 scripts/glossary.py check --glossary /app/work/glossary.json \
    --translation /app/work/translation.json \
    --out /app/work/glossary_check.json
```

`verify.py` checks, per paragraph: **coverage** (every source ID
present exactly once), **numbers** (every numeric token preserved),
**numbers-added** (a number in the translation that is not in the source
is flagged — invented numbers are never acceptable), **sentence-count**
(the translation must not contain fewer sentences than the source; a
drop flags a possible summary instead of a translation),
**much-shorter** (a body paragraph under 25% of its source length is
flagged), **units** (number-attached units preserved),
**formulas/equation numbers**, **equation references** (an inline
`Eq. (3)` cited mid-sentence must survive, verbatim or as `式 (3)`),
**figure/table numbers**, **citations** (bracket, author-year and
narrative forms: `[12]`, `(Smith, 2020)`, `Smith et al. (2021)`),
**number–unit pairing** (a number attached to a different unit than
its source — `0.32 V` rendered as `0.32 mV` — is a blocking issue;
a number whose unit is present but detached is a flag),
**figure/table labels** (the number must survive with its label:
`Figure 1` -> `图 1`, not a bare digit that happens to appear
elsewhere), **reference verbatim** (a translated reference-list entry
is flagged), **negation** (source negation words must have a target-language
counterpart from `resources/negation-map.json`), **glossary
consistency**, **glossary variants** (a rendering the glossary lists as
rejected must not appear), **marker balance** (ASCII brackets/parens
must balance; an unclosed `[UNCERTAIN` is a blocking issue), and
**untranslated fragments** (a run of 3+ source-language words left in a
body paragraph or caption, with citations, abbreviations, file names
and units blanked out first). It exits 0 on PASS, 1 on blocking issues,
2 on flags only. The sentence-count, numbers-added, much-shorter,
untranslated-fragment and glossary-variant checks are flags, not
blocking issues: Chinese legitimately merges short clauses and renders
some numbers differently, and a kept proper name can be legitimate, so
each flag must be confirmed or fixed in the review pass (Step 5b), not
auto-failed and not ignored.

- Fix every blocking issue (missing paragraph, lost number, changed
  figure/table/citation) in the translation and re-run the verifier.
- Every remaining flag goes on `human_confirmation_list.md` — never
  delete a flag by editing the report; fix the translation or record
  the human decision in the list.
- A `FAIL` verdict with unfixable causes (e.g. source text genuinely
  missing) is reported honestly as `status: partial` with the cause in
  `limitations` — never edited into a PASS.

### Step 5b — Second-pass review (mandatory, not optional)

`verify.py` checks tokens, not meaning: a fluent mistranslation that
keeps every number and term passes it. So before assembling the result,
re-read every translation against its source with
`resources/review-checklist.md` — sentence coverage, no added content,
pronoun referents, negation/qualifier scope, connective direction,
term consistency across title / abstract / body / captions, numbers
attached to the right thing (including number–unit pairing and
figure/table labels), tables kept tabular, references kept verbatim,
uncertainty honesty.
Review in batches of at most 5 paragraphs per model call and write
findings to `/app/work/review_report.json` as you go (same append-early
rule as translation). Every `sentence-count-drop`, `number-added` and
`negation-unverified` flag from Step 5 must have a review finding
(fixed or accepted with a reason).

1. Fix every `blocking` finding in `translation.json` (re-translate the
   affected paragraph, never patch the report).
2. Re-run `verify.py` and `glossary.py check` on the fixed translation.
3. If a fix changed any glossary term, re-check term consistency in
   *every* paragraph that uses the term, not just the fixed one.
4. Open `flag` findings stay open and are reported honestly in
   `result.json` limitations — never delete a finding to get a clean
   report.

### Step 5c — Back-translation spot-check (mandatory, not optional)

`verify.py` and the review pass both read the translation with the
source beside it. The spot-check reads the translation alone: pick at
most **3 paragraphs** with the most protected tokens (numbers, units,
formulas, citations) and the most negations/qualifiers, translate each
one back into the source language **without looking at the original**,
and compare protected tokens — numbers and units, figure/table and
equation numbers, citation markers, negation scope, and whether each
locked glossary term comes back as the same source term. Follow
`resources/backtranslation-checklist.md` and write findings to
`/app/work/backtranslation_report.json` as you go. A mismatch is never
fixed by editing the report: fix the forward translation (or the
glossary term, if that is the problem, and re-translate every paragraph
that uses it), then re-run `verify.py` and `glossary.py check`. This
catches the error the other two passes cannot see: a fluent translation
that keeps every digit but attaches a number or a negation to the wrong
thing.

### Step 6 — Build the bilingual document and the result

1. Write `/app/output/translation.md`: for each paragraph in order, a
   `## P001` heading, the source text in a quote block, then the
   translation, then any `[UNCERTAIN]`/`[AMBIGUOUS]` notes. Headings,
   captions, equations and references get the same treatment — they are
   part of the document, not decoration.
2. Copy `translation.json`, `glossary.json`,
   `verification_report.json`, `glossary_check.json`,
   `review_report.json`, `backtranslation_report.json`,
   `run_log.json`,
   `human_confirmation_list.md` to `/app/output/`.
3. Assemble the structured result (never hand-write it):

```bash
python3 scripts/assemble_result.py --case /input/case.json \
    --paragraphs /app/work/paragraphs.json \
    --translation /app/work/translation.json \
    --glossary /app/work/glossary.json \
    --verification /app/work/verification_report.json \
    --glossary-check /app/work/glossary_check.json \
    --review /app/work/review_report.json \
    --backtranslation /app/work/backtranslation_report.json \
    --run-log /app/work/run_log.json \
    --out /app/output/result.json [--status completed|partial]
```

`assemble_result.py` copies counts and verdicts from the artifacts and
forces `status: partial` (or `failed` if there is no translation at
all) whenever an artifact is missing or verification did not PASS.
Informational paragraph flags (e.g. the `table block` flag) do not force
`partial` — only genuine truncation warnings do. After assembling,
record the assemble step in the run log and run
`assemble_result.py` once more, so the metrics in `result.json`
include the final run-log record (otherwise the metrics describe the
log as it was before the last step). `result.json` fields:
`case_id`, `status`, `task`, `source_lang`, `target_lang`, `translation`,
`glossary`, `evidence` (source stats + verification summary + source
files), `uncertainty` (one entry per flagged paragraph), `metrics`
(coverage rate, verification verdict and flag counts including
untranslated fragments, variant violations, equation-reference and
marker issues, wrong unit attachments, missing number–unit pairs,
figure/table mismatches and non-verbatim references, glossary
consistency rate, review findings,
back-translation checked/mismatch counts, run-log model calls /
verify runs / elapsed seconds / paragraphs per model call — all
computed from the artifacts, never asserted), `limitations`, `outputs`.

## Dependencies and fallbacks

| Need | Preferred | Fallback if absent |
|---|---|---|
| Text extraction | `pdftotext -layout` (poppler; platform resource `pdf-text-tool`) | Raw-byte recovery inside `extract_text.py` (lossy, flagged); then OCR (`ocr-tool`) or honest `partial` |
| Preflight | `scripts/preflight.py` (stdlib only) | None — fix the listed errors before starting; a failed preflight costs no model budget |
| Runtime | Python 3 stdlib only (all scripts) | Node 24 is present on the dev VM but no script needs it |
| Translation | The harness model, following `resources/translation-prompt.md` | None — if the model cannot translate a paragraph, mark `[UNCERTAIN]` and continue; never leave the ID out |
| Negation map | `resources/negation-map.json` (EN→ZH) | Verify warns and skips the negation check; the other checks still run |
| PDF rendering / LaTeX / pandoc / OCR | Platform resources `pdf-render-tool`, `latex-compiler`, `office-renderer`, `ocr-tool` | Not required by this skill; outputs are JSON + Markdown, no compilation step |

Verified on the dev VM: Python 3.12.3, Node v24.22.1,
`pdftotext`/`pdfinfo` 24.02.0 present, LibreOffice 24.2.7.2 present,
**no** LaTeX, pandoc, tesseract, ghostscript, and **no** Python PDF
libraries. The skill is written so the pinned evaluation image only
needs Python 3 stdlib + (for PDFs) `pdftotext`; everything else
degrades with an honest status instead of failing silently.

## Limits (honest)

- The scripts verify **tokens**, not translation quality: a fluent
  mistranslation that keeps all numbers and terms will pass
  `verify.py`. That is what the Step 5b review pass is for — but the
  review pass is itself model-based, so it can miss a subtle
  mistranslation and can raise a false flag on a legitimate choice.
  Quality judgement ultimately stays with the human reviewer and the
  `human_confirmation_list.md`.
- The sentence-count check is a heuristic: Chinese legitimately merges
  short English clauses, and a long English sentence can become two
  Chinese sentences. A `sentence-count-drop` flag is a prompt to look,
  not a verdict. File names (`extract_text.py`) no longer inflate the
  count: the sentence splitter treats a fragment cut by a file
  extension as a continuation, not a sentence end.
- Glossary extraction proposes candidates from repeated phrases and
  single words; it will miss a term that appears once (add load-bearing
  single-occurrence terms manually, as Step 3 allows) and it lists
  singular/plural variants separately. Manual review of the candidate
  list is part of the workflow, not an optional extra. A hyphenated
  source term is proposed space-joined and matched with flexible
  separators, so `nickel-iron catalyst` and `nickel iron catalyst`
  count as the same term.
- The negation check is word-based: a negation expressed by a different
  construction (e.g. Chinese word order or a positive paraphrase) is
  flagged for human confirmation, not auto-failed.
- The number–unit pairing check only sees ASCII units from its list
  (`V`, `mV`, `eV`, `°C`, `%`, …) attached directly to a number. A unit
  legitimately rendered in target-language words (伏特 for V) is not a
  pair at all — the pre-existing unit check already reports the missing
  ASCII unit as blocking, so render units in their ASCII form unless
  the glossary locks a translated unit.
- Two-column PDFs with interleaved reading order can defeat
  `pdftotext -layout`; if paragraph order looks wrong in
  `paragraphs.json`, fix the order there before translating and record
  the correction in `case-notes.md`.
- Scanned/image-only PDFs, formulas rendered as images, and tables
  stored as images cannot be translated from text: they are recorded as
  `[UNCERTAIN: <reason>]` with page numbers, never hallucinated.
- The skill does not translate a paper it has not read: it never uses a
  pre-written answer, and it never invents a case result.

## Self-check (run before you call the work done)

1. `translation.json` has exactly the same paragraph IDs as
   `paragraphs.json` — no missing, no extra, no duplicates.
2. `verify.py` exits 0 (PASS) or every remaining issue is explained in
   `limitations` with `status: partial`.
3. Every locked glossary term appears in `glossary.json` exactly once.
4. `review_report.json` exists, covers every paragraph ID (empty
   `findings` where there was nothing to report), and has zero `open`
   `blocking` findings — or the open ones are explained in `limitations`.
5. `backtranslation_report.json` exists, covers at most 3 paragraphs
   chosen for their token/negation density, and has zero mismatches —
   or the mismatches are fixed or explained in `limitations`.
6. `result.json` has the correct `case_id`, an honest `status`, a
   `metrics` block computed from the artifacts, and a non-empty
   `limitations` list whenever anything is uncertain.
7. No file in the output claims a score, a benchmark result, or a fact
   that was not produced by running the scripts on the actual input.
8. `run_log.json` exists, has one record per workflow step actually
   run, and `result.json` `metrics` carries the run-log counts
   (model calls, verify runs, elapsed seconds) computed from it.
